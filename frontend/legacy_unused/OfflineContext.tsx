import React, { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { networkService, NetworkStatus } from '../api/networkService';
import { syncService } from '../api/syncService';
import { localServerService } from '../api/localServerService';

interface OfflineContextType {
  networkStatus: NetworkStatus;
  isOnline: boolean;
  isLocalNetwork: boolean;
  hasInternet: boolean;
  pendingSyncCount: number;
  forceSync: () => Promise<void>;
  fetchFromLocalServer: () => Promise<{
    shopDeliveries: number;
    shopReturns: number;
    shopPayments: number;
    vehicleReturns: number;
    dealerPayments: number;
    total: number;
  }>;
  waitForReplication: (
    onProgress: (progress: number, salespersonName?: string) => void
  ) => Promise<{
    shopDeliveries: number;
    shopReturns: number;
    shopPayments: number;
    vehicleReturns: number;
    dealerPayments: number;
    total: number;
  }>;
  subscribeToSyncProgress: (callback: (current: number, total: number) => void) => () => void;
}

const OfflineContext = createContext<OfflineContextType | null>(null);

export function useOffline() {
  const context = useContext(OfflineContext);
  if (!context) {
    throw new Error('useOffline must be used within OfflineProvider');
  }
  return context;
}

interface OfflineProviderProps {
  children: ReactNode;
}

export const OfflineProvider: React.FC<OfflineProviderProps> = ({ children }) => {
  const [networkStatus, setNetworkStatus] = useState<NetworkStatus>({
    isOnline: navigator.onLine,
    isLocalNetwork: false,
    localIp: null,
    hasInternet: false,
  });
  const [pendingSyncCount, setPendingSyncCount] = useState(0);

  useEffect(() => {
    // Initialize network service
    networkService.checkNetworkStatus();

    // Subscribe to network changes
    const unsubscribeNetwork = networkService.subscribe((status) => {
      setNetworkStatus(status);
    });

    // Start auto sync
    syncService.startAutoSync();

    // Update pending count
    const updatePendingCount = async () => {
      const stats = await syncService.getSyncStatus();
      setPendingSyncCount(stats.pending);
    };

    updatePendingCount();
    const countInterval = setInterval(updatePendingCount, 5000);

    // Fetch from local server periodically
    const fetchInterval = setInterval(async () => {
      if (networkStatus.isLocalNetwork) {
        await localServerService.fetchPendingData();
      }
    }, 10000);

    return () => {
      unsubscribeNetwork();
      syncService.stopAutoSync();
      clearInterval(countInterval);
      clearInterval(fetchInterval);
    };
  }, []);

  const forceSync = async () => {
    await syncService.forceSync();
    const stats = await syncService.getSyncStatus();
    setPendingSyncCount(stats.pending);
  };

  const fetchFromLocalServer = async () => {
    return await localServerService.fetchPendingData();
  };

  const waitForReplication = async (
    onProgress: (progress: number, salespersonName?: string) => void
  ) => {
    return await localServerService.waitForReplication(onProgress);
  };

  const subscribeToSyncProgress = (callback: (current: number, total: number) => void) => {
    return syncService.subscribeToProgress(callback);
  };

  const value: OfflineContextType = {
    networkStatus,
    isOnline: networkStatus.isOnline,
    isLocalNetwork: networkStatus.isLocalNetwork,
    hasInternet: networkStatus.hasInternet,
    pendingSyncCount,
    forceSync,
    fetchFromLocalServer,
    waitForReplication,
    subscribeToSyncProgress,
  };

  return (
    <OfflineContext.Provider value={value}>
      {children}
    </OfflineContext.Provider>
  );
};

export default OfflineContext;
