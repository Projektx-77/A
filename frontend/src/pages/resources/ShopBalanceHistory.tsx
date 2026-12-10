import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, Tag, Statistic, Row, Col, Button, Space, message } from 'antd';
import { ArrowLeftOutlined, DollarOutlined, ShoppingCartOutlined, UndoOutlined } from '@ant-design/icons';
import { useParams, useNavigate } from 'react-router-dom';
import dayjs from 'dayjs';
import api from '../../api/client';

const { Title } = Typography;

interface ShopBalanceHistoryEvent {
  id: string;
  type: 'delivery' | 'return' | 'payment';
  type_display: string;
  date: string;
  salesperson: string;
  dealer: string;
  product: string;
  amount: number;
  amount_display: string;
  description: string;
  balance_after: number;
  balance_after_display: string;
}

interface ShopBalanceHistoryData {
  shop: {
    id: number;
    name: string;
    code: string;
    dealer: string;
    salesperson: string;
    initial_debt: number;
  };
  latest_balance: {
    debt_amount: number;
    credit_amount: number;
    current_balance: number;
  } | null;
  events: ShopBalanceHistoryEvent[];
  total_events: number;
}

const ShopBalanceHistory: React.FC = () => {
  const { shopId } = useParams<{ shopId: string }>();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<ShopBalanceHistoryData | null>(null);

  const fetchHistory = async () => {
    try {
      setLoading(true);
      const res = await api.get(`/shop-balances/${shopId}/history/`);
      setData(res.data);
    } catch (error: any) {
      console.error('Error fetching shop balance history:', error);
      message.error('Ошибка при загрузке истории: ' + (error?.response?.data?.detail || error.message || 'Неизвестная ошибка'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (shopId) {
      fetchHistory();
    }
  }, [shopId]);

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'delivery': return 'blue';
      case 'return': return 'orange';
      case 'payment': return 'green';
      default: return 'default';
    }
  };

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'delivery': return <ShoppingCartOutlined />;
      case 'return': return <UndoOutlined />;
      case 'payment': return <DollarOutlined />;
      default: return null;
    }
  };

  const columns = [
    {
      title: 'Тип действия',
      dataIndex: 'type_display',
      key: 'type_display',
      width: 120,
      render: (text: string, record: ShopBalanceHistoryEvent) => (
        <Tag color={getTypeColor(record.type)} icon={getTypeIcon(record.type)}>
          {text}
        </Tag>
      ),
    },
    {
      title: 'Дата и время',
      dataIndex: 'date',
      key: 'date',
      width: 160,
      render: (date: string) => date ? dayjs(date).format('DD.MM.YYYY HH:mm') : '-',
      sorter: (a: ShopBalanceHistoryEvent, b: ShopBalanceHistoryEvent) => (a.date || '').localeCompare(b.date || ''),
    },
    {
      title: 'Торговый',
      dataIndex: 'salesperson',
      key: 'salesperson',
      width: 150,
      sorter: (a: ShopBalanceHistoryEvent, b: ShopBalanceHistoryEvent) => (a.salesperson || '').localeCompare(b.salesperson || ''),
    },
    {
      title: 'Дилер',
      dataIndex: 'dealer',
      key: 'dealer',
      width: 150,
    },
    {
      title: 'Описание',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: 'Сумма',
      dataIndex: 'amount_display',
      key: 'amount_display',
      width: 150,
      align: 'right' as const,
      render: (text: string, record: ShopBalanceHistoryEvent) => {
        let color = 'default';
        if (record.type === 'delivery') color = 'red';
        else if (record.type === 'return') color = 'green';
        else if (record.type === 'payment') color = 'blue';
        return <Tag color={color}>{text}</Tag>;
      },
    },
    {
      title: 'Остаток после',
      dataIndex: 'balance_after_display',
      key: 'balance_after_display',
      width: 150,
      align: 'right' as const,
      render: (text: string) => <Tag color="purple">{text}</Tag>,
    },
  ];

  if (loading) {
    return (
      <div style={{ padding: '50px', textAlign: 'center' }}>
        <Spin size="large" />
        <p style={{ marginTop: '20px' }}>Загрузка истории...</p>
      </div>
    );
  }

  if (!data) {
    return (
      <div style={{ padding: '50px', textAlign: 'center' }}>
        <p>Данные не найдены</p>
        <Button onClick={() => navigate(-1)}>Назад</Button>
      </div>
    );
  }

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <Space>
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate(-1)}>
            Назад
          </Button>
          <Title level={2} style={{ margin: 0 }}>
            История баланса: {data.shop.name}
          </Title>
        </Space>
      </div>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={24} sm={12}>
          <Card>
            <Statistic
              title="Текущий долг"
              value={data.latest_balance?.debt_amount || 0}
              precision={2}
              suffix="TMT"
              valueStyle={{ color: (data.latest_balance?.debt_amount || 0) > 0 ? '#ff4d4f' : '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12}>
          <Card>
            <Statistic
              title="Переплата (мы должны)"
              value={data.latest_balance?.credit_amount || 0}
              precision={2}
              suffix="TMT"
              valueStyle={{ color: (data.latest_balance?.credit_amount || 0) > 0 ? '#52c41a' : '#8c8c8c' }}
            />
          </Card>
        </Col>
      </Row>

      <Card>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <div>
            <strong>Магазин:</strong> {data.shop.name} (код: {data.shop.code || '—'})<br />
            <strong>Дилер:</strong> {data.shop.dealer}<br />
            <strong>Торговый:</strong> {data.shop.salesperson}
          </div>
          <div>
            <Tag color="purple" style={{ fontSize: 16, padding: '4px 12px' }}>
              Всего операций: {data.total_events}
            </Tag>
          </div>
        </div>
        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={data.events}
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

export default ShopBalanceHistory;
