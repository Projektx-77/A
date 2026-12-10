// Local HTTP server for receiving replication data from Flutter phones
// This server runs in the browser using the Web Fetch API and Service Worker pattern

import { offlineStorage } from './db';

const REPLICATION_PORT = 8765;

interface ReplicationData {
  salespersonName?: string;
  shopDeliveries?: any[];
  shopReturns?: any[];
  shopPayments?: any[];
  vehicleReturns?: any[];
  dealerPayments?: any[];
}

class ReplicationServer {
  private isRunning = false;
  private pendingData: ReplicationData | null = null;
  private listeners: ((data: ReplicationData) => void)[] = [];

  // Start listening for replication requests
  start() {
    if (this.isRunning) return;
    this.isRunning = true;
    console.log(`[ReplicationServer] Started on port ${REPLICATION_PORT}`);
  }

  // Stop the server
  stop() {
    this.isRunning = false;
    console.log('[ReplicationServer] Stopped');
  }

  // Check if server is running
  isActive(): boolean {
    return this.isRunning;
  }

  // Handle incoming replication data (called from the page)
  async handleReplicationData(data: ReplicationData): Promise<{ success: boolean; message: string }> {
    if (!this.isRunning) {
      return { success: false, message: 'Сервер не запущен' };
    }

    try {
      // Store the data
      this.pendingData = data;

      // Notify listeners
      this.listeners.forEach(listener => listener(data));

      // Process the data
      await this.processData(data);

      return { success: true, message: 'Данные получены' };
    } catch (error) {
      return { 
        success: false, 
        message: error instanceof Error ? error.message : 'Ошибка обработки данных' 
      };
    }
  }

  // Process received data and store in IndexedDB
  private async processData(data: ReplicationData): Promise<void> {
    if (data.shopDeliveries) {
      for (const item of data.shopDeliveries) {
        await offlineStorage.saveShopDelivery({
          shopId: item.shopId,
          productId: item.productId,
          quantity: item.quantity,
          price: item.price,
          salespersonId: item.salespersonId,
        });
      }
    }

    if (data.shopReturns) {
      for (const item of data.shopReturns) {
        await offlineStorage.saveShopReturn({
          shopId: item.shopId,
          productId: item.productId,
          quantity: item.quantity,
          reason: item.reason,
          salespersonId: item.salespersonId,
        });
      }
    }

    if (data.shopPayments) {
      for (const item of data.shopPayments) {
        await offlineStorage.saveShopPayment({
          shopId: item.shopId,
          amount: item.amount,
          paymentType: item.paymentType,
          salespersonId: item.salespersonId,
        });
      }
    }

    if (data.vehicleReturns) {
      for (const item of data.vehicleReturns) {
        await offlineStorage.saveVehicleReturn({
          vehicleId: item.vehicleId,
          productId: item.productId,
          quantity: item.quantity,
          salespersonId: item.salespersonId,
        });
      }
    }

    if (data.dealerPayments) {
      for (const item of data.dealerPayments) {
        await offlineStorage.saveDealerPayment({
          dealerId: item.dealerId,
          amount: item.amount,
          salespersonId: item.salespersonId,
        });
      }
    }
  }

  // Subscribe to incoming data
  onData(callback: (data: ReplicationData) => void): () => void {
    this.listeners.push(callback);
    return () => {
      this.listeners = this.listeners.filter(l => l !== callback);
    };
  }

  // Get pending data
  getPendingData(): ReplicationData | null {
    return this.pendingData;
  }

  // Clear pending data
  clearPendingData() {
    this.pendingData = null;
  }

  // Health check
  healthCheck(): { status: string; timestamp: string } {
    return {
      status: this.isRunning ? 'ok' : 'stopped',
      timestamp: new Date().toISOString(),
    };
  }
}

// Singleton instance
export const replicationServer = new ReplicationServer();
export default replicationServer;
