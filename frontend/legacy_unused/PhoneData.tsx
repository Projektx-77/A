import React, { useState, useEffect, useCallback } from 'react';
import {
  Card,
  Button,
  Space,
  Tag,
  Input,
  Modal,
  Progress,
  Typography,
  Row,
  Col,
  Statistic,
  Alert,
  Divider,
  List,
  message,
  Tooltip,
} from 'antd';
import {
  SyncOutlined,
  CloudDownloadOutlined,
  CloudUploadOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  ExclamationCircleOutlined,
  WifiOutlined,
  GlobalOutlined,
  MobileOutlined,
  DesktopOutlined,
  LoadingOutlined,
  CopyOutlined,
} from '@ant-design/icons';
import { useOffline } from '../../contexts/OfflineContext';
import { localServerService } from '../../api/localServerService';
import { syncService } from '../../api/syncService';

const { Title, Text } = Typography;

interface ReplicationStatus {
  status: 'idle' | 'waiting' | 'receiving' | 'processing' | 'completed' | 'error';
  salespersonName?: string;
  progress: number;
  message: string;
  receivedCount?: number;
}

interface SyncProgress {
  current: number;
  total: number;
  percentage: number;
  isSyncing: boolean;
}

const PhoneData: React.FC = () => {
  const { isLocalNetwork, hasInternet, networkStatus } = useOffline();

  // Replication state
  const [replicationStatus, setReplicationStatus] = useState<ReplicationStatus>({
    status: 'idle',
    progress: 0,
    message: '',
  });
  const [showIpModal, setShowIpModal] = useState(false);
  const [manualIp, setManualIp] = useState('');

  // Sync state
  const [syncProgress, setSyncProgress] = useState<SyncProgress>({
    current: 0,
    total: 0,
    percentage: 0,
    isSyncing: false,
  });

  // Pending data counts
  const [pendingCounts, setPendingCounts] = useState({
    deliveries: 0,
    returns: 0,
    payments: 0,
    total: 0,
  });

  // Server info with loading state
  const [serverInfo, setServerInfo] = useState<{
    ip: string;
    port: number;
  } | null>(null);
  const [ipLoading, setIpLoading] = useState(true);

  // Get local IP address with proper timeout and fallback
  useEffect(() => {
    let isMounted = true;
    let timeoutId: number | null = null;

    const getLocalInfo = () => {
      setIpLoading(true);

      try {
        const pc = new RTCPeerConnection({ iceServers: [] });
        pc.createDataChannel('');

        pc.onicecandidate = (event) => {
          if (event.candidate && isMounted) {
            const candidate = event.candidate.candidate;
            const ipMatch = candidate.match(/(\d{1,3}\.){3}\d{1,3}/);
            if (ipMatch) {
              const ip = ipMatch[0];
              // Check for private IP ranges
              if (
                ip.startsWith('192.168.') ||
                ip.startsWith('10.') ||
                (ip.startsWith('172.') && parseInt(ip.split('.')[1]) >= 16 && parseInt(ip.split('.')[1]) <= 31)
              ) {
                setServerInfo({ ip, port: 8765 });
                setIpLoading(false);
                pc.close();
                if (timeoutId) {
                  clearTimeout(timeoutId);
                  timeoutId = null;
                }
              }
            }
          }
        };

        pc.createOffer().then((offer) => pc.setLocalDescription(offer));

        // Timeout fallback after 3 seconds
        timeoutId = window.setTimeout(() => {
          if (isMounted && ipLoading) {
            // Use network service IP or fallback
            const fallbackIp = networkStatus.localIp || '192.168.1.100';
            setServerInfo({ ip: fallbackIp, port: 8765 });
            setIpLoading(false);
            pc.close();
          }
        }, 3000);
      } catch {
        // Fallback on error
        if (isMounted) {
          const fallbackIp = networkStatus.localIp || '192.168.1.100';
          setServerInfo({ ip: fallbackIp, port: 8765 });
          setIpLoading(false);
        }
      }
    };

    getLocalInfo();

    return () => {
      isMounted = false;
      if (timeoutId) {
        clearTimeout(timeoutId);
      }
    };
  }, [networkStatus.localIp]);

  // Update pending counts periodically
  useEffect(() => {
    const updateCounts = async () => {
      try {
        const stats = await syncService.getSyncStatus();
        setPendingCounts({
          deliveries: stats.pending,
          returns: 0,
          payments: 0,
          total: stats.pending,
        });
      } catch {
        // Ignore errors
      }
    };

    updateCounts();
    const interval = setInterval(updateCounts, 5000);
    return () => clearInterval(interval);
  }, []);

  // Auto-sync after replication completes
  const autoSyncAfterReplication = useCallback(async () => {
    if (!hasInternet) {
      return;
    }

    setSyncProgress({
      current: 0,
      total: pendingCounts.total,
      percentage: 0,
      isSyncing: true,
    });

    try {
      const unsubscribe = syncService.subscribeToProgress((current, total) => {
        const percentage = total > 0 ? Math.round((current / total) * 100) : 0;
        setSyncProgress({
          current,
          total,
          percentage,
          isSyncing: current < total,
        });
      });

      const result = await syncService.forceSync();

      setSyncProgress({
        current: result.synced,
        total: result.synced + result.failed,
        percentage: 100,
        isSyncing: false,
      });

      message.success(`Автосинхронизация завершена: ${result.synced} записей`);
      unsubscribe();
    } catch {
      setSyncProgress((prev) => ({ ...prev, isSyncing: false }));
    }
  }, [hasInternet, pendingCounts.total]);

  // Handle "Получить репликат" button
  const handleGetReplica = useCallback(async () => {
    if (!isLocalNetwork) {
      message.error('Не подключено к локальной сети');
      return;
    }

    setReplicationStatus({
      status: 'waiting',
      progress: 0,
      message: 'Ожидание подключения телефона...',
    });
    setShowIpModal(true);

    try {
      const result = await localServerService.waitForReplication((progress, salespersonName) => {
        setReplicationStatus({
          status: 'receiving',
          progress,
          message: `Получение данных от ${salespersonName || 'торгового представителя'}...`,
          salespersonName,
        });
      });

      setReplicationStatus({
        status: 'processing',
        progress: 90,
        message: 'Обработка полученных данных...',
      });

      // Process received data
      await new Promise((resolve) => setTimeout(resolve, 500));

      setReplicationStatus({
        status: 'completed',
        progress: 100,
        message: 'Репликат готов!',
        receivedCount: result.total,
      });

      message.success(`Репликат получено: ${result.total} записей`);
      setShowIpModal(false);

      // Auto-sync with server if internet is available
      if (hasInternet && result.total > 0) {
        setTimeout(() => {
          message.info('Начинается автосинхронизация с сервером...');
          autoSyncAfterReplication();
        }, 1000);
      }
    } catch (error) {
      setReplicationStatus({
        status: 'error',
        progress: 0,
        message: error instanceof Error ? error.message : 'Ошибка при получении репликата',
      });
      message.error('Ошибка при получении репликата');
    }
  }, [isLocalNetwork, hasInternet, autoSyncAfterReplication]);

  // Handle manual IP connection
  const handleManualConnect = useCallback(async () => {
    if (!manualIp) {
      message.warning('Введите IP-адрес');
      return;
    }

    localServerService.setServerIp(manualIp);
    setShowIpModal(false);
    handleGetReplica();
  }, [manualIp, handleGetReplica]);

  // Handle sync with server
  const handleSync = useCallback(async () => {
    if (!hasInternet) {
      message.error('Нет подключения к интернету');
      return;
    }

    setSyncProgress({
      current: 0,
      total: pendingCounts.total,
      percentage: 0,
      isSyncing: true,
    });

    try {
      const unsubscribe = syncService.subscribeToProgress((current, total) => {
        const percentage = total > 0 ? Math.round((current / total) * 100) : 0;
        setSyncProgress({
          current,
          total,
          percentage,
          isSyncing: current < total,
        });
      });

      const result = await syncService.forceSync();

      setSyncProgress({
        current: result.synced,
        total: result.synced + result.failed,
        percentage: 100,
        isSyncing: false,
      });

      message.success(`Синхронизировано: ${result.synced}, ошибок: ${result.failed}`);
      unsubscribe();
    } catch {
      setSyncProgress((prev) => ({ ...prev, isSyncing: false }));
      message.error('Ошибка синхронизации');
    }
  }, [hasInternet, pendingCounts.total]);

  // Get status color
  const getStatusColor = (status: ReplicationStatus['status']) => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'error':
        return 'error';
      case 'receiving':
      case 'processing':
        return 'processing';
      case 'waiting':
        return 'warning';
      default:
        return 'default';
    }
  };

  return (
    <div>
      {/* Header with network status */}
      <Card style={{ marginBottom: 16 }}>
        <Row gutter={[16, 16]} align="middle">
          <Col span={8}>
            <Statistic
              title="Локальная сеть"
              value={isLocalNetwork ? 'Подключено' : 'Нет подключения'}
              valueStyle={{ color: isLocalNetwork ? '#52c41a' : '#ff4d4f', fontSize: 16 }}
              prefix={isLocalNetwork ? <WifiOutlined /> : <ExclamationCircleOutlined />}
            />
          </Col>
          <Col span={8}>
            <Statistic
              title="Интернет"
              value={hasInternet ? 'Доступен' : 'Недоступен'}
              valueStyle={{ color: hasInternet ? '#52c41a' : '#faad14', fontSize: 16 }}
              prefix={hasInternet ? <GlobalOutlined /> : <ExclamationCircleOutlined />}
            />
          </Col>
          <Col span={8}>
            <Statistic
              title="Ожидает синхронизации"
              value={pendingCounts.total}
              valueStyle={{ color: pendingCounts.total > 0 ? '#faad14' : '#52c41a', fontSize: 16 }}
              prefix={pendingCounts.total > 0 ? <ClockCircleOutlined /> : <CheckCircleOutlined />}
            />
          </Col>
        </Row>
      </Card>

      {/* Replication Section */}
      <Card
        title={
          <Space>
            <MobileOutlined />
            <span>Репликация данных с телефона</span>
          </Space>
        }
        style={{ marginBottom: 16 }}
        extra={
          <Tag color={getStatusColor(replicationStatus.status)}>
            {replicationStatus.status === 'idle' && 'Готов'}
            {replicationStatus.status === 'waiting' && 'Ожидание'}
            {replicationStatus.status === 'receiving' && 'Получение'}
            {replicationStatus.status === 'processing' && 'Обработка'}
            {replicationStatus.status === 'completed' && 'Завершено'}
            {replicationStatus.status === 'error' && 'Ошибка'}
          </Tag>
        }
      >
        {replicationStatus.status !== 'idle' && (
          <div style={{ marginBottom: 16 }}>
            {replicationStatus.salespersonName && (
              <Alert
                type="info"
                showIcon
                message={`Торговый представитель: ${replicationStatus.salespersonName}`}
                style={{ marginBottom: 8 }}
              />
            )}
            <Progress
              percent={replicationStatus.progress}
              status={
                replicationStatus.status === 'error'
                  ? 'exception'
                  : replicationStatus.status === 'completed'
                  ? 'success'
                  : 'active'
              }
            />
            <Text type="secondary" style={{ marginTop: 4, display: 'block' }}>
              {replicationStatus.message}
            </Text>
          </div>
        )}

        {replicationStatus.status === 'completed' && replicationStatus.receivedCount !== undefined && (
          <Alert
            type="success"
            showIcon
            message={`Репликат готов! Получено ${replicationStatus.receivedCount} записей`}
            style={{ marginBottom: 16 }}
          />
        )}

        <Row gutter={[16, 16]}>
          <Col span={12}>
            <Card size="small" title="Компьютер (мини-база)">
              <Space direction="vertical" style={{ width: '100%' }}>
                <Text strong>
                  <DesktopOutlined /> IP-адрес компьютера:
                </Text>
                <Input
                  value={ipLoading ? 'Определение...' : serverInfo?.ip || 'Не определён'}
                  readOnly
                  suffix={
                    ipLoading ? (
                      <LoadingOutlined />
                    ) : serverInfo?.ip ? (
                      <Button
                        type="link"
                        size="small"
                        icon={<CopyOutlined />}
                        onClick={() => {
                          navigator.clipboard.writeText(serverInfo.ip);
                          message.success('IP скопирован в буфер обмена');
                        }}
                      >
                        Копировать
                      </Button>
                    ) : (
                      <Text type="secondary">Недоступен</Text>
                    )
                  }
                />
                <Text type="secondary" style={{ fontSize: 12 }}>
                  Порт: {serverInfo?.port || 8765}
                </Text>
                <Divider style={{ margin: '8px 0' }} />
                <Tooltip title={isLocalNetwork ? 'Нажмите для получения данных с телефонов' : 'Требуется подключение к локальной сети'}>
                  <Button
                    type="primary"
                    icon={<CloudDownloadOutlined />}
                    onClick={handleGetReplica}
                    disabled={!isLocalNetwork || replicationStatus.status === 'receiving'}
                    block
                  >
                    Получить репликат
                  </Button>
                </Tooltip>
              </Space>
            </Card>
          </Col>
          <Col span={12}>
            <Card size="small" title="Телефон (торговый представитель)">
              <Space direction="vertical" style={{ width: '100%' }}>
                <Text strong>
                  <MobileOutlined /> Подключение к компьютеру:
                </Text>
                <Text type="secondary">
                  Для отправки данных введите IP-адрес компьютера в приложении на телефоне
                </Text>
                <Divider style={{ margin: '8px 0' }} />
                <Card size="small" style={{ background: '#f5f5f5' }}>
                  <Text strong>Инструкция для телефона:</Text>
                  <ol style={{ marginTop: 8, paddingLeft: 20 }}>
                    <li>Откройте приложение на телефоне</li>
                    <li>Перейдите в раздел "Репликация"</li>
                    <li>Нажмите кнопку "Репликать"</li>
                    <li>
                      Введите IP-адрес: <Text code copyable>{serverInfo?.ip || 'загрузка...'}</Text>
                    </li>
                    <li>Нажмите "Отправить"</li>
                  </ol>
                </Card>
              </Space>
            </Card>
          </Col>
        </Row>
      </Card>

      {/* Sync Section */}
      <Card
        title={
          <Space>
            <CloudUploadOutlined />
            <span>Синхронизация с сервером</span>
          </Space>
        }
        style={{ marginBottom: 16 }}
      >
        {syncProgress.isSyncing && (
          <div style={{ marginBottom: 16 }}>
            <Progress
              percent={syncProgress.percentage}
              status="active"
              format={(percent) => `${percent}% (${syncProgress.current}/${syncProgress.total})`}
            />
            <Text type="secondary" style={{ marginTop: 4, display: 'block' }}>
              Синхронизация данных с сервером...
            </Text>
          </div>
        )}

        <Row gutter={[16, 16]} align="middle">
          <Col span={16}>
            <Space direction="vertical">
              <Text>
                Данные будут отправлены на сервер Django для обработки и хранения.
              </Text>
              <Text type="secondary">
                Ожидает синхронизации: <Tag color="orange">{pendingCounts.total} записей</Tag>
              </Text>
            </Space>
          </Col>
          <Col span={8}>
            <Tooltip title={hasInternet ? 'Нажмите для начала синхронизации' : 'Требуется подключение к интернету'}>
              <Button
                type="primary"
                icon={<SyncOutlined spin={syncProgress.isSyncing} />}
                onClick={handleSync}
                disabled={!hasInternet || syncProgress.isSyncing || pendingCounts.total === 0}
                block
                size="large"
              >
                {syncProgress.isSyncing ? 'Синхронизация...' : 'Синхронизировать'}
              </Button>
            </Tooltip>
          </Col>
        </Row>
      </Card>

      {/* Offline Mode Info */}
      <Card title="Оффлайн-режим" size="small">
        <Row gutter={[16, 16]}>
          <Col span={12}>
            <Title level={5}>Работает без интернета:</Title>
            <List size="small">
              <List.Item>✓ Создание записей о доставках</List.Item>
              <List.Item>✓ Создание записей о возвратах</List.Item>
              <List.Item>✓ Создание записей об оплате</List.Item>
              <List.Item>✓ Просмотр локальных данных</List.Item>
              <List.Item>✓ Репликация между устройствами</List.Item>
            </List>
          </Col>
          <Col span={12}>
            <Title level={5}>Требует интернет:</Title>
            <List size="small">
              <List.Item>✗ Первый вход в аккаунт</List.Item>
              <List.Item>✗ Повторный вход после выхода</List.Item>
              <List.Item>✗ Синхронизация с сервером</List.Item>
              <List.Item>✗ Загрузка обновлений</List.Item>
            </List>
          </Col>
        </Row>
      </Card>

      {/* Manual IP Modal */}
      <Modal
        title="Подключение к серверу"
        open={showIpModal}
        onCancel={() => {
          setShowIpModal(false);
          setReplicationStatus({ status: 'idle', progress: 0, message: '' });
        }}
        footer={[
          <Button key="cancel" onClick={() => setShowIpModal(false)}>
            Отмена
          </Button>,
          <Button key="connect" type="primary" onClick={handleManualConnect}>
            Подключиться
          </Button>,
        ]}
      >
        <Space direction="vertical" style={{ width: '100%' }}>
          <Text>Введите IP-адрес сервера вручную:</Text>
          <Input
            placeholder="Например: 192.168.1.100"
            value={manualIp}
            onChange={(e) => setManualIp(e.target.value)}
            onPressEnter={handleManualConnect}
          />
          <Text type="secondary" style={{ fontSize: 12 }}>
            Или используйте автоматическое определение при подключении к локальной сети
          </Text>
        </Space>
      </Modal>
    </div>
  );
};

export default PhoneData;
