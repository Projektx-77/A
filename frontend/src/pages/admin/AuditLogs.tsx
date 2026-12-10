import React, { useEffect, useState } from 'react';
import {
  Table, Tag, Button, Space, Card, Typography,
  Modal, Form, Input, Select, message, Spin,
  Row, Col,
} from 'antd';
import { ReloadOutlined, CheckOutlined, UserOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import api, { unwrapList } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';

const { Title, Text } = Typography;
const { Option } = Select;

const ACTION_COLORS: Record<string, string> = {
  create: 'green',
  update: 'blue',
  delete: 'volcano',
};

const AuditLogs: React.FC = () => {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [filters, setFilters] = useState<Record<string, any>>({});
  const [detailVisible, setDetailVisible] = useState(false);
  const [detailRecord, setDetailRecord] = useState<any>(null);
  const [correctModalVisible, setCorrectModalVisible] = useState(false);
  const [currentLog, setCurrentLog] = useState<any>(null);
  const [correctForm] = Form.useForm();

  const isAdmin = user?.role === 'admin';
  const [objectData, setObjectData] = useState<any>(null);
  const [objectLoading, setObjectLoading] = useState(false);

  const fetchLogs = async () => {
    try {
      setLoading(true);
      const params: Record<string, any> = { page, page_size: pageSize, ...filters };
      const cleanParams = Object.fromEntries(
        Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined)
      );
      const query = new URLSearchParams(cleanParams as any).toString();
      const res = await api.get(`/audit-logs/?${query}`);
      const list = unwrapList(res.data);
      setData(list);
      const count = Array.isArray(res.data) ? res.data.length : res.data?.count ?? list.length;
      setTotal(count);
    } catch (e) {
      message.error('Ошибка загрузки логов');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchLogs(); }, [page, pageSize]);

  const handleFilter = (key: string, value: any) => {
    setFilters(prev => ({ ...prev, [key]: value }));
    setPage(1);
  };

  const handleCorrectClick = (record: any) => {
    setCurrentLog(record);
    correctForm.resetFields();
    setCorrectModalVisible(true);
    // Fetch current object data for reference
    if (record.object_id) {
      setObjectLoading(true);
      const modelName = record.model_name;
      const endpointMap: Record<string, string> = {
        ShopDelivery: '/shop-deliveries/',
        ShopReturn: '/shop-returns/',
        ShopPayment: '/shop-payments/',
        VehicleReturn: '/vehicle-returns/',
        SalespersonDealerPayment: '/salesperson-dealer-payments/',
        Delivery: '/deliveries/',
        FactoryPayment: '/factory-payments/',
        FactoryDebt: '/factory-debt/',
        Shop: '/shops/',
        WarehouseProduct: '/warehouse-products/',
        VehicleProduct: '/vehicle-products/',
        DealerMoney: '/dealer-money/',
        ShopBalance: '/shop-balances/',
        Dealer: '/dealers/',
        Salesperson: '/salespeople/',
        Driver: '/drivers/',
        Warehouse: '/warehouses/',
        Vehicle: '/vehicles/',
        Product: '/products/',
        Category: '/categories/',
        ShopShelf: '/shop-shelves/',
        ShopFridge: '/shop-fridges/',
      };
      const ep = endpointMap[modelName];
      if (ep) {
        api.get(`${ep}${record.object_id}/`)
          .then(res => setObjectData(res.data))
          .catch(() => setObjectData(null))
          .finally(() => setObjectLoading(false));
      } else {
        setObjectLoading(false);
      }
    } else {
      setObjectData(null);
      setObjectLoading(false);
    }
  };

  const handleCorrectSubmit = async (values: any) => {
    if (!currentLog) return;
    try {
      await api.patch(`/audit-logs/${currentLog.id}/`, {
        is_corrected: true,
        correction_note: values.correction_note || '',
        fields: values.fields || {},
      });
      message.success('Изменение исправлено');
      setCorrectModalVisible(false);
      fetchLogs();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || 'Ошибка исправления');
    }
  };

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    {
      title: 'Время',
      dataIndex: 'timestamp',
      width: 150,
      render: (v: string) => dayjs(v).format('DD.MM.YYYY HH:mm'),
    },
    {
      title: 'Пользователь',
      dataIndex: 'user_username',
      width: 120,
      render: (v: string, r: any) => (
        <Space>
          <UserOutlined />
          <span>{v || '—'}</span>
          {r.user_role && <Tag>{r.user_role}</Tag>}
        </Space>
      ),
    },
    {
      title: 'Действие',
      dataIndex: 'action',
      width: 90,
      render: (v: string) => <Tag color={ACTION_COLORS[v] || 'default'}>{v}</Tag>,
    },
    { title: 'Модель', dataIndex: 'model_name', width: 150 },
    { title: 'Объект', dataIndex: 'object_repr', ellipsis: true },
    {
      title: 'Статус',
      dataIndex: 'is_corrected',
      width: 100,
      render: (v: boolean) => v ? <Tag color="success">Исправлено</Tag> : <Tag color="processing">Активно</Tag>,
    },
    {
      title: 'Действия',
      width: 120,
      render: (_: any, record: any) => (
        <Space size={4}>
          <Button size="small" type="link" onClick={() => { setDetailRecord(record); setDetailVisible(true); }}>
            Детали
          </Button>
          {isAdmin && !record.is_corrected && (
            <Button size="small" type="primary" ghost onClick={() => handleCorrectClick(record)}>
              Исправить
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={4} style={{ marginBottom: 16 }}>Журнал изменений (Аудит)</Title>

      <Card size="small" style={{ marginBottom: 16 }}>
        <Row gutter={[12, 8]} align="middle">
          <Col span={6}>
            <Text strong>Фильтр по модели:</Text>
            <Select
              style={{ width: '100%' }} placeholder="Все модели"
              allowClear onChange={v => handleFilter('model_name', v)}
            >
              <Option value="ShopDelivery">Доставки</Option>
              <Option value="ShopReturn">Возвраты магазинов</Option>
              <Option value="ShopPayment">Оплаты магазинов</Option>
              <Option value="VehicleReturn">Возвраты на склад</Option>
              <Option value="SalespersonDealerPayment">Передачи от торговых</Option>
              <Option value="DealerMoney">Деньги дилеров</Option>
              <Option value="ShopBalance">Остатки магазинов</Option>
              <Option value="ShopShelf">Полки магазинов</Option>
              <Option value="ShopFridge">Холодильники</Option>
              <Option value="Dealer">Дилеры</Option>
              <Option value="Shop">Магазины</Option>
              <Option value="Warehouse">Склады</Option>
              <Option value="WarehouseProduct">Остатки склада</Option>
              <Option value="VehicleProduct">Остатки машин</Option>
            </Select>
          </Col>
          <Col span={6}>
            <Text strong>Тип действия:</Text>
            <Select
              style={{ width: '100%' }} placeholder="Все" allowClear
              onChange={v => handleFilter('action', v)}
            >
              <Option value="create">Создание</Option>
              <Option value="update">Изменение</Option>
              <Option value="delete">Удаление</Option>
            </Select>
          </Col>
          <Col span={6}>
            <Text strong>Пользователь:</Text>
            <Input placeholder="Имя пользователя" onChange={e => handleFilter('user', e.target.value)} />
          </Col>
          <Col span={6}>
            <Space>
              <Button type="primary" icon={<ReloadOutlined />} onClick={fetchLogs}>Обновить</Button>
            </Space>
          </Col>
        </Row>
      </Card>

      <Table
        rowKey="id"
        dataSource={data}
        columns={columns}
        loading={loading}
        pagination={{
          current: page,
          pageSize,
          total,
          showSizeChanger: true,
          pageSizeOptions: ['20', '50', '100'],
          onChange: (p, ps) => { setPage(p); setPageSize(ps); },
        }}
        scroll={{ x: 1100 }}
        size="small"
      />

      {/* Detail Modal */}
      <Modal
        title="Детали изменения"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={<Button onClick={() => setDetailVisible(false)}>Закрыть</Button>}
        width={700}
      >
        {detailRecord && (
          <div>
            <p><strong>Пользователь:</strong> {detailRecord.user_username}</p>
            <p><strong>Роль:</strong> {detailRecord.user_role}</p>
            <p><strong>Действие:</strong> <Tag color={ACTION_COLORS[detailRecord.action]}>{detailRecord.action}</Tag></p>
            <p><strong>Модель:</strong> {detailRecord.model_name}</p>
            <p><strong>Объект:</strong> {detailRecord.object_repr}</p>
            <p><strong>Описание:</strong> {detailRecord.description}</p>
            <p><strong>Поле изменений:</strong></p>
            <pre style={{ background: '#f5f5f5', padding: 12, borderRadius: 4, overflow: 'auto', maxHeight: 300 }}>
              {JSON.stringify(detailRecord.changed_fields, null, 2)}
            </pre>
            <p><strong>IP:</strong> {detailRecord.ip_address || '—'}</p>
            <p><strong>Время:</strong> {dayjs(detailRecord.timestamp).format('DD.MM.YYYY HH:mm:ss')}</p>
            {detailRecord.is_corrected && (
              <p><strong>Исправлено:</strong> {detailRecord.corrected_by_username} — {detailRecord.correction_note}</p>
            )}
          </div>
        )}
      </Modal>

      {/* Correct Modal */}
      <Modal
        title={`Исправление: ${currentLog?.model_name} — ${currentLog?.object_repr}`}
        open={correctModalVisible}
        onCancel={() => setCorrectModalVisible(false)}
        footer={null}
        width={750}
      >
        {objectLoading ? (
          <Spin />
        ) : (
          <>
            {objectData && (
              <Card size="small" title="Текущие данные объекта" style={{ marginBottom: 16, background: '#fafafa' }}>
                <pre style={{ fontSize: 12, margin: 0 }}>{JSON.stringify(objectData, null, 2)}</pre>
              </Card>
            )}
            <Form form={correctForm} layout="vertical" onFinish={handleCorrectSubmit}>
              <Form.Item name="fields" label="Поля для исправления (JSON)">
                <Input.TextArea rows={4} placeholder='Пример: {"price_per_unit": 1500, "kg_count": 50}' />
              </Form.Item>
              <Form.Item name="correction_note" label="Причина исправления" rules={[{ required: true }]}>
                <Input.TextArea rows={2} placeholder="Опишите причину исправления" />
              </Form.Item>
              <Form.Item>
                <Space>
                  <Button type="primary" htmlType="submit" icon={<CheckOutlined />}>Применить исправление</Button>
                  <Button onClick={() => setCorrectModalVisible(false)}>Отмена</Button>
                </Space>
              </Form.Item>
            </Form>
          </>
        )}
      </Modal>
    </div>
  );
};

export default AuditLogs;