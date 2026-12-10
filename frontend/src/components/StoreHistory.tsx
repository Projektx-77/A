import React, { useEffect, useState } from 'react';
import { Modal, Table, Tabs, Spin, Card, Statistic, Row, Col } from 'antd';
import { DollarOutlined, ShoppingCartOutlined, UndoOutlined } from '@ant-design/icons';
import api from '../api/client';
import { formatMoney, formatNumber } from '../utils/format';

interface StoreHistoryProps {
  visible: boolean;
  onClose: () => void;
  shop: any;
}

const StoreHistory: React.FC<StoreHistoryProps> = ({ visible, onClose, shop }) => {
  const [loading, setLoading] = useState(false);
  const [deliveries, setDeliveries] = useState<any[]>([]);
  const [payments, setPayments] = useState<any[]>([]);
  const [returns, setReturns] = useState<any[]>([]);
  const [stats, setStats] = useState({
    totalDeliveries: 0,
    totalPayments: 0,
    totalReturns: 0,
  });

  const fetchHistory = async () => {
    try {
      setLoading(true);
      const [delRes, payRes, retRes] = await Promise.all([
        api.get('/shop-deliveries/', { params: { shop: shop.id } }),
        api.get('/shop-payments/', { params: { shop: shop.id } }),
        api.get('/shop-returns/', { params: { shop: shop.id } }),
      ]);

      const deliveriesList = delRes.data.results || delRes.data || [];
      const paymentsList = payRes.data.results || payRes.data || [];
      const returnsList = retRes.data.results || retRes.data || [];

      setDeliveries(deliveriesList);
      setPayments(paymentsList);
      setReturns(returnsList);

      setStats({
        totalDeliveries: deliveriesList.reduce((sum: number, item: any) => sum + (Number(item.total_price) || 0), 0),
        totalPayments: paymentsList.reduce((sum: number, item: any) => sum + (Number(item.amount) || 0), 0),
        totalReturns: returnsList.reduce((sum: number, item: any) => sum + (Number(item.total_price) || 0), 0),
      });
    } catch (error) {
      console.error('Error fetching store history:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (visible && shop) {
      fetchHistory();
    }
  }, [visible, shop]);

  const money = (v: any) => formatMoney(v, 3);

  const dateFmt = (v: any) => (v ? String(v).replace('T', ' ').slice(0, 16) : '—');

  const deliveryColumns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Торговый', dataIndex: 'salesperson_name' },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
    { title: 'Дата', dataIndex: 'sent_at', render: dateFmt },
  ];

  const paymentColumns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Сумма', dataIndex: 'amount', render: money },
    { title: 'Способ', dataIndex: 'payment_method' },
    { title: 'Описание', dataIndex: 'description' },
    { title: 'Дата', dataIndex: 'payment_date', render: dateFmt },
  ];

  const returnColumns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Торговый', dataIndex: 'salesperson_name' },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
    { title: 'Дата', dataIndex: 'sent_at', render: dateFmt },
  ];

  const tabItems = [
    {
      key: 'deliveries',
      label: (
        <span>
          <ShoppingCartOutlined /> Доставки
        </span>
      ),
      children: (
        <Table
          rowKey="id"
          loading={loading}
          dataSource={deliveries}
          columns={deliveryColumns}
          pagination={{ pageSize: 10 }}
          scroll={{ x: true }}
        />
      ),
    },
    {
      key: 'payments',
      label: (
        <span>
          <DollarOutlined /> Оплаты
        </span>
      ),
      children: (
        <Table
          rowKey="id"
          loading={loading}
          dataSource={payments}
          columns={paymentColumns}
          pagination={{ pageSize: 10 }}
          scroll={{ x: true }}
        />
      ),
    },
    {
      key: 'returns',
      label: (
        <span>
          <UndoOutlined /> Возвраты
        </span>
      ),
      children: (
        <Table
          rowKey="id"
          loading={loading}
          dataSource={returns}
          columns={returnColumns}
          pagination={{ pageSize: 10 }}
          scroll={{ x: true }}
        />
      ),
    },
  ];

  return (
    <Modal
      title={`История магазина: ${shop?.name || ''}`}
      open={visible}
      onCancel={onClose}
      footer={null}
      width={1000}
      destroyOnHidden
    >
      <Spin spinning={loading}>
        <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
          <Col xs={24} sm={8}>
            <Card>
              <Statistic
                title="Всего доставок"
                value={stats.totalDeliveries}
                formatter={(value) => formatNumber(value, 3)}
                suffix="TMT"
                prefix={<ShoppingCartOutlined style={{ color: '#1890ff' }} />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={8}>
            <Card>
              <Statistic
                title="Всего оплат"
                value={stats.totalPayments}
                formatter={(value) => formatNumber(value, 3)}
                suffix="TMT"
                prefix={<DollarOutlined style={{ color: '#52c41a' }} />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={8}>
            <Card>
              <Statistic
                title="Всего возвратов"
                value={stats.totalReturns}
                formatter={(value) => formatNumber(value, 3)}
                suffix="TMT"
                prefix={<UndoOutlined style={{ color: '#ff4d4f' }} />}
                valueStyle={{ color: '#ff4d4f' }}
              />
            </Card>
          </Col>
        </Row>
        <Tabs items={tabItems} />
      </Spin>
    </Modal>
  );
};

export default StoreHistory;