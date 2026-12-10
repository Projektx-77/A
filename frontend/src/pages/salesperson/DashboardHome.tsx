import React, { useEffect, useState } from 'react';
import { Card, Col, Row, Statistic, Typography, Spin, Button, Space, DatePicker, Table, Tag, Modal, Form, Input, Select, message } from 'antd';
import {
  InboxOutlined,
  CarOutlined,
  ShopOutlined,
  ShoppingCartOutlined,
  ArrowLeftOutlined,
  SwapOutlined,
  DollarOutlined,
  CalendarOutlined,
  UndoOutlined,
  PlusOutlined,
  CreditCardFilled,
  BankFilled,
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import dayjs from 'dayjs';
import api, { unwrapList } from '../../api/client';
import { formatNumber } from '../../utils/format';

const { Title, Text } = Typography;
const { Option } = Select;

const SalespersonDashboardHome: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState<dayjs.Dayjs>(dayjs());
  const [stats, setStats] = useState<any>(null);
  const [payModalOpen, setPayModalOpen] = useState(false);
  const [payForm] = Form.useForm();
  const navigate = useNavigate();

  const fetchStatsForDate = async (dateObj: dayjs.Dayjs) => {
    try {
      setLoading(true);
      const dateStr = dateObj.format('YYYY-MM-DD');
      const res = await api.get(`/salesperson/stats/?date=${dateStr}`);
      const list = unwrapList(res.data);
      setStats(list[0] || null);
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

  const handleSendMoneyToDealer = async (values: any) => {
    try {
      // Automatic transfer logic: if payment_method is 'card', automatically change to 'bank'
      if (values.payment_method === 'card') {
        values.payment_method = 'bank';
        message.info('Автоматический перевод с карты на банковский счет дилера');
      }
      
      await api.post('/salesperson-dealer-payments/', values);
      message.success('Деньги успешно переданы дилеру');
      setPayModalOpen(false);
      payForm.resetFields();
      fetchStatsForDate(selectedDate);
    } catch (e: any) {
      message.error(e?.response?.data?.detail || 'Ошибка при передаче денег');
    }
  };

  if (loading && !stats) return <Spin size="large" />;

  const activities = stats?.activities || [];

  return (
    <div>
      <Row justify="space-between" align="middle" style={{ marginBottom: 24 }}>
        <Col>
          <Title level={2} style={{ margin: 0 }}>
            Панель торгового{stats?.name ? `: ${stats.name}` : ''}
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

      {/* Раздел: Свои деньги */}
      <Title level={4} style={{ marginBottom: 16 }}>
        Мои деньги
      </Title>
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} md={8}>
          <Card style={{ background: '#f6ffed', borderColor: '#b7eb8f' }}>
            <Statistic
              title="Наличные на руках"
              value={Number(stats?.cash_on_hand) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<DollarOutlined style={{ color: '#52c41a' }} />}
            />
            <Button
              type="primary"
              icon={<PlusOutlined />}
              style={{ marginTop: 12, backgroundColor: '#52c41a' }}
              onClick={() => setPayModalOpen(true)}
            >
              Сдать деньги дилеру
            </Button>
          </Card>
        </Col>
        <Col xs={12} md={8}>
          <Card>
            <Statistic
              title="Карта"
              value={Number(stats?.card_amount) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<CreditCardFilled style={{ color: '#1890ff' }} />}
            />
            <Button
              type="primary"
              icon={<PlusOutlined />}
              style={{ marginTop: 12 }}
              onClick={() => setPayModalOpen(true)}
            >
              Перевести с карты
            </Button>
          </Card>
        </Col>
        <Col xs={12} md={8}>
          <Card>
            <Statistic
              title="Счета"
              value={Number(stats?.bank_amount) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<BankFilled style={{ color: '#722ed1' }} />}
            />
            <Button
              type="primary"
              icon={<PlusOutlined />}
              style={{ marginTop: 12 }}
              onClick={() => setPayModalOpen(true)}
            >
              Перевести со счета
            </Button>
          </Card>
        </Col>
      </Row>
      
      {/* Карточки навигации */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} md={8}>
          <Card 
            hoverable
            onClick={() => navigate('/salesperson/deliveries')}
            style={{ cursor: 'pointer', borderColor: '#1890ff' }}
          >
            <Statistic
              title="Доставка в магазин"
              value={Number(stats?.today_deliveries_count) || 0}
              suffix="доставок сегодня"
              prefix={<ShoppingCartOutlined style={{ color: '#1890ff' }} />}
            />
            <Text type="secondary">
              На сумму: {formatNumber(stats?.today_deliveries_sum, 2)}
            </Text>
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card 
            hoverable
            onClick={() => navigate('/salesperson/shops')}
            style={{ cursor: 'pointer', borderColor: '#52c41a' }}
          >
            <Statistic
              title="Остатки магазинов"
              value={Number(stats?.shops_debt_sum) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<ShopOutlined style={{ color: '#52c41a' }} />}
            />
            <Text type="secondary">
              Общий долг магазинов: {Number(stats?.shops_count) || 0} активных
            </Text>
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card 
            hoverable
            onClick={() => navigate('/salesperson/vehicle')}
            style={{ cursor: 'pointer', borderColor: '#fa8c16' }}
          >
            <Statistic
              title="Остатки в машине"
              value={Number(stats?.vehicle_stock_sum) || 0}
              formatter={(value) => formatNumber(value, 2).replace(' TMT', '')}
              suffix="TMT"
              prefix={<CarOutlined style={{ color: '#fa8c16' }} />}
            />
            <Text type="secondary">
              Стоимость товаров: {Number(stats?.vehicle_stock) || 0} позиций
            </Text>
          </Card>
        </Col>
      </Row>

      {/* Быстрые действия */}
      <Card title="Быстрые действия" style={{ marginBottom: 24 }}>
        <Space wrap>
          <Button icon={<InboxOutlined />} onClick={() => navigate('/salesperson/warehouse')}>Склад</Button>
          <Button icon={<CarOutlined />} onClick={() => navigate('/salesperson/vehicle')}>Машина</Button>
          <Button icon={<SwapOutlined />} onClick={() => navigate('/salesperson/vehicle-deliveries')}>Отправка на машину</Button>
          <Button icon={<ShopOutlined />} onClick={() => navigate('/salesperson/shops')}>Магазины</Button>
          <Button type="primary" icon={<ShoppingCartOutlined />} onClick={() => navigate('/salesperson/deliveries')}>
            Доставка
          </Button>
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/salesperson/returns')}>Возврат магазина</Button>
          <Button icon={<SwapOutlined />} onClick={() => navigate('/salesperson/vehicle-returns')}>На склад</Button>
        </Space>
      </Card>

      {/* Показатели за выбранную дату */}
      <Title level={4} style={{ marginBottom: 16 }}>
        Показатели за выбранную дату ({selectedDate.format('DD.MM.YYYY')})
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
            <Text type="secondary">Количество: {Number(stats?.today_deliveries_count) || 0}</Text>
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
            <Text type="secondary">Количество: {Number(stats?.today_returns_count) || 0}</Text>
          </Card>
        </Col>
      </Row>

      {/* Лог действий за дату */}
      <Card title={`Действия за ${selectedDate.format('DD.MM.YYYY')}`}>
        <Table
          rowKey="id"
          dataSource={activities}
          pagination={{ pageSize: 10 }}
          columns={[
            { title: 'Время', dataIndex: 'time', width: 90 },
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

      {/* Модальное окно передачи денег дилеру */}
      <Modal
        title="Сдать деньги дилеру"
        open={payModalOpen}
        onCancel={() => {
          setPayModalOpen(false);
          payForm.resetFields();
        }}
        footer={null}
      >
        <Form form={payForm} layout="vertical" onFinish={handleSendMoneyToDealer}>
          <Form.Item
            name="amount"
            label="Сумма (TMT)"
            rules={[{ required: true, message: 'Укажите сумму' }]}
          >
            <Input type="number" min={0} step={0.01} placeholder="Введите сумму" />
          </Form.Item>
          <Form.Item
            name="payment_method"
            label="Способ передачи"
            initialValue="bank"
            rules={[{ required: true, message: 'Выберите способ' }]}
          >
            <Select>
              <Option value="cash">Наличные</Option>
              <Option value="card">Карта (автоматически на счет)</Option>
              <Option value="bank">Банковский счёт</Option>
            </Select>
          </Form.Item>
          <Form.Item name="description" label="Примечание">
            <Input.TextArea rows={2} placeholder="Комментарий к передаче" />
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                Передать
              </Button>
              <Button onClick={() => setPayModalOpen(false)}>Отмена</Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default SalespersonDashboardHome;

