// Sync service - synchronizes offline data with Django server when internet is available
import { db, offlineStorage, SyncQueueItem } from './db';
import { networkService, NetworkStatus } from './networkService';
import api from './client';

type ProgressCallback = (current: number, total: number) => void;

class SyncService {
  private isSyncing: boolean = false;
  private syncInterval: number | null = null;
  private readonly SYNC_INTERVAL_MS = 30000; // Try sync every 30 seconds
  private readonly MAX_RETRY_COUNT = 5;
  private statusListeners: ((status: SyncStatus) => void)[] = [];
  private progressListeners: ProgressCallback[] = [];

  constructor() {
    // Listen for network changes
    networkService.subscribe((status) => {
      if (status.hasInternet) {
        this.syncAll();
      }
    });
  }

  // Start automatic sync
  startAutoSync() {
    if (this.syncInterval) return;

    this.syncInterval = window.setInterval(() => {
      if (networkService.canSync()) {
        this.syncAll();
      }
    }, this.SYNC_INTERVAL_MS);

    // Initial sync if online
    if (networkService.canSync()) {
      this.syncAll();
    }
  }

  // Stop automatic sync
  stopAutoSync() {
    if (this.syncInterval) {
      clearInterval(this.syncInterval);
      this.syncInterval = null;
    }
  }

  // Subscribe to sync progress
  subscribeToProgress(callback: ProgressCallback): () => void {
    this.progressListeners.push(callback);
    return () => {
      this.progressListeners = this.progressListeners.filter((l) => l !== callback);
    };
  }

  private notifyProgress(current: number, total: number) {
    this.progressListeners.forEach((listener) => listener(current, total));
  }

  // Sync all pending items
  async syncAll(): Promise<SyncResult> {
    if (this.isSyncing || !networkService.canSync()) {
      return { success: false, synced: 0, failed: 0, reason: 'Cannot sync now' };
    }

    this.isSyncing = true;
    this.notifyStatus({ isSyncing: true, lastSync: null });

    const result: SyncResult = { success: true, synced: 0, failed: 0 };

    try {
      const queue = await offlineStorage.getUnsyncedItems();
      const total = queue.length;
      let current = 0;

      // Notify initial progress
      this.notifyProgress(current, total);

      for (const item of queue) {
        if (item.retryCount >= this.MAX_RETRY_COUNT) {
          result.failed++;
          current++;
          this.notifyProgress(current, total);
          continue;
        }

        try {
          await this.syncItem(item);
          result.synced++;
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : 'Unknown error';
          await offlineStorage.updateRetryCount(item.id!, errorMessage);
          result.failed++;
        }

        current++;
        this.notifyProgress(current, total);
      }

      result.success = result.failed === 0;
    } catch (error) {
      result.success = false;
      result.reason = error instanceof Error ? error.message : 'Unknown error';
    } finally {
      this.isSyncing = false;
      this.notifyStatus({ isSyncing: false, lastSync: new Date() });
    }

    return result;
  }

  // Sync a single item
  private async syncItem(item: SyncQueueItem): Promise<void> {
    const { type, data } = item;

    switch (type) {
      case 'shop_delivery':
        await this.syncShopDelivery(data);
        break;
      case 'shop_return':
        await this.syncShopReturn(data);
        break;
      case 'shop_payment':
        await this.syncShopPayment(data);
        break;
      case 'vehicle_return':
        await this.syncVehicleReturn(data);
        break;
      case 'dealer_payment':
        await this.syncDealerPayment(data);
        break;
      default:
        throw new Error(`Unknown sync type: ${type}`);
    }

    // Mark as synced
    await offlineStorage.markAsSynced(item.id!);
  }

  // Sync shop delivery to server
  private async syncShopDelivery(data: any): Promise<void> {
    const response = await api.post('/shop-deliveries/', {
      shop: data.shopId,
      product: data.productId,
      quantity: data.quantity,
      price: data.price,
      salesperson: data.salespersonId,
    });
    return response.data;
  }

  // Sync shop return to server
  private async syncShopReturn(data: any): Promise<void> {
    const response = await api.post('/shop-returns/', {
      shop: data.shopId,
      product: data.productId,
      quantity: data.quantity,
      reason: data.reason,
      salesperson: data.salespersonId,
    });
    return response.data;
  }

  // Sync shop payment to server
  private async syncShopPayment(data: any): Promise<void> {
    const response = await api.post('/shop-payments/', {
      shop: data.shopId,
      amount: data.amount,
      payment_type: data.paymentType,
      salesperson: data.salespersonId,
    });
    return response.data;
  }

  // Sync vehicle return to server
  private async syncVehicleReturn(data: any): Promise<void> {
    const response = await api.post('/vehicle-returns/', {
      vehicle: data.vehicleId,
      product: data.productId,
      quantity: data.quantity,
      salesperson: data.salespersonId,
    });
    return response.data;
  }

  // Sync dealer payment to server
  private async syncDealerPayment(data: any): Promise<void> {
    const response = await api.post('/salesperson-dealer-payments/', {
      dealer: data.dealerId,
      amount: data.amount,
      salesperson: data.salespersonId,
    });
    return response.data;
  }

  // Get sync status
  async getSyncStatus(): Promise<{ pending: number; failed: number; total: number }> {
    return await offlineStorage.getSyncStats();
  }

  // Subscribe to sync status changes
  subscribe(listener: (status: SyncStatus) => void): () => void {
    this.statusListeners.push(listener);
    return () => {
      this.statusListeners = this.statusListeners.filter((l) => l !== listener);
    };
  }

  private notifyStatus(status: SyncStatus) {
    this.statusListeners.forEach((listener) => listener(status));
  }

  // Force sync now
  async forceSync(): Promise<SyncResult> {
    return await this.syncAll();
  }

  // Clear all synced items
  async clearSyncedItems(): Promise<void> {
    await offlineStorage.clearOldSyncedItems(0);
  }
}

export interface SyncStatus {
  isSyncing: boolean;
  lastSync: Date | null;
}

export interface SyncResult {
  success: boolean;
  synced: number;
  failed: number;
  reason?: string;
}

// Singleton instance
export const syncService = new SyncService();
export default syncService;
