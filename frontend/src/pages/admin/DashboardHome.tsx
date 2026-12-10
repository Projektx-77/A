import React, { useEffect, useState } from 'react';
import { Card, Col, Row, Statistic, Table, Typography, Spin, DatePicker, Space, Tag, Button } from 'antd';
import {
  ShopOutlined,
  ShoppingOutlined,
  HomeOutlined,
  CarOutlined,
  CalendarOutlined,
  ShoppingCartOutlined,
  UndoOutlined,
  WalletOutlined,
  SwapOutlined,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import dayjs from 'dayjs';
import api, { unwrapList } from '../../api/client';
import { formatNumber } from '../../utils/format';

const { Title, Text } = Typography;

const AdminDashboardHome: React.FC = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState<dayjs.Dayjs>(dayjs());
  const [stats, setStats] = useState<any>(null);
  const [dealers, setDealers] = useState<any[]>([]);

  const fetchStatsForDate = async (dateObj: dayjs.Dayjs) => {
    try {
      setLoading(true);
      const dateStr = dateObj.format('YYYY-MM-DD');
      const [statsRes, dealersRes] = await Promise.all([
        api.get(`/admin/stats/?date=${dateStr}`),
        api.get(`/dealer/stats/?date=${dateStr}`),
      ]);
      setStats(statsRes.data);
      setDealers(unwrapList(dealersRes.data));
    } catch (e) {
      console.error(e);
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

  if (loading && !stats) return <Spin size="large" />;

  const activities = stats?.activities || [];

  return (
    <div>
      <Row justify="space-between" align="middle" style={{ marginBottom: 24 }}>
        <Col>
          <Title level={2} style={{ margin: 0 }}>
            Панель администратора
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
        <Col xs={24} sm={12} md={8} lg={6}>
          <Card
            hoverable
            onClick={() => navigate('/admin/dealers')}
            style={{ cursor: 'pointer' }}
          >
            <Statistic title="Дилеры" value={Number(stats?.total_dealers) || 0} prefix={<ShopOutlined style={{ color: '#1890ff' }} />} />
          </Card>
        </Col>
      </Row>

      <Title level={4} style={{ marginBottom: 16 }}>
        Общие остатки по системе
      </Title>
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/admin/shop-balances')}
          >
            <Statistic
              title="Остаток магазинов"
              value={Number(stats?.total_shop_stock) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<ShoppingOutlined style={{ color: '#1890ff' }} />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/admin/warehouse-products')}
          >
            <Statistic
              title="Остаток складов"
              value={Number(stats?.total_warehouse_stock) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<HomeOutlined style={{ color: '#52c41a' }} />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/admin/vehicle-products')}
          >
            <Statistic
              title="Остаток машин"
              value={Number(stats?.total_vehicle_stock) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<CarOutlined style={{ color: '#fa8c16' }} />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/admin/dealer-money')}
          >
            <Statistic
              title="Наличные деньги"
              value={Number(stats?.total_cash) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<WalletOutlined style={{ color: '#722ed1' }} />}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card 
            hoverable
            onClick={() => navigate('/admin/dealer-money')}
          >
            <Statistic
              title="Счета"
              value={Number(stats?.total_bank) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<SwapOutlined style={{ color: '#13c2c2' }} />}
            />
          </Card>
        </Col>
      </Row>

      <Title level={4} style={{ marginBottom: 16 }}>
        Показатели по всей системе за выбранную дату ({selectedDate.format('DD.MM.YYYY')})
      </Title>
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={12} md={6}>
          <Card>
            <Statistic
              title="Доставки за день"
              value={Number(stats?.today_deliveries_sum) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<ShoppingCartOutlined style={{ color: '#1890ff' }} />}
            />
            <Text type="secondary">Количество: {stats?.today_deliveries_count || 0}</Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic
              title="Возвраты за день"
              value={Number(stats?.today_returns_sum) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<UndoOutlined style={{ color: '#ff4d4f' }} />}
            />
            <Text type="secondary">Количество: {stats?.today_returns_count || 0}</Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic
              title="Оплаты за день"
              value={Number(stats?.today_payments_sum) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<WalletOutlined style={{ color: '#52c41a' }} />}
            />
            <Text type="secondary">Количество: {stats?.today_payments_count || 0}</Text>
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic
              title="Возвраты на склад"
              value={Number(stats?.today_vehicle_returns_sum) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<SwapOutlined style={{ color: '#fa8c16' }} />}
            />
            <Text type="secondary">Количество: {stats?.today_vehicle_returns_count || 0}</Text>
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card
            title="Дилеры (сводка)"
            extra={
              <Button type="link" onClick={() => navigate('/admin/dealers')}>
                Все дилеры →
              </Button>
            }
          >
            <Table
              rowKey={(record: any) => record.dealer_id || record.id}
              dataSource={dealers}
              pagination={false}
              onRow={(record: any) => ({
                onClick: () => {
                  const targetId = record.dealer_id || record.id;
                  if (targetId) navigate(`/admin/dealer/${targetId}`);
                },
                style: { cursor: 'pointer' },
              })}
              columns={[
                {
                  title: 'Дилер',
                  dataIndex: 'name',
                  render: (text: string, record: any) => {
                    const targetId = record.dealer_id || record.id;
                    return (
                      <a
                        onClick={(e) => {
                          e.stopPropagation();
                          if (targetId) navigate(`/admin/dealer/${targetId}`);
                        }}
                        style={{ fontWeight: 'bold', color: '#1890ff' }}
                      >
                        {text || '—'}
                      </a>
                    );
                  },
                },
                { title: 'Торговые', dataIndex: 'salespeople_count' },
                { title: 'Магазины', dataIndex: 'shops_count' },
                { title: 'Доставки (день)', dataIndex: 'today_deliveries_count' },
                {
                  title: 'Деньги',
                  dataIndex: 'total_money',
                  render: (v) => formatNumber(v, 3) + ' TMT',
                },
                {
                  title: 'Переход',
                  key: 'action',
                  render: (_: any, record: any) => {
                    const targetId = record.dealer_id || record.id;
                    return (
                      <Button
                        type="primary"
                        ghost
                        size="small"
                        onClick={(e: React.MouseEvent) => {
                          e.stopPropagation();
                          if (targetId) navigate(`/admin/dealer/${targetId}`);
                        }}
                      >
                        Перейти →
                      </Button>
                    );
                  },
                },
              ]}
            />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title={`Действия в системе за ${selectedDate.format('DD.MM.YYYY')}`}>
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
                { title: 'Инфо', dataIndex: 'user_info' },
                {
                  title: 'Сумма',
                  dataIndex: 'amount',
                  render: (val: number) => <Text strong>{val ? formatNumber(val, 3) + ' TMT' : '—'}</Text>,
                },
              ]}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default AdminDashboardHome;

