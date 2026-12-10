import Dexie, { Table } from 'dexie';

// Types for offline storage
export interface OfflineShopDelivery {
  id?: number;
  shopId: number;
  productId: number;
  quantity: number;
  price: number;
  salespersonId: number;
  createdAt: string;
  synced: boolean;
  syncError?: string;
  remoteId?: number;
}

export interface OfflineShopReturn {
  id?: number;
  shopId: number;
  productId: number;
  quantity: number;
  reason?: string;
  salespersonId: number;
  createdAt: string;
  synced: boolean;
  syncError?: string;
  remoteId?: number;
}

export interface OfflineShopPayment {
  id?: number;
  shopId: number;
  amount: number;
  paymentType: 'cash' | 'card' | 'transfer';
  salespersonId: number;
  createdAt: string;
  synced: boolean;
  syncError?: string;
  remoteId?: number;
}

export interface OfflineVehicleReturn {
  id?: number;
  vehicleId: number;
  productId: number;
  quantity: number;
  salespersonId: number;
  createdAt: string;
  synced: boolean;
  syncError?: string;
  remoteId?: number;
}

export interface OfflineDealerPayment {
  id?: number;
  dealerId: number;
  amount: number;
  salespersonId: number;
  createdAt: string;
  synced: boolean;
  syncError?: string;
  remoteId?: number;
}

export interface SyncQueueItem {
  id?: number;
  type: 'shop_delivery' | 'shop_return' | 'shop_payment' | 'vehicle_return' | 'dealer_payment';
  data: any;
  createdAt: string;
  retryCount: number;
  lastError?: string;
}

export interface LocalData {
  id?: number;
  key: string;
  value: any;
  updatedAt: string;
}

// Dexie database definition
export class OfflineDatabase extends Dexie {
  shopDeliveries!: Table<OfflineShopDelivery, number>;
  shopReturns!: Table<OfflineShopReturn, number>;
  shopPayments!: Table<OfflineShopPayment, number>;
  vehicleReturns!: Table<OfflineVehicleReturn, number>;
  dealerPayments!: Table<OfflineDealerPayment, number>;
  syncQueue!: Table<SyncQueueItem, number>;
  localData!: Table<LocalData, number>;

  constructor() {
    super('DealerOfflineDB');
    
    this.version(1).stores({
      shopDeliveries: '++id, shopId, productId, salespersonId, synced, createdAt',
      shopReturns: '++id, shopId, productId, salespersonId, synced, createdAt',
      shopPayments: '++id, shopId, salespersonId, synced, createdAt',
      vehicleReturns: '++id, vehicleId, productId, salespersonId, synced, createdAt',
      dealerPayments: '++id, dealerId, salespersonId, synced, createdAt',
      syncQueue: '++id, type, createdAt, retryCount',
      localData: '++id, key, updatedAt',
    });
  }
}

export const db = new OfflineDatabase();

// Helper functions for offline operations
export const offlineStorage = {
  // Save shop delivery
  async saveShopDelivery(data: Omit<OfflineShopDelivery, 'id' | 'synced' | 'createdAt'>) {
    const item: OfflineShopDelivery = {
      ...data,
      synced: false,
      createdAt: new Date().toISOString(),
    };
    const id = await db.shopDeliveries.add(item);
    await this.addToSyncQueue('shop_delivery', { ...item, id });
    return id;
  },

  // Save shop return
  async saveShopReturn(data: Omit<OfflineShopReturn, 'id' | 'synced' | 'createdAt'>) {
    const item: OfflineShopReturn = {
      ...data,
      synced: false,
      createdAt: new Date().toISOString(),
    };
    const id = await db.shopReturns.add(item);
    await this.addToSyncQueue('shop_return', { ...item, id });
    return id;
  },

  // Save shop payment
  async saveShopPayment(data: Omit<OfflineShopPayment, 'id' | 'synced' | 'createdAt'>) {
    const item: OfflineShopPayment = {
      ...data,
      synced: false,
      createdAt: new Date().toISOString(),
    };
    const id = await db.shopPayments.add(item);
    await this.addToSyncQueue('shop_payment', { ...item, id });
    return id;
  },

  // Save vehicle return
  async saveVehicleReturn(data: Omit<OfflineVehicleReturn, 'id' | 'synced' | 'createdAt'>) {
    const item: OfflineVehicleReturn = {
      ...data,
      synced: false,
      createdAt: new Date().toISOString(),
    };
    const id = await db.vehicleReturns.add(item);
    await this.addToSyncQueue('vehicle_return', { ...item, id });
    return id;
  },

  // Save dealer payment
  async saveDealerPayment(data: Omit<OfflineDealerPayment, 'id' | 'synced' | 'createdAt'>) {
    const item: OfflineDealerPayment = {
      ...data,
      synced: false,
      createdAt: new Date().toISOString(),
    };
    const id = await db.dealerPayments.add(item);
    await this.addToSyncQueue('dealer_payment', { ...item, id });
    return id;
  },

  // Add to sync queue
  async addToSyncQueue(type: SyncQueueItem['type'], data: any) {
    const item: SyncQueueItem = {
      type,
      data,
      createdAt: new Date().toISOString(),
      retryCount: 0,
    };
    return await db.syncQueue.add(item);
  },

  // Get all unsynced items
  async getUnsyncedItems() {
    return await db.syncQueue.orderBy('createdAt').toArray();
  },

  // Mark item as synced
  async markAsSynced(id: number, remoteId?: number) {
    const item = await db.syncQueue.get(id);
    if (item) {
      await db.syncQueue.delete(id);
      // Update the original record
      const table = this.getTableForType(item.type);
      if (table && item.data.id) {
        await table.update(item.data.id, { synced: true, remoteId });
      }
    }
  },

  // Update retry count
  async updateRetryCount(id: number, error: string) {
    const item = await db.syncQueue.get(id);
    if (item) {
      await db.syncQueue.update(id, {
        retryCount: item.retryCount + 1,
        lastError: error,
      });
    }
  },

  // Get table for type
 getTableForType(type: string) {
    switch (type) {
      case 'shop_delivery':
        return db.shopDeliveries;
      case 'shop_return':
        return db.shopReturns;
      case 'shop_payment':
        return db.shopPayments;
      case 'vehicle_return':
        return db.vehicleReturns;
      case 'dealer_payment':
        return db.dealerPayments;
      default:
        return null;
    }
  },

  // Local data storage (for settings, cache, etc.)
  async setLocalData(key: string, value: any) {
    const existing = await db.localData.where('key').equals(key).first();
    if (existing) {
      await db.localData.update(existing.id!, { value, updatedAt: new Date().toISOString() });
    } else {
      await db.localData.add({ key, value, updatedAt: new Date().toISOString() });
    }
  },

  async getLocalData(key: string) {
    const item = await db.localData.where('key').equals(key).first();
    return item?.value;
  },

  // Get sync stats
  async getSyncStats() {
    const total = await db.syncQueue.count();
    const pending = await db.syncQueue.where('retryCount').below(5).count();
    const failed = await db.syncQueue.where('retryCount').aboveOrEqual(5).count();
    return { total, pending, failed };
  },

  // Clear synced items older than specified days
  async clearOldSyncedItems(days: number = 7) {
    const cutoff = new Date();
    cutoff.setDate(cutoff.getDate() - days);
    const cutoffStr = cutoff.toISOString();

    await db.shopDeliveries.where('createdAt').below(cutoffStr).and((item: OfflineShopDelivery) => item.synced === true).delete();
    await db.shopReturns.where('createdAt').below(cutoffStr).and((item: OfflineShopReturn) => item.synced === true).delete();
    await db.shopPayments.where('createdAt').below(cutoffStr).and((item: OfflineShopPayment) => item.synced === true).delete();
    await db.vehicleReturns.where('createdAt').below(cutoffStr).and((item: OfflineVehicleReturn) => item.synced === true).delete();
    await db.dealerPayments.where('createdAt').below(cutoffStr).and((item: OfflineDealerPayment) => item.synced === true).delete();
  },
};
