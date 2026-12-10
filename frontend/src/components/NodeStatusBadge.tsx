import React from 'react';
import { Badge, Button, Tooltip } from 'antd';
import { CloudOutlined, CloudSyncOutlined, DisconnectOutlined, WarningOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useNodeStatus } from '../api/nodeStatus';

/** Индикатор в шапке: только на сервере дилера. Показывает связь с центральным и очередь. */
const NodeStatusBadge: React.FC<{ syncPath: string }> = ({ syncPath }) => {
  const { status } = useNodeStatus(15000);
  const navigate = useNavigate();
  if (!status || status.role !== 'local') return null;

  const pending = status.pending_count || 0;
  const rejected = status.rejected?.length || 0;
  let color = '#52c41a';
  let icon = <CloudOutlined />;
  let text = 'Синхронизировано';

  if (status.phase && status.phase !== 'idle') {
    color = '#1677ff';
    icon = <CloudSyncOutlined spin />;
    text = 'Синхронизация…';
  } else if (rejected > 0 || status.needs_login) {
    color = '#ff4d4f';
    icon = <WarningOutlined />;
    text = status.needs_login ? 'Нужен вход в центральный' : `Отклонено: ${rejected}`;
  } else if (!status.reachable) {
    color = '#8c8c8c';
    icon = <DisconnectOutlined />;
    text = pending ? `Нет интернета · ждут: ${pending}` : 'Нет интернета';
  } else if (pending > 0) {
    color = '#faad14';
    icon = <CloudSyncOutlined />;
    text = `Ждут отправки: ${pending}`;
  }

  return (
    <Tooltip title="Сервер дилера: работает без интернета, данные уходят на центральный сервер автоматически">
      <Button type="text" onClick={() => navigate(syncPath)} style={{ color }}>
        <Badge color={color} />
        {icon} {text}
      </Button>
    </Tooltip>
  );
};

export default NodeStatusBadge;
