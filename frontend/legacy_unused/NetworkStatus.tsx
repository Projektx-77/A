import React, { useState, useEffect } from 'react';
import { Badge, Tooltip, Spin } from 'antd';
import { 
  WifiOutlined, 
  CloudOutlined,
  SyncOutlined,
  ExclamationCircleOutlined,
} from '@ant-design/icons';
import { networkService, NetworkStatus as NetStatus } from '../api/networkService';
import { syncService, SyncStatus } from '../api/syncService';

interface NetworkStatusProps {
  showDetails?: boolean;
}

const NetworkStatus: React.FC<NetworkStatusProps> = ({ showDetails = false }) => {
  const [networkStatus, setNetworkStatus] = useState<NetStatus>({
    isOnline: navigator.onLine,
    isLocalNetwork: false,
    localIp: null,
    hasInternet: false,
  });
  const [syncStatus, setSyncStatus] = useState<SyncStatus>({
    isSyncing: false,
    lastSync: null,
  });
  const [pendingCount, setPendingCount] = useState(0);

  useEffect(() => {
    // Subscribe to network status changes
    const unsubscribeNetwork = networkService.subscribe((status) => {
      setNetworkStatus(status);
    });

    // Subscribe to sync status changes
    const unsubscribeSync = syncService.subscribe((status) => {
      setSyncStatus(status);
    });

    // Update pending count periodically
    const updatePendingCount = async () => {
      const stats = await syncService.getSyncStatus();
      setPendingCount(stats.pending);
    };

    updatePendingCount();
    const countInterval = setInterval(updatePendingCount, 5000);

    return () => {
      unsubscribeNetwork();
      unsubscribeSync();
      clearInterval(countInterval);
    };
  }, []);

  const getStatusColor = () => {
    if (networkStatus.hasInternet) return 'success';
    if (networkStatus.isLocalNetwork) return 'warning';
    return 'error';
  };

  const getStatusText = () => {
    if (networkStatus.hasInternet) return 'Онлайн';
    if (networkStatus.isLocalNetwork) return 'Локальная сеть';
    return 'Офлайн';
  };

  const getStatusIcon = () => {
    if (syncStatus.isSyncing) {
      return <SyncOutlined spin />;
    }
    if (networkStatus.hasInternet) {
      return <CloudOutlined />;
    }
    if (networkStatus.isLocalNetwork) {
      return <WifiOutlined />;
    }
    return <WifiOutlined />;
  };

  if (!showDetails) {
    return (
      <Tooltip title={`Статус: ${getStatusText()}${pendingCount > 0 ? ` | Ожидает синхронизации: ${pendingCount}` : ''}`}>
        <Badge count={pendingCount > 0 ? pendingCount : 0} size="small">
          <span style={{ 
            color: networkStatus.hasInternet ? '#52c41a' : networkStatus.isLocalNetwork ? '#faad14' : '#ff4d4f',
            fontSize: '16px',
            cursor: 'pointer',
          }}>
            {getStatusIcon()}
          </span>
        </Badge>
      </Tooltip>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', padding: '12px', background: '#f5f5f5', borderRadius: '8px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <Badge status={getStatusColor()} />
        <span style={{ fontWeight: 'bold' }}>{getStatusText()}</span>
        {syncStatus.isSyncing && <SyncOutlined spin />}
      </div>
      
      {networkStatus.localIp && (
        <div style={{ fontSize: '12px', color: '#666' }}>
          IP: {networkStatus.localIp}
        </div>
      )}
      
      {pendingCount > 0 && (
        <div style={{ 
          display: 'flex', 
          alignItems: 'center', 
          gap: '4px',
          fontSize: '12px', 
          color: '#faad14' 
        }}>
          <ExclamationCircleOutlined />
          <span>Ожидает синхронизации: {pendingCount}</span>
        </div>
      )}
      
      {syncStatus.lastSync && (
        <div style={{ fontSize: '12px', color: '#666' }}>
          Последняя синхронизация: {syncStatus.lastSync.toLocaleTimeString()}
        </div>
      )}
    </div>
  );
};

export default NetworkStatus;
