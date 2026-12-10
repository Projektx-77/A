import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, DatePicker, Space, Button, Tag, Statistic, Row, Col, message } from 'antd';
import { ReloadOutlined, DollarOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import dayjs from 'dayjs';
import api from '../../api/client';

const { Title } = Typography;

interface ShopBalance {
  id: number;
  shop: number;
  shop_name: string;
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

const AdminShopBalances: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [balances, setBalances] = useState<ShopBalance[]>([]);
  const [selectedDate, setSelectedDate] = useState<dayjs.Dayjs | null>(dayjs());

  const fetchBalances = async () => {
    try {
      setLoading(true);
      const params: any = {};

      if (selectedDate) {
        params.date = selectedDate.format('YYYY-MM-DD');
      }

      console.log('Fetching shop balances with params:', params);
      const res = await api.get('/shop-balance-by-date/', { params });
      console.log('Shop balances response:', res.data);
      const list = res.data.results || [];
      console.log('Results list:', list);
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

  const handleViewHistory = (shopId: number) => {
    navigate(`/admin/shop-balance-history/${shopId}`);
  };

  const columns = [
    {
      title: 'Магазин',
      dataIndex: 'shop_name',
      key: 'shop_name',
      sorter: (a: ShopBalance, b: ShopBalance) => (a.shop_name || '').localeCompare(b.shop_name || ''),
      render: (text: string, record: ShopBalance) => (
        <Button type="link" onClick={() => handleViewHistory(record.shop)}>
          {text}
        </Button>
      ),
    },
    {
      title: 'Дилер',
      dataIndex: 'dealer_name',
      key: 'dealer_name',
      sorter: (a: ShopBalance, b: ShopBalance) => (a.dealer_name || '').localeCompare(b.dealer_name || ''),
    },
    {
      title: 'Торговый',
      dataIndex: 'salesperson_name',
      key: 'salesperson_name',
      sorter: (a: ShopBalance, b: ShopBalance) => (a.salesperson_name || '').localeCompare(b.salesperson_name || ''),
    },
    {
      title: 'Дата',
      dataIndex: 'balance_date',
      key: 'balance_date',
      sorter: (a: ShopBalance, b: ShopBalance) => a.balance_date.localeCompare(b.balance_date),
      render: (date: string) => dayjs(date).format('DD.MM.YYYY'),
    },
    {
      title: 'Долг',
      dataIndex: 'debt_amount',
      key: 'debt_amount',
      sorter: (a: ShopBalance, b: ShopBalance) => a.debt_amount - b.debt_amount,
      render: (amount: number) => (
        <Tag color={amount > 0 ? 'red' : 'green'}>
          {(Number(amount) || 0).toFixed(2)} TMT
        </Tag>
      ),
    },
    {
      title: 'Переплата',
      dataIndex: 'credit_amount',
      key: 'credit_amount',
      sorter: (a: ShopBalance, b: ShopBalance) => a.credit_amount - b.credit_amount,
      render: (amount: number) => (
        <Tag color={amount > 0 ? 'green' : 'default'}>
          {(Number(amount) || 0).toFixed(2)} TMT
        </Tag>
      ),
    },
    {
      title: 'Текущий остаток',
      dataIndex: 'current_balance',
      key: 'current_balance',
      sorter: (a: ShopBalance, b: ShopBalance) => a.current_balance - b.current_balance,
      render: (amount: number) => (
        <Tag color={amount > 0 ? 'red' : amount < 0 ? 'green' : 'default'}>
          {(Number(amount) || 0).toFixed(2)} TMT
        </Tag>
      ),
    },
    {
      title: 'Доставки за день',
      dataIndex: 'deliveries_total',
      key: 'deliveries_total',
      sorter: (a: ShopBalance, b: ShopBalance) => a.deliveries_total - b.deliveries_total,
      render: (amount: number) => `${(Number(amount) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Возвраты за день',
      dataIndex: 'returns_total',
      key: 'returns_total',
      sorter: (a: ShopBalance, b: ShopBalance) => a.returns_total - b.returns_total,
      render: (amount: number) => `${(Number(amount) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Платежи за день',
      dataIndex: 'payments_total',
      key: 'payments_total',
      sorter: (a: ShopBalance, b: ShopBalance) => a.payments_total - b.payments_total,
      render: (amount: number) => `${(Number(amount) || 0).toFixed(2)} TMT`,
    },
  ];

  const totalDebt = balances.reduce((sum, b) => sum + (Number(b.debt_amount) || 0), 0);
  const totalCredit = balances.reduce((sum, b) => sum + (Number(b.credit_amount) || 0), 0);
  const totalBalance = balances.reduce((sum, b) => sum + (Number(b.current_balance) || 0), 0);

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
          <Button icon={<ReloadOutlined />} onClick={fetchBalances}>
            Обновить
          </Button>
        </Space>
      </Card>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Общий долг"
              value={totalDebt}
              precision={2}
              suffix="TMT"
              prefix={<DollarOutlined style={{ color: '#ff4d4f' }} />}
              valueStyle={{ color: totalDebt > 0 ? '#ff4d4f' : '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Общая переплата"
              value={totalCredit}
              precision={2}
              suffix="TMT"
              prefix={<DollarOutlined style={{ color: '#52c41a' }} />}
              valueStyle={{ color: totalCredit > 0 ? '#52c41a' : '#8c8c8c' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Текущий баланс"
              value={totalBalance}
              precision={2}
              suffix="TMT"
              prefix={<DollarOutlined />}
              valueStyle={{ color: totalBalance > 0 ? '#ff4d4f' : totalBalance < 0 ? '#52c41a' : '#8c8c8c' }}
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

export default AdminShopBalances;