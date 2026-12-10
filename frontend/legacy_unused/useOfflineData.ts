// React hook for working with offline data
import { useLiveQuery } from 'dexie-react-hooks';
import { db, offlineStorage, OfflineShopDelivery, OfflineShopReturn, OfflineShopPayment } from './db';
import { syncService } from './syncService';
import { networkService } from './networkService';
import { useState, useEffect, useCallback } from 'react';

// Hook to get all shop deliveries (local + remote)
export function useShopDeliveries() {
  const localDeliveries = useLiveQuery(
    () => db.shopDeliveries.orderBy('createdAt').reverse().toArray(),
    []
  );

  return {
    data: localDeliveries || [],
    isLoading: localDeliveries === undefined,
  };
}

// Hook to get all shop returns (local + remote)
export function useShopReturns() {
  const localReturns = useLiveQuery(
    () => db.shopReturns.orderBy('createdAt').reverse().toArray(),
    []
  );

  return {
    data: localReturns || [],
    isLoading: localReturns === undefined,
  };
}

// Hook to get all shop payments (local + remote)
export function useShopPayments() {
  const localPayments = useLiveQuery(
    () => db.shopPayments.orderBy('createdAt').reverse().toArray(),
    []
  );

  return {
    data: localPayments || [],
    isLoading: localPayments === undefined,
  };
}

// Hook to get sync status
export function useSyncStatus() {
  const [syncStatus, setSyncStatus] = useState({
    isSyncing: false,
    lastSync: null as Date | null,
    pending: 0,
    failed: 0,
  });

  useEffect(() => {
    const unsubscribe = syncService.subscribe((status) => {
      setSyncStatus((prev) => ({
        ...prev,
        isSyncing: status.isSyncing,
        lastSync: status.lastSync,
      }));
    });

    // Update pending count
    const updateCount = async () => {
      const stats = await syncService.getSyncStatus();
      setSyncStatus((prev) => ({
        ...prev,
        pending: stats.pending,
        failed: stats.failed,
      }));
    };

    updateCount();
    const interval = setInterval(updateCount, 5000);

    return () => {
      unsubscribe();
      clearInterval(interval);
    };
  }, []);

  return syncStatus;
}

// Hook to get network status
export function useNetworkStatus() {
  const [status, setStatus] = useState(networkService.getStatus());

  useEffect(() => {
    const unsubscribe = networkService.subscribe((newStatus) => {
      setStatus(newStatus);
    });

    return unsubscribe;
  }, []);

  return status;
}

// Hook to save shop delivery offline
export function useSaveShopDelivery() {
  const save = useCallback(async (data: {
    shopId: number;
    productId: number;
    quantity: number;
    price: number;
    salespersonId: number;
  }) => {
    // Try to save to server if online
    if (networkService.canSync()) {
      try {
        const api = (await import('./client')).default;
        await api.post('/shop-deliveries/', {
          shop: data.shopId,
          product: data.productId,
          quantity: data.quantity,
          price: data.price,
          salesperson: data.salespersonId,
        });
        return { success: true, synced: true };
      } catch {
        // Fall through to offline save
      }
    }

    // Save offline
    const id = await offlineStorage.saveShopDelivery(data);
    return { success: true, synced: false, id };
  }, []);

  return save;
}

// Hook to save shop return offline
export function useSaveShopReturn() {
  const save = useCallback(async (data: {
    shopId: number;
    productId: number;
    quantity: number;
    reason?: string;
    salespersonId: number;
  }) => {
    if (networkService.canSync()) {
      try {
        const api = (await import('./client')).default;
        await api.post('/shop-returns/', {
          shop: data.shopId,
          product: data.productId,
          quantity: data.quantity,
          reason: data.reason,
          salesperson: data.salespersonId,
        });
        return { success: true, synced: true };
      } catch {
        // Fall through to offline save
      }
    }

    const id = await offlineStorage.saveShopReturn(data);
    return { success: true, synced: false, id };
  }, []);

  return save;
}

// Hook to save shop payment offline
export function useSaveShopPayment() {
  const save = useCallback(async (data: {
    shopId: number;
    amount: number;
    paymentType: 'cash' | 'card' | 'transfer';
    salespersonId: number;
  }) => {
    if (networkService.canSync()) {
      try {
        const api = (await import('./client')).default;
        await api.post('/shop-payments/', {
          shop: data.shopId,
          amount: data.amount,
          payment_type: data.paymentType,
          salesperson: data.salespersonId,
        });
        return { success: true, synced: true };
      } catch {
        // Fall through to offline save
      }
    }

    const id = await offlineStorage.saveShopPayment(data);
    return { success: true, synced: false, id };
  }, []);

  return save;
}

// Hook to force sync
export function useForceSync() {
  const [isSyncing, setIsSyncing] = useState(false);
  const [result, setResult] = useState<{ synced: number; failed: number } | null>(null);

  const sync = useCallback(async () => {
    setIsSyncing(true);
    try {
      const syncResult = await syncService.forceSync();
      setResult({ synced: syncResult.synced, failed: syncResult.failed });
    } finally {
      setIsSyncing(false);
    }
  }, []);

  return { sync, isSyncing, result };
}
