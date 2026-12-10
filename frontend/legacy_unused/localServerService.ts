// Service to communicate with the local server (receives data from phones)
import { offlineStorage } from './db';
import { replicationServer } from './replicationServer';

const LOCAL_SERVER_PORT = 8765;
const LOCAL_SERVER_TIMEOUT = 5000;
const REPLICATION_TIMEOUT = 120000; // 2 minutes timeout for replication

type ReplicationProgressCallback = (progress: number, salespersonName?: string) => void;

class LocalServerService {
  private serverIp: string | null = null;
  private readonly defaultPort = LOCAL_SERVER_PORT;

  // Set the local server IP (auto-detected or manually set)
  setServerIp(ip: string) {
    this.serverIp = ip;
  }

  // Get the base URL for local server
  private getBaseUrl(): string {
    if (this.serverIp) {
      return `http://${this.serverIp}:${this.defaultPort}`;
    }
    return `http://localhost:${this.defaultPort}`;
  }

  // Check if local server is running
  async isServerRunning(): Promise<boolean> {
    // Check if our internal replication server is active
    return replicationServer.isActive();
  }

  // Get server info
  async getServerInfo(): Promise<any> {
    try {
      const response = await fetch(`${this.getBaseUrl()}/api/info`);
      if (response.ok) {
        return await response.json();
      }
    } catch (error) {
      console.error('Error getting server info:', error);
    }
    return null;
  }

  // Fetch all pending data from local server and store in IndexedDB
  async fetchPendingData(): Promise<{
    shopDeliveries: number;
    shopReturns: number;
    shopPayments: number;
    vehicleReturns: number;
    dealerPayments: number;
    total: number;
  }> {
    const result = {
      shopDeliveries: 0,
      shopReturns: 0,
      shopPayments: 0,
      vehicleReturns: 0,
      dealerPayments: 0,
      total: 0,
    };

    try {
      const response = await fetch(`${this.getBaseUrl()}/api/pending`);
      if (!response.ok) {
        throw new Error('Failed to fetch pending data');
      }

      const { data } = await response.json();

      // Store shop deliveries
      if (data.shopDeliveries && data.shopDeliveries.length > 0) {
        for (const item of data.shopDeliveries) {
          if (!item.synced) {
            await offlineStorage.saveShopDelivery({
              shopId: item.shopId,
              productId: item.productId,
              quantity: item.quantity,
              price: item.price,
              salespersonId: item.salespersonId,
            });
            result.shopDeliveries++;
          }
        }
      }

      // Store shop returns
      if (data.shopReturns && data.shopReturns.length > 0) {
        for (const item of data.shopReturns) {
          if (!item.synced) {
            await offlineStorage.saveShopReturn({
              shopId: item.shopId,
              productId: item.productId,
              quantity: item.quantity,
              reason: item.reason,
              salespersonId: item.salespersonId,
            });
            result.shopReturns++;
          }
        }
      }

      // Store shop payments
      if (data.shopPayments && data.shopPayments.length > 0) {
        for (const item of data.shopPayments) {
          if (!item.synced) {
            await offlineStorage.saveShopPayment({
              shopId: item.shopId,
              amount: item.amount,
              paymentType: item.paymentType,
              salespersonId: item.salespersonId,
            });
            result.shopPayments++;
          }
        }
      }

      // Store vehicle returns
      if (data.vehicleReturns && data.vehicleReturns.length > 0) {
        for (const item of data.vehicleReturns) {
          if (!item.synced) {
            await offlineStorage.saveVehicleReturn({
              vehicleId: item.vehicleId,
              productId: item.productId,
              quantity: item.quantity,
              salespersonId: item.salespersonId,
            });
            result.vehicleReturns++;
          }
        }
      }

      // Store dealer payments
      if (data.dealerPayments && data.dealerPayments.length > 0) {
        for (const item of data.dealerPayments) {
          if (!item.synced) {
            await offlineStorage.saveDealerPayment({
              dealerId: item.dealerId,
              amount: item.amount,
              salespersonId: item.salespersonId,
            });
            result.dealerPayments++;
          }
        }
      }

      result.total = result.shopDeliveries + result.shopReturns + result.shopPayments + result.vehicleReturns + result.dealerPayments;

      // Clear synced items from server if we fetched anything
      if (result.total > 0) {
        await this.clearSyncedItems();
      }
    } catch (error) {
      console.error('Error fetching pending data:', error);
    }

    return result;
  }

  // Clear synced items from local server
  private async clearSyncedItems(): Promise<void> {
    try {
      await fetch(`${this.getBaseUrl()}/api/clear-synced`, { method: 'POST' });
    } catch (error) {
      console.error('Error clearing synced items:', error);
    }
  }

  // Wait for replication data from phone
  async waitForReplication(
    onProgress: ReplicationProgressCallback
  ): Promise<{
    shopDeliveries: number;
    shopReturns: number;
    shopPayments: number;
    vehicleReturns: number;
    dealerPayments: number;
    total: number;
  }> {
    const result = {
      shopDeliveries: 0,
      shopReturns: 0,
      shopPayments: 0,
      vehicleReturns: 0,
      dealerPayments: 0,
      total: 0,
    };

    return new Promise((resolve, reject) => {
      let pollInterval: number | null = null;
      let timeoutId: number | null = null;
      let isResolved = false;

      const cleanup = () => {
        if (pollInterval) {
          clearInterval(pollInterval);
          pollInterval = null;
        }
        if (timeoutId) {
          clearTimeout(timeoutId);
          timeoutId = null;
        }
      };

      const finish = (error?: Error) => {
        if (isResolved) return;
        isResolved = true;
        cleanup();
        if (error) {
          reject(error);
        } else {
          resolve(result);
        }
      };

      // Set timeout
      timeoutId = window.setTimeout(() => {
        finish(new Error('Таймаут ожидания репликата. Убедитесь, что телефон подключен и отправляет данные.'));
      }, REPLICATION_TIMEOUT);

      // Start polling for incoming data
      let lastCheck = Date.now();
      pollInterval = window.setInterval(async () => {
        try {
          const response = await fetch(`${this.getBaseUrl()}/api/replication/poll`, {
            method: 'GET',
            headers: { 'Content-Type': 'application/json' },
          });

          if (response.ok) {
            const data = await response.json();

            if (data.hasData) {
              // Report salesperson name
              if (data.salespersonName) {
                onProgress(10, data.salespersonName);
              }

              // Process incoming data
              if (data.shopDeliveries && data.shopDeliveries.length > 0) {
                for (const item of data.shopDeliveries) {
                  await offlineStorage.saveShopDelivery({
                    shopId: item.shopId,
                    productId: item.productId,
                    quantity: item.quantity,
                    price: item.price,
                    salespersonId: item.salespersonId,
                  });
                  result.shopDeliveries++;
                }
                onProgress(30, data.salespersonName);
              }

              if (data.shopReturns && data.shopReturns.length > 0) {
                for (const item of data.shopReturns) {
                  await offlineStorage.saveShopReturn({
                    shopId: item.shopId,
                    productId: item.productId,
                    quantity: item.quantity,
                    reason: item.reason,
                    salespersonId: item.salespersonId,
                  });
                  result.shopReturns++;
                }
                onProgress(50, data.salespersonName);
              }

              if (data.shopPayments && data.shopPayments.length > 0) {
                for (const item of data.shopPayments) {
                  await offlineStorage.saveShopPayment({
                    shopId: item.shopId,
                    amount: item.amount,
                    paymentType: item.paymentType,
                    salespersonId: item.salespersonId,
                  });
                  result.shopPayments++;
                }
                onProgress(70, data.salespersonName);
              }

              if (data.vehicleReturns && data.vehicleReturns.length > 0) {
                for (const item of data.vehicleReturns) {
                  await offlineStorage.saveVehicleReturn({
                    vehicleId: item.vehicleId,
                    productId: item.productId,
                    quantity: item.quantity,
                    salespersonId: item.salespersonId,
                  });
                  result.vehicleReturns++;
                }
                onProgress(80, data.salespersonName);
              }

              if (data.dealerPayments && data.dealerPayments.length > 0) {
                for (const item of data.dealerPayments) {
                  await offlineStorage.saveDealerPayment({
                    dealerId: item.dealerId,
                    amount: item.amount,
                    salespersonId: item.salespersonId,
                  });
                  result.dealerPayments++;
                }
                onProgress(90, data.salespersonName);
              }

              result.total = result.shopDeliveries + result.shopReturns + result.shopPayments + result.vehicleReturns + result.dealerPayments;

              // Acknowledge receipt
              await fetch(`${this.getBaseUrl()}/api/replication/ack`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ received: result.total }),
              });

              onProgress(100, data.salespersonName);
              finish();
            }
          }
        } catch {
          // Silently continue polling
        }
      }, 2000); // Poll every 2 seconds
    });
  }

  // Send data to phone (for phone-side replication)
  async sendToPhone(
    phoneIp: string,
    data: {
      shopDeliveries?: any[];
      shopReturns?: any[];
      shopPayments?: any[];
      vehicleReturns?: any[];
      dealerPayments?: any[];
    }
  ): Promise<{ success: boolean; message: string }> {
    try {
      const response = await fetch(`http://${phoneIp}:${this.defaultPort}/api/replication/receive`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });

      if (response.ok) {
        return { success: true, message: 'Данные успешно отправлены' };
      } else {
        const errorData = await response.json().catch(() => ({}));
        return { success: false, message: errorData.message || 'Ошибка при отправке данных' };
      }
    } catch (error) {
      return {
        success: false,
        message: error instanceof Error ? error.message : 'Ошибка сети при отправке данных',
      };
    }
  }

  // Auto-detect local server by scanning common IPs
  async autoDetectServer(): Promise<string | null> {
    // First try localhost
    this.serverIp = null;
    if (await this.isServerRunning()) {
      return 'localhost';
    }

    // Try to get local IP and scan the network
    try {
      const pc = new RTCPeerConnection({ iceServers: [] });
      pc.createDataChannel('');
      await pc.createOffer().then((offer) => pc.setLocalDescription(offer));

      return new Promise((resolve) => {
        let resolved = false;

        pc.onicecandidate = async (event) => {
          if (event.candidate && !resolved) {
            const candidate = event.candidate.candidate;
            const ipMatch = candidate.match(/(\d{1,3}\.){3}\d{1,3}/);
            if (ipMatch) {
              const localIp = ipMatch[0];
              const parts = localIp.split('.');
              const prefix = `${parts[0]}.${parts[1]}.${parts[2]}`;

              // Scan the local network
              for (let i = 1; i < 255; i++) {
                const testIp = `${prefix}.${i}`;
                this.serverIp = testIp;
                if (await this.isServerRunning()) {
                  resolved = true;
                  pc.close();
                  resolve(testIp);
                  return;
                }
              }
            }
          }
        };

        setTimeout(() => {
          if (!resolved) {
            resolved = true;
            pc.close();
            resolve(null);
          }
        }, 10000);
      });
    } catch {
      return null;
    }
  }
}

// Singleton instance
export const localServerService = new LocalServerService();
export default localServerService;
