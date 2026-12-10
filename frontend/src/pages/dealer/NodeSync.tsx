import React, { useState } from 'react';
import {
  Alert, Button, Card, Col, Descriptions, Empty, Form, Input, Popconfirm, Row, Space, Statistic, Table, Tag,
  Typography, message,
} from 'antd';
import {
  CloudSyncOutlined, DisconnectOutlined, MobileOutlined, ReloadOutlined, CheckCircleOutlined,
} from '@ant-design/icons';
import dayjs from 'dayjs';
import api from '../../api/client';
import { JournalRow, useNodeStatus } from '../../api/nodeStatus';

const { Text, Paragraph } = Typography;

const fmt = (v?: string | null) => (v ? dayjs(v).format('DD.MM.YYYY HH:mm:ss') : '—');

const phaseText: Record<string, string> = {
  checking: 'Проверка связи…',
  sending: 'Отправка операций…',
  receiving: 'Получение данных…',
};

/** Страница «Синхронизация» панели дилера. */
const NodeSync: React.FC = () => {
  const { status, refresh, setStatus } = useNodeStatus(5000);
  const [busy, setBusy] = useState(false);
  const [loginBusy, setLoginBusy] = useState(false);

  const syncNow = async (full = false) => {
    setBusy(true);
    try {
      const { data } = await api.post('/node/sync-now/', { full });
      setStatus(data);
      if (data.last_error) message.warning(data.last_error);
      else message.success('Синхронизация выполнена');
    } catch (e: any) {
      message.error(e?.response?.data?.detail || 'Ошибка синхронизации');
    } finally {
      setBusy(false);
    }
  };

  const login = async (values: { password: string }) => {
    setLoginBusy(true);
    try {
      await api.post('/node/login/', values);
      message.success('Вход в центральный сервер выполнен');
      await syncNow();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || 'Не удалось войти');
    } finally {
      setLoginBusy(false);
    }
  };

  const journalAction = async (row: JournalRow, action: 'retry' | 'discard') => {
    try {
      await api.post(`/node/journal/${row.id}/${action}/`);
      message.success(action === 'retry' ? 'Операция снова в очереди' : 'Операция убрана');
      refresh();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || 'Ошибка');
    }
  };

  if (!status) return <Card loading />;

  if (status.role !== 'local') {
    return (
      <Card title="Синхронизация">
        <Alert
          type="info"
          showIcon
          message="Это центральный сервер"
          description={
            <>
              <Paragraph>
                Панель дилера может работать без интернета на компьютере дилера. Для этого там
                устанавливается «сервер дилера» — он хранит данные этого дилера, принимает телефоны
                торговых по Wi-Fi и сам отправляет всё сюда, когда появляется интернет.
              </Paragraph>
              <Paragraph style={{ marginBottom: 0 }}>
                Установка на компьютере дилера (один раз):{' '}
                <Text code>python manage.py node_setup --central {window.location.origin} --username ЛОГИН_ДИЛЕРА</Text>,
                затем запуск <Text code>run_dealer_node.bat</Text>.
              </Paragraph>
            </>
          }
        />
      </Card>
    );
  }

  const pending = status.pending_count || 0;
  const rejected = status.rejected || [];
  const busyPhase = status.phase && status.phase !== 'idle';

  const columns = [
    { title: 'Время', dataIndex: 'created_at', width: 170, render: (v: string) => fmt(v) },
    {
      title: 'Операция',
      dataIndex: 'title',
      render: (v: string, r: JournalRow) => (
        <Space>
          {r.kind === 'push' ? <MobileOutlined /> : null}
          {v}
        </Space>
      ),
    },
    { title: 'Кто', dataIndex: 'username', width: 130 },
  ];

  return (
    <Space direction="vertical" size={16} style={{ width: '100%' }}>
      <Row gutter={[16, 16]}>
        <Col xs={24} md={6}>
          <Card>
            <Statistic
              title="Центральный сервер"
              value={status.reachable ? 'На связи' : 'Нет связи'}
              valueStyle={{ color: status.reachable ? '#52c41a' : '#8c8c8c', fontSize: 22 }}
              prefix={status.reachable ? <CheckCircleOutlined /> : <DisconnectOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} md={6}>
          <Card>
            <Statistic
              title="Ждут отправки"
              value={pending}
              valueStyle={{ color: pending ? '#faad14' : '#52c41a', fontSize: 22 }}
            />
          </Card>
        </Col>
        <Col xs={24} md={6}>
          <Card>
            <Statistic title="Отклонено" value={rejected.length}
              valueStyle={{ color: rejected.length ? '#ff4d4f' : undefined, fontSize: 22 }} />
          </Card>
        </Col>
        <Col xs={24} md={6}>
          <Card>
            <Statistic title="Последняя синхронизация" value={fmt(status.last_success)} valueStyle={{ fontSize: 16 }} />
          </Card>
        </Col>
      </Row>

      {status.needs_login && (
        <Card title="Вход в центральный сервер">
          <Paragraph type="secondary">
            Сессия центрального сервера истекла. Введите пароль дилера{status.central_user ? ` (${status.central_user})` : ''},
            чтобы продолжить отправку данных. Данные на этом компьютере не потеряются.
          </Paragraph>
          <Form layout="inline" onFinish={login}>
            <Form.Item name="password" rules={[{ required: true, message: 'Введите пароль' }]}>
              <Input.Password placeholder="Пароль" style={{ width: 240 }} />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={loginBusy}>Войти</Button>
          </Form>
        </Card>
      )}

      {status.last_error && !busyPhase && (
        <Alert type={status.reachable ? 'warning' : 'info'} showIcon message={status.last_error} />
      )}

      <Card
        title="Синхронизация с центральным сервером"
        extra={
          <Space>
            <Popconfirm
              title="Загрузить все данные заново?"
              description="Сначала отправятся операции из очереди, затем данные обновятся с центрального сервера."
              onConfirm={() => syncNow(true)}
            >
              <Button icon={<ReloadOutlined />} disabled={busy}>Обновить всё</Button>
            </Popconfirm>
            <Button type="primary" icon={<CloudSyncOutlined spin={busy || !!busyPhase} />} loading={busy}
              onClick={() => syncNow(false)}>
              Синхронизировать сейчас
            </Button>
          </Space>
        }
      >
        <Descriptions column={{ xs: 1, md: 2 }} size="small">
          <Descriptions.Item label="Адрес центрального">{status.central_url || '—'}</Descriptions.Item>
          <Descriptions.Item label="Сейчас">{busyPhase ? phaseText[status.phase!] : 'Ожидание'}</Descriptions.Item>
          <Descriptions.Item label="Данные с центрального">{fmt(status.snapshot_time)}</Descriptions.Item>
          <Descriptions.Item label="Последняя попытка">{fmt(status.last_attempt)}</Descriptions.Item>
        </Descriptions>
        <Paragraph type="secondary" style={{ marginTop: 12, marginBottom: 0 }}>
          Все операции (панель и телефоны) сохраняются на этом компьютере и сразу меняют остатки, долги и деньги.
          Как только появляется интернет, они автоматически уходят на центральный сервер (без дублей),
          а отсюда подтягиваются изменения, сделанные на центральном.
        </Paragraph>
      </Card>

      <Card title={<Space><MobileOutlined />Подключение телефонов (Wi-Fi)</Space>}>
        <Paragraph>
          Телефоны торговых в этой же Wi-Fi сети отправляют данные сюда. В приложении: Настройки →
          «Компьютер дилера (Wi-Fi)» — укажите один из адресов:
        </Paragraph>
        <Space wrap>
          {(status.lan_addresses || []).length === 0 && <Text type="secondary">Компьютер не подключён к сети</Text>}
          {(status.lan_addresses || []).map((ip) => (
            <Tag key={ip} color="blue" style={{ fontSize: 16, padding: '4px 10px' }}>
              {ip}:{status.port || '8000'}
            </Tag>
          ))}
        </Space>
      </Card>

      {rejected.length > 0 && (
        <Card title={<Text type="danger">Отклонено центральным сервером</Text>}>
          <Paragraph type="secondary">
            Эти операции центральный сервер не принял. Остатки и суммы на этом компьютере уже обновлены по данным
            центрального. Создайте операцию заново с правильными данными и уберите её из списка.
          </Paragraph>
          <Table<JournalRow>
            rowKey="id"
            size="small"
            dataSource={rejected}
            pagination={false}
            columns={[
              ...columns,
              { title: 'Причина', dataIndex: 'error', render: (v: string) => <Text type="danger">{v}</Text> },
              {
                title: '',
                width: 200,
                render: (_: unknown, r: JournalRow) => (
                  <Space>
                    <Button size="small" onClick={() => journalAction(r, 'retry')}>Повторить</Button>
                    <Popconfirm title="Убрать операцию из списка?" onConfirm={() => journalAction(r, 'discard')}>
                      <Button size="small" danger>Убрать</Button>
                    </Popconfirm>
                  </Space>
                ),
              },
            ]}
          />
        </Card>
      )}

      <Card title="Очередь на отправку">
        {pending === 0 ? (
          <Empty description="Все операции отправлены" image={Empty.PRESENTED_IMAGE_SIMPLE} />
        ) : (
          <Table<JournalRow>
            rowKey="id"
            size="small"
            dataSource={status.pending || []}
            pagination={false}
            columns={[
              ...columns,
              {
                title: 'Статус',
                dataIndex: 'status',
                width: 160,
                render: (v: string, r: JournalRow) =>
                  v === 'error' ? <Tag color="orange" title={r.error}>Повтор отправки</Tag> : <Tag>Ожидает</Tag>,
              },
            ]}
          />
        )}
      </Card>
    </Space>
  );
};

export default NodeSync;
