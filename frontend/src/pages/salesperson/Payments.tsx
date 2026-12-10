import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, Input, Space, Tag, Button, Modal, Form, Select, message, Tabs } from 'antd';
import { SearchOutlined, PlusOutlined, WalletOutlined, BankOutlined, DollarOutlined } from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import axios from 'axios';

const { Title } = Typography;
const { Option } = Select;

interface ShopPayment {
  id: number;
  shop_name: string;
  amount: number | string;
  payment_method: string;
  payment_date: string;
  description: string;
}

interface DealerPayment {
  id: number;
  dealer_name: string;
  amount: number | string;
  payment_method: string;
  payment_date: string;
  description: string;
}

interface Shop {
  id: number;
  name: string;
  coa_code?: string;
  phone?: string;
}

const SalespersonPayments: React.FC = () => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [shopPayments, setShopPayments] = useState<ShopPayment[]>([]);
  const [dealerPayments, setDealerPayments] = useState<DealerPayment[]>([]);
  const [searchText, setSearchText] = useState('');
  const [shopModalVisible, setShopModalVisible] = useState(false);
  const [dealerModalVisible, setDealerModalVisible] = useState(false);
  const [shops, setShops] = useState<Shop[]>([]);

  const [shopForm] = Form.useForm();
  const [dealerForm] = Form.useForm();

  const fetchPayments = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};

      const [shopPaymentsRes, dealerPaymentsRes] = await Promise.all([
        axios.get('http://127.0.0.1:8000/api/shop-payments/', { headers }),
        axios.get('http://127.0.0.1:8000/api/salesperson/dealer-payments/', { headers }).catch(() => ({ data: [] }))
      ]);

      setShopPayments(shopPaymentsRes.data);
      setDealerPayments(dealerPaymentsRes.data);
    } catch (error) {
      console.error('Error fetching payments:', error);
      // Временные демо данные
      setShopPayments([
        {
          id: 1,
          shop_name: 'Магазин №1',
          amount: 50000,
          payment_method: 'cash',
          payment_date: '2024-01-15',
          description: 'Оплата по долгу'
        },
        {
          id: 2,
          shop_name: 'Магазин №2',
          amount: 75000,
          payment_method: 'card',
          payment_date: '2024-01-14',
          description: 'Ежедневная выручка'
        }
      ]);
      setDealerPayments([]);
    } finally {
      setLoading(false);
    }
  };

  const fetchReferenceData = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};

      const shopsRes = await axios.get('http://127.0.0.1:8000/api/shops/', { headers });
      setShops(shopsRes.data);
    } catch (error) {
      console.error('Error fetching reference data:', error);
    }
  };

  useEffect(() => {
    fetchPayments();
    fetchReferenceData();
  }, []);

  const handleCreateShopPayment = async (values: any) => {
    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};

      await axios.post('http://127.0.0.1:8000/api/shop-payments/', values, { headers });
      message.success('Оплата от магазина успешно записана');
      setShopModalVisible(false);
      shopForm.resetFields();
      fetchPayments();
    } catch (error) {
      console.error('Error creating shop payment:', error);
      message.error('Ошибка при записи оплаты');
    }
  };

  const handleCreateDealerPayment = async (values: any) => {
    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};

      await axios.post('http://127.0.0.1:8000/api/salesperson/dealer-payments/', values, { headers });
      message.success('Передача денег дилеру успешно записана');
      setDealerModalVisible(false);
      dealerForm.resetFields();
      fetchPayments();
    } catch (error) {
      console.error('Error creating dealer payment:', error);
      message.error('Ошибка при передаче денег');
    }
  };

  const getPaymentIcon = (method: string) => {
    switch (method) {
      case 'cash': return <DollarOutlined />;
      case 'card': return <BankOutlined />;
      case 'transfer': return <WalletOutlined />;
      default: return <WalletOutlined />;
    }
  };

  const getPaymentLabel = (method: string) => {
    switch (method) {
      case 'cash': return 'Наличные';
      case 'card': return 'Карта';
      case 'transfer': return 'Перевод';
      default: return method;
    }
  };

  const shopPaymentColumns = [
    {
      title: t('salesperson.shopName'),
      dataIndex: 'shop_name',
      key: 'shop_name',
    },
    {
      title: 'Сумма',
      dataIndex: 'amount',
      key: 'amount',
      render: (amount: any) => <Tag color="green">{amount} TMT</Tag>,
    },
    {
      title: 'Способ',
      dataIndex: 'payment_method',
      key: 'payment_method',
      render: (method: string) => (
        <Space>
          {getPaymentIcon(method)}
          {getPaymentLabel(method)}
        </Space>
      ),
    },
    {
      title: 'Дата',
      dataIndex: 'payment_date',
      key: 'payment_date',
    },
    {
      title: 'Примечание',
      dataIndex: 'description',
      key: 'description',
    },
  ];

  const dealerPaymentColumns = [
    {
      title: 'Дилер',
      dataIndex: 'dealer_name',
      key: 'dealer_name',
    },
    {
      title: 'Сумма',
      dataIndex: 'amount',
      key: 'amount',
      render: (amount: any) => <Tag color="blue">{amount} TMT</Tag>,
    },
    {
      title: 'Способ',
      dataIndex: 'payment_method',
      key: 'payment_method',
      render: (method: string) => (
        <Space>
          {getPaymentIcon(method)}
          {getPaymentLabel(method)}
        </Space>
      ),
    },
    {
      title: 'Дата',
      dataIndex: 'payment_date',
      key: 'payment_date',
    },
    {
      title: 'Примечание',
      dataIndex: 'description',
      key: 'description',
    },
  ];

  return (
    <div>
      <Title level={2}>{t('salesperson.payments')}</Title>

      <Tabs defaultActiveKey="shop-payments">
        <Tabs.TabPane tab="Приход от магазинов" key="shop-payments">
          <Card style={{ marginBottom: 16 }}>
            <Space>
              <Input
                placeholder={t('salesperson.searchPlaceholder')}
                prefix={<SearchOutlined />}
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
                style={{ width: 250 }}
              />
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setShopModalVisible(true)}
              >
                Приход от магазина
              </Button>
            </Space>
          </Card>

          <Card>
            <Spin spinning={loading}>
              <Table
                columns={shopPaymentColumns}
                dataSource={shopPayments.filter(p =>
                  p.shop_name.toLowerCase().includes(searchText.toLowerCase())
                )}
                rowKey="id"
                pagination={{ pageSize: 10 }}
              />
            </Spin>
          </Card>
        </Tabs.TabPane>

        <Tabs.TabPane tab="Передача дилеру" key="dealer-payments">
          <Card style={{ marginBottom: 16 }}>
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => setDealerModalVisible(true)}
            >
              Передать деньги дилеру
            </Button>
          </Card>

          <Card>
            <Spin spinning={loading}>
              <Table
                columns={dealerPaymentColumns}
                dataSource={dealerPayments}
                rowKey="id"
                pagination={{ pageSize: 10 }}
              />
            </Spin>
          </Card>
        </Tabs.TabPane>
      </Tabs>

      {/* Модальное окно для прихода от магазина */}
      <Modal
        title="Приход от магазина"
        open={shopModalVisible}
        onCancel={() => {
          setShopModalVisible(false);
          shopForm.resetFields();
        }}
        footer={null}
        width={600}
      >
        <Form form={shopForm} layout="vertical" onFinish={handleCreateShopPayment}>
          <Form.Item
            name="shop"
            label="Магазин (Поиск по коду, имени, тел)"
            rules={[{ required: true, message: 'Выберите магазин' }]}
          >
            <Select
              showSearch
              placeholder="Выберите или найдите магазин"
              optionFilterProp="children"
              filterOption={(input, option: any) =>
                String(option?.children || '').toLowerCase().includes(input.toLowerCase())
              }
            >
              {shops.map(shop => {
                const label = `${shop.name} ${shop.coa_code ? `[Код: ${shop.coa_code}]` : ''} ${shop.phone ? `[Тел: ${shop.phone}]` : ''}`;
                return (
                  <Option key={shop.id} value={shop.id}>{label}</Option>
                );
              })}
            </Select>
          </Form.Item>

          <Form.Item
            name="amount"
            label="Сумма"
            rules={[{ required: true, message: 'Введите сумму' }]}
          >
            <Input type="number" min={0} step={0.01} />
          </Form.Item>

          <Form.Item
            name="payment_method"
            label="Способ оплаты"
            rules={[{ required: true, message: 'Выберите способ оплаты' }]}
          >
            <Select placeholder="Выберите способ">
              <Option value="cash">Наличные</Option>
              <Option value="card">Карта</Option>
              <Option value="transfer">Перевод</Option>
            </Select>
          </Form.Item>

          <Form.Item name="description" label="Примечание">
            <Input.TextArea rows={3} />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                Сохранить
              </Button>
              <Button onClick={() => {
                setShopModalVisible(false);
                shopForm.resetFields();
              }}>
                Отмена
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* Модальное окно для передачи дилеру */}
      <Modal
        title="Передача денег дилеру"
        open={dealerModalVisible}
        onCancel={() => {
          setDealerModalVisible(false);
          dealerForm.resetFields();
        }}
        footer={null}
        width={600}
      >
        <Form form={dealerForm} layout="vertical" onFinish={handleCreateDealerPayment}>
          <Form.Item
            name="amount"
            label="Сумма"
            rules={[{ required: true, message: 'Введите сумму' }]}
          >
            <Input type="number" min={0} step={0.01} />
          </Form.Item>

          <Form.Item
            name="payment_method"
            label="Способ оплаты"
            rules={[{ required: true, message: 'Выберите способ оплаты' }]}
          >
            <Select placeholder="Выберите способ">
              <Option value="cash">Наличные</Option>
              <Option value="card">Карта</Option>
              <Option value="transfer">Счёт</Option>
            </Select>
          </Form.Item>

          <Form.Item name="description" label="Примечание">
            <Input.TextArea rows={3} />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                Передать
              </Button>
              <Button onClick={() => {
                setDealerModalVisible(false);
                dealerForm.resetFields();
              }}>
                Отмена
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default SalespersonPayments;