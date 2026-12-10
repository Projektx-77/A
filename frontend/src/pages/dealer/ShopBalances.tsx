import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, DatePicker, Space, Button, Tag, Statistic, Row, Col, message, Input } from 'antd';
import { ReloadOutlined, DollarOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import dayjs from 'dayjs';
import api from '../../api/client';

const { Title } = Typography;

interface ShopBalance {
  id: number;
  shop: number;
  shop_name: string;
  shop_code: string;
  dealer: number;
  dealer_name: string;
  salesperson: number;
  salesperson_name: string;
  balance_date: string;
  debt_amount: number;
  credit_amount: number;
  current_balance: number;
  deliveries_total: number;
  returns_total: number;
  payments_total: number;
}

const DealerShopBalances: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [balances, setBalances] = useState<ShopBalance[]>([]);
  const [selectedDate, setSelectedDate] = useState<dayjs.Dayjs | null>(dayjs());
  const [search, setSearch] = useState('');

  const fetchBalances = async () => {
    try {
      setLoading(true);
      const params: any = {};

      if (selectedDate) {
        params.date = selectedDate.format('YYYY-MM-DD');
      }

      if (search.trim()) {
        params.search = search.trim();
      }

      const res = await api.get('/shop-balance-by-date/', { params });
      const list = res.data.results || [];
      setBalances(list);

      if (list.length === 0) {
        message.info('Нет данных об остатках магазинов на выбранную дату');
      }
    } catch (error: any) {
      console.error('Error fetching shop balances:', error);
      message.error('Ошибка при загрузке остатков магазинов: ' + (error?.response?.data?.detail || error?.message || 'Неизвестная ошибка'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBalances();
  }, [selectedDate]);

  if (loading && balances.length === 0) {
    return (
      <div style={{ padding: '50px', textAlign: 'center' }}>
        <Spin size="large" />
        <p style={{ marginTop: '20px' }}>Загрузка данных...</p>
      </div>
    );
  }

  const handleViewHistory = (shopId: number) => {
    navigate(`/dealer/shop-balance-history/${shopId}`);
  };

  const totalDebt = balances.reduce((sum, b) => sum + (Number(b.debt_amount) || 0), 0);
  const totalCredit = balances.reduce((sum, b) => sum + (Number(b.credit_amount) || 0), 0);

  const columns = [
    {
      title: 'Магазин',
      dataIndex: 'shop_name',
      key: 'shop_name',
      render: (text: string, record: ShopBalance) => (
        <Button type="link" onClick={() => handleViewHistory(record.shop)}>
          {record.shop_code ? `${record.shop_code} - ${text}` : text}
        </Button>
      ),
    },
    {
      title: 'Торговый',
      dataIndex: 'salesperson_name',
      key: 'salesperson_name',
    },
    {
      title: 'Доставка',
      dataIndex: 'deliveries_total',
      key: 'deliveries_total',
      sorter: (a: ShopBalance, b: ShopBalance) => (Number(a.deliveries_total) || 0) - (Number(b.deliveries_total) || 0),
      render: (amount: number) => `${(Number(amount) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Возврат',
      dataIndex: 'returns_total',
      key: 'returns_total',
      sorter: (a: ShopBalance, b: ShopBalance) => (Number(a.returns_total) || 0) - (Number(b.returns_total) || 0),
      render: (amount: number) => `${(Number(amount) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Платеж',
      dataIndex: 'payments_total',
      key: 'payments_total',
      sorter: (a: ShopBalance, b: ShopBalance) => (Number(a.payments_total) || 0) - (Number(b.payments_total) || 0),
      render: (amount: number) => `${(Number(amount) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Остаток после действий',
      dataIndex: 'current_balance',
      key: 'current_balance',
      sorter: (a: ShopBalance, b: ShopBalance) => (Number(a.current_balance) || 0) - (Number(b.current_balance) || 0),
      render: (amount: number) => {
        const val = Number(amount) || 0;
        const color = val > 0 ? 'red' : val < 0 ? 'green' : 'default';
        return <Tag color={color}>{val.toFixed(2)} TMT</Tag>;
      },
    },
  ];

  return (
    <div>
      <Title level={2}>Остатки магазинов</Title>

      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <DatePicker
            value={selectedDate}
            onChange={(date) => setSelectedDate(date)}
            format="DD.MM.YYYY"
            placeholder="Выберите дату"
          />
          <Input
            placeholder="Поиск: код, название, телефон"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onPressEnter={fetchBalances}
            style={{ width: 250 }}
            allowClear
          />
          <Button icon={<ReloadOutlined />} onClick={fetchBalances}>
            Обновить
          </Button>
        </Space>
      </Card>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={24} sm={12}>
          <Card>
            <Statistic
              title="Сумма всех долгов магазинов к диллеру"
              value={totalDebt}
              precision={2}
              suffix="TMT"
              prefix={<DollarOutlined style={{ color: '#ff4d4f' }} />}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12}>
          <Card>
            <Statistic
              title="Сумма всех переплат (долг дилера магазинам)"
              value={totalCredit}
              precision={2}
              suffix="TMT"
              prefix={<DollarOutlined style={{ color: '#52c41a' }} />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
      </Row>

      <Card>
        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={balances}
            rowKey="id"
            pagination={{
              pageSize: 20,
              showSizeChanger: true,
              showTotal: (total) => `Всего: ${total}`,
            }}
            scroll={{ x: 1200 }}
          />
        </Spin>
      </Card>
    </div>
  );
};

export default DealerShopBalances;
