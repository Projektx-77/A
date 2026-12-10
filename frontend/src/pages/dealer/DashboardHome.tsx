import React, { useEffect, useState } from 'react';
import { Card, Col, Row, Statistic, Table, Typography, Spin, DatePicker, Tag, Space } from 'antd';
import { ShopOutlined, HomeOutlined, CarOutlined, DollarOutlined, CalendarOutlined, ShoppingCartOutlined, UndoOutlined, SwapOutlined, WalletOutlined, BankOutlined, BankFilled } from '@ant-design/icons';
import dayjs from 'dayjs';
import { useNavigate } from 'react-router-dom';
import api, { unwrapList } from '../../api/client';
import { formatNumber } from '../../utils/format';

const { Title, Text } = Typography;

const DealerDashboardHome: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState<dayjs.Dayjs>(dayjs());
  const [dealerStats, setDealerStats] = useState<any>(null);
  const [salespeople, setSalespeople] = useState<any[]>([]);
  const [factoryDebt, setFactoryDebt] = useState<any>(null);

  const fetchStatsForDate = async (dateObj: dayjs.Dayjs) => {
    try {
      setLoading(true);
      const dateStr = dateObj.format('YYYY-MM-DD');
      const [dealerRes, spRes, debtRes, moneyRes] = await Promise.all([
        api.get(`/dealer/stats/?date=${dateStr}`),
        api.get(`/salesperson/stats/?date=${dateStr}`),
        api.get('/factory-debt/'),
        api.get('/dealer-money/'),
      ]);
      const list = unwrapList(dealerRes.data);
      setDealerStats(list[0] || null);
      setSalespeople(unwrapList(spRes.data));

      // Get dealer money from dealer-money endpoint
      const moneyList = unwrapList(moneyRes.data);
      if (moneyList.length > 0) {
        const dealerMoney = moneyList[0];
        setDealerStats((prev: any) => ({
          ...prev,
          cash_amount: dealerMoney.cash_amount || 0,
          bank_amount: dealerMoney.bank_amount || 0,
          total_money: dealerMoney.total_amount || 0,
        }));
      }

      // Get total factory debt for the dealer.
      // dealer_total_debt уже учитывает обработанные платежи (они уменьшают amount_due на бэкенде),
      // поэтому дополнительно вычитать payments не нужно.
      const debtList = unwrapList(debtRes.data);
      let totalDebt = 0;
      if (debtList.length > 0) {
        totalDebt = Number(debtList[0].dealer_total_debt) || 0;
      }

      setFactoryDebt({ total_amount: totalDebt >= 0 ? totalDebt : 0 });
    } catch (e) {
      console.error('Error fetching dealer stats:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatsForDate(selectedDate);
  }, []);

  const handleDateChange = (date: dayjs.Dayjs | null) => {
    const newDate = date || dayjs();
    setSelectedDate(newDate);
    fetchStatsForDate(newDate);
  };

  if (loading && !dealerStats) return <Spin size="large" />;

  const activities = dealerStats?.activities || [];

  return (
    <div>
      <Row justify="space-between" align="middle" style={{ marginBottom: 24 }}>
        <Col>
          <Title level={2} style={{ margin: 0 }}>
            Панель дилера{dealerStats?.name ? `: ${dealerStats.name}` : ''}
          </Title>
        </Col>
        <Col>
          <Space>
            <CalendarOutlined style={{ fontSize: 18, color: '#1890ff' }} />
            <Text strong>Выберите дату:</Text>
            <DatePicker
              value={selectedDate}
              onChange={handleDateChange}
              format="YYYY-MM-DD"
              allowClear={false}
            />
          </Space>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/dealer-money')}
          >
            <Statistic 
              title="Наличные" 
              value={Number(dealerStats?.cash_amount) || 0} 
              prefix={<DollarOutlined />} 
              formatter={(value) => formatNumber(value, 3)}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/dealer-money')}
          >
            <Statistic 
              title="Счета" 
              value={Number(dealerStats?.bank_amount) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<BankFilled style={{ color: '#52cd' }} />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/shop-balances')}
          >
            <Statistic
              title="Остатки магазинов"
              value={Number(dealerStats?.shop_stock_total) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<ShopOutlined style={{ color: '#1892ff' }} />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/vehicle-products')}
          >
            <Statistic
              title="Остатки в машине"
              value={Number(dealerStats?.vehicle_stock_total) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<CarOutlined style={{ color: '#52c41a' }} />}
            />
          </Card>
        </Col>
      </Row>
      
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/warehouse-products')}
          >
            <Statistic
              title="Остатки на складе"
              value={Number(dealerStats?.warehouse_stock_total) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<HomeOutlined style={{ color: '#fa8c16' }} />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/factory-delivery')}
          >
            <Statistic
              title="Долг заводу"
              value={Number(factoryDebt?.total_amount) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<BankOutlined style={{ color: '#ff4d4f' }} />}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
      </Row>

      <Title level={4} style={{ marginBottom: 16 }}>
        Показатели за выбранную дату ({selectedDate.format('DD.MM.YYYY')})
      </Title>
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/deliveries')}
          >
            <Statistic
              title="Доставки за день"
              value={Number(dealerStats?.today_deliveries_sum) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<ShoppingCartOutlined style={{ color: '#1890ff' }} />}
            />
            <Text type="secondary">Количество: {dealerStats?.today_deliveries_count || 0}</Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/returns')}
          >
            <Statistic
              title="Возвраты за день"
              value={Number(dealerStats?.today_returns_sum) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<UndoOutlined style={{ color: '#ff4d4f' }} />}
            />
            <Text type="secondary">Количество: {dealerStats?.today_returns_count || 0}</Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/payments')}
          >
            <Statistic
              title="Оплаты за день"
              value={Number(dealerStats?.today_payments_sum) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<WalletOutlined style={{ color: '#52c41a' }} />}
            />
            <Text type="secondary">Количество: {dealerStats?.today_payments_count || 0}</Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/dealer/vehicle-returns')}
          >
            <Statistic
              title="Возвраты на склад"
              value={Number(dealerStats?.today_vehicle_returns_sum) || 0}
              formatter={(value) => formatNumber(value, 3)}
              prefix={<SwapOutlined style={{ color: '#fa8c16' }} />}
            />
            <Text type="secondary">Количество: {dealerStats?.today_vehicle_returns_count || 0}</Text>
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="Мои торговые">
            <Table
              rowKey="id"
              dataSource={salespeople}
              pagination={{ pageSize: 5 }}
              columns={[
                { title: 'Имя', dataIndex: 'name' },
                { title: 'Магазины', dataIndex: 'shops_count' },
                { title: 'Доставки', dataIndex: 'today_deliveries_count' },
                { title: 'Оплаты', dataIndex: 'today_payments_count' },
              ]}
            />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title={`Действия за ${selectedDate.format('DD.MM.YYYY')}`}>
            <Table
              rowKey="id"
              dataSource={activities}
              pagination={{ pageSize: 5 }}
              columns={[
                { title: 'Время', dataIndex: 'time', width: 80 },
                {
                  title: 'Тип',
                  dataIndex: 'type_display',
                  render: (val: string, record: any) => {
                    let color = 'blue';
                    if (record.type === 'return') color = 'volcano';
                    if (record.type === 'payment') color = 'green';
                    if (record.type === 'dealer_payment') color = 'purple';
                    return <Tag color={color}>{val}</Tag>;
                  },
                },
                { title: 'Детали', dataIndex: 'title' },
                {
                  title: 'Сумма',
                  dataIndex: 'amount',
                  render: (val: number) => <Text strong>{val ? formatNumber(val, 3) : '—'}</Text>,
                },
              ]}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default DealerDashboardHome;

