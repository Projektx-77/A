import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, DatePicker, Space, Button, Tag, Statistic, Row, Col, message, Modal, Form, InputNumber, Input, Divider } from 'antd';
import { ReloadOutlined, DollarOutlined, BankOutlined, ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import api, { unwrapList } from '../../api/client';
import { formatMoneyTwoDecimals } from '../../utils/format';

const { Title } = Typography;
const { RangePicker } = DatePicker;

interface DealerMoney {
  id: number;
  dealer: number;
  cash_amount: number;
  bank_amount: number;
  card_amount: number;
  trading_pool: number;
  total_amount: number;
}

interface AccountWithdrawal {
  id: number;
  dealer: number;
  amount: number;
  bank_commission_percent: number;
  bank_commission_amount: number;
  net_cash_amount: number;
  bank_balance_after: number;
  description: string;
  withdrawal_date: string;
  is_processed: boolean;
  processed_date: string | null;
  preview?: {
    commission: string;
    net_cash: string;
    bank_balance_after: string;
  };
}

interface AccountDeposit {
  id: number;
  dealer: number;
  cash_amount: number;
  bank_commission_percent: number;
  bank_commission_amount: number;
  net_bank_amount: number;
  cash_balance_after: number;
  description: string;
  deposit_date: string;
  is_processed: boolean;
  processed_date: string | null;
  preview?: {
    commission: string;
    net_bank: string;
    cash_balance_after: string;
  };
}

const DealerCashOperations: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [dealerMoney, setDealerMoney] = useState<DealerMoney | null>(null);
  const [withdrawals, setWithdrawals] = useState<AccountWithdrawal[]>([]);
  const [deposits, setDeposits] = useState<AccountDeposit[]>([]);
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs] | null>([dayjs().subtract(30, 'day'), dayjs()]);
  const [activeTab, setActiveTab] = useState('withdrawals');
  
  // Modal states
  const [withdrawalModalVisible, setWithdrawalModalVisible] = useState(false);
  const [depositModalVisible, setDepositModalVisible] = useState(false);
  const [form] = Form.useForm();

  const fetchDealerMoney = async () => {
    try {
      const res = await api.get('/dealer-money/');
      const list = unwrapList(res.data);
      if (list.length > 0) {
        setDealerMoney(list[0]);
      }
    } catch (error: any) {
      console.error('Error fetching dealer money:', error);
    }
  };

  const fetchWithdrawals = async () => {
    try {
      setLoading(true);
      const params: any = {};
      if (dateRange && dateRange[0] && dateRange[1]) {
        params.withdrawal_date_after = dateRange[0].format('YYYY-MM-DD');
        params.withdrawal_date_before = dateRange[1].format('YYYY-MM-DD');
      }
      const res = await api.get('/account-withdrawals/', { params });
      setWithdrawals(unwrapList(res.data));
    } catch (error: any) {
      console.error('Error fetching withdrawals:', error);
      message.error('Ошибка при загрузке выводов: ' + (error?.response?.data?.detail || error?.message));
    } finally {
      setLoading(false);
    }
  };

  const fetchDeposits = async () => {
    try {
      setLoading(true);
      const params: any = {};
      if (dateRange && dateRange[0] && dateRange[1]) {
        params.deposit_date_after = dateRange[0].format('YYYY-MM-DD');
        params.deposit_date_before = dateRange[1].format('YYYY-MM-DD');
      }
      const res = await api.get('/account-deposits/', { params });
      setDeposits(unwrapList(res.data));
    } catch (error: any) {
      console.error('Error fetching deposits:', error);
      message.error('Ошибка при загрузке внесений: ' + (error?.response?.data?.detail || error?.message));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDealerMoney();
    if (activeTab === 'withdrawals') {
      fetchWithdrawals();
    } else {
      fetchDeposits();
    }
  }, [dateRange, activeTab]);

  const handleWithdrawalSubmit = async (values: any) => {
    try {
      const payload = {
        amount: Number(values.amount),
        bank_commission_percent: Number(values.bank_commission_percent || 0),
        description: values.description || '',
      };
      
      await api.post('/account-withdrawals/', payload);
      message.success('Вывод со счёта успешно выполнен');
      setWithdrawalModalVisible(false);
      form.resetFields();
      fetchWithdrawals();
      fetchDealerMoney();
    } catch (error: any) {
      console.error('Error creating withdrawal:', error);
      message.error('Ошибка при выполнении вывода: ' + (error?.response?.data?.detail || error?.response?.data?.error || error?.message));
    }
  };

  const handleDepositSubmit = async (values: any) => {
    try {
      const payload = {
        cash_amount: Number(values.cash_amount),
        bank_commission_percent: Number(values.bank_commission_percent || 0),
        description: values.description || '',
      };
      
      await api.post('/account-deposits/', payload);
      message.success('Внесение наличных на счёт успешно выполнено');
      setDepositModalVisible(false);
      form.resetFields();
      fetchDeposits();
      fetchDealerMoney();
    } catch (error: any) {
      console.error('Error creating deposit:', error);
      message.error('Ошибка при выполнении внесения: ' + (error?.response?.data?.detail || error?.response?.data?.error || error?.message));
    }
  };

  const withdrawalColumns = [
    {
      title: 'Дата',
      dataIndex: 'withdrawal_date',
      key: 'withdrawal_date',
      render: (date: string) => dayjs(date).format('DD.MM.YYYY HH:mm'),
      sorter: (a: AccountWithdrawal, b: AccountWithdrawal) => 
        new Date(a.withdrawal_date).getTime() - new Date(b.withdrawal_date).getTime(),
    },
    {
      title: 'Сумма вывода',
      dataIndex: 'amount',
      key: 'amount',
      render: (amount: number) => formatMoneyTwoDecimals(amount),
      sorter: (a: AccountWithdrawal, b: AccountWithdrawal) => 
        Number(a.amount) - Number(b.amount),
    },
    {
      title: 'Комиссия банка',
      dataIndex: 'bank_commission_amount',
      key: 'bank_commission_amount',
      render: (amount: number) => formatMoneyTwoDecimals(amount),
    },
    {
      title: 'На наличные',
      dataIndex: 'net_cash_amount',
      key: 'net_cash_amount',
      render: (amount: number) => formatMoneyTwoDecimals(amount),
    },
    {
      title: 'Остаток на счёте',
      dataIndex: 'bank_balance_after',
      key: 'bank_balance_after',
      render: (amount: number) => formatMoneyTwoDecimals(amount),
    },
    {
      title: 'Статус',
      dataIndex: 'is_processed',
      key: 'is_processed',
      render: (processed: boolean) => (
        <Tag color={processed ? 'green' : 'orange'}>
          {processed ? 'Обработан' : 'В обработке'}
        </Tag>
      ),
    },
    {
      title: 'Описание',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
  ];

  const depositColumns = [
    {
      title: 'Дата',
      dataIndex: 'deposit_date',
      key: 'deposit_date',
      render: (date: string) => dayjs(date).format('DD.MM.YYYY HH:mm'),
      sorter: (a: AccountDeposit, b: AccountDeposit) => 
        new Date(a.deposit_date).getTime() - new Date(b.deposit_date).getTime(),
    },
    {
      title: 'Сумма наличных',
      dataIndex: 'cash_amount',
      key: 'cash_amount',
      render: (amount: number) => formatMoneyTwoDecimals(amount),
      sorter: (a: AccountDeposit, b: AccountDeposit) => 
        Number(a.cash_amount) - Number(b.cash_amount),
    },
    {
      title: 'Комиссия банка',
      dataIndex: 'bank_commission_amount',
      key: 'bank_commission_amount',
      render: (amount: number) => formatMoneyTwoDecimals(amount),
    },
    {
      title: 'На счёт',
      dataIndex: 'net_bank_amount',
      key: 'net_bank_amount',
      render: (amount: number) => formatMoneyTwoDecimals(amount),
    },
    {
      title: 'Остаток наличных',
      dataIndex: 'cash_balance_after',
      key: 'cash_balance_after',
      render: (amount: number) => formatMoneyTwoDecimals(amount),
    },
    {
      title: 'Статус',
      dataIndex: 'is_processed',
      key: 'is_processed',
      render: (processed: boolean) => (
        <Tag color={processed ? 'green' : 'orange'}>
          {processed ? 'Обработан' : 'В обработке'}
        </Tag>
      ),
    },
    {
      title: 'Описание',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
  ];

  return (
    <div>
      <Title level={2}>Операции с наличными</Title>

      {/* Текущие балансы */}
      {dealerMoney && (
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col xs={12} sm={8}>
            <Card>
              <Statistic
                title="Наличные"
                value={dealerMoney.cash_amount}
                formatter={(value) => formatMoneyTwoDecimals(value).replace(' TMT', '')}
                suffix="TMT"
                prefix={<DollarOutlined style={{ color: '#52c41a' }} />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col xs={12} sm={8}>
            <Card>
              <Statistic
                title="На счётах"
                value={dealerMoney.bank_amount}
                formatter={(value) => formatMoneyTwoDecimals(value).replace(' TMT', '')}
                suffix="TMT"
                prefix={<BankOutlined style={{ color: '#1890ff' }} />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col xs={12} sm={8}>
            <Card>
              <Statistic
                title="На картах"
                value={dealerMoney.card_amount}
                formatter={(value) => formatMoneyTwoDecimals(value).replace(' TMT', '')}
                suffix="TMT"
                prefix={<BankOutlined style={{ color: '#722ed1' }} />}
                valueStyle={{ color: '#722ed1' }}
              />
            </Card>
          </Col>
        </Row>
      )}

      {/* Фильтры и кнопки действий */}
      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <RangePicker
            value={dateRange}
            onChange={(dates) => setDateRange(dates ? [dates[0], dates[1]] as [dayjs.Dayjs, dayjs.Dayjs] : null)}
            format="DD.MM.YYYY"
          />
          <Button 
            type="primary" 
            icon={<ArrowDownOutlined />}
            onClick={() => {
              setWithdrawalModalVisible(true);
            }}
          >
            Вывести со счёта
          </Button>
          <Button 
            type="primary" 
            icon={<ArrowUpOutlined />}
            onClick={() => {
              setDepositModalVisible(true);
            }}
          >
            Внести на счёт
          </Button>
          <Button icon={<ReloadOutlined />} onClick={() => {
            fetchDealerMoney();
            if (activeTab === 'withdrawals') {
              fetchWithdrawals();
            } else {
              fetchDeposits();
            }
          }}>
            Обновить
          </Button>
        </Space>
      </Card>

      {/* Таблицы операций */}
      <Card
        tabList={[
          { key: 'withdrawals', tab: 'Выводы со счёта' },
          { key: 'deposits', tab: 'Внесения на счёт' },
        ]}
        activeTabKey={activeTab}
        onTabChange={setActiveTab}
      >
        {activeTab === 'withdrawals' && (
          <Spin spinning={loading}>
            <Table
              columns={withdrawalColumns}
              dataSource={withdrawals}
              rowKey="id"
              pagination={{
                pageSize: 20,
                showSizeChanger: true,
                showTotal: (total) => `Всего: ${total}`,
              }}
              scroll={{ x: 1200 }}
            />
          </Spin>
        )}
        {activeTab === 'deposits' && (
          <Spin spinning={loading}>
            <Table
              columns={depositColumns}
              dataSource={deposits}
              rowKey="id"
              pagination={{
                pageSize: 20,
                showSizeChanger: true,
                showTotal: (total) => `Всего: ${total}`,
              }}
              scroll={{ x: 1200 }}
            />
          </Spin>
        )}
      </Card>

      {/* Модальное окно для вывода со счёта */}
      <Modal
        title="Вывод денег со счёта"
        open={withdrawalModalVisible}
        onCancel={() => {
          setWithdrawalModalVisible(false);
          form.resetFields();
        }}
        footer={null}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleWithdrawalSubmit}
        >
          <Form.Item
            label="Сумма вывода (TMT)"
            name="amount"
            rules={[{ required: true, message: 'Введите сумму вывода' }]}
          >
            <InputNumber
              min={0.01}
              precision={2}
              style={{ width: '100%' }}
              placeholder="Введите сумму"
            />
          </Form.Item>
          
          <Form.Item
            label="Комиссия банка (%)"
            name="bank_commission_percent"
            initialValue={0}
          >
            <InputNumber
              min={0}
              max={100}
              precision={2}
              style={{ width: '100%' }}
              placeholder="Комиссия банка"
            />
          </Form.Item>

          <Form.Item
            label="Описание"
            name="description"
          >
            <Input.TextArea
              rows={3}
              placeholder="Необязательное описание"
            />
          </Form.Item>

          <Divider />
          
          {dealerMoney && (
            <div style={{ marginBottom: 16, padding: 12, background: '#f5f5f5', borderRadius: 4 }}>
              <div><strong>Текущий счёт:</strong> {formatMoneyTwoDecimals(dealerMoney.bank_amount)}</div>
              <div><strong>Текущие наличные:</strong> {formatMoneyTwoDecimals(dealerMoney.cash_amount)}</div>
            </div>
          )}

          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              Выполнить вывод
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* Модальное окно для внесения на счёт */}
      <Modal
        title="Внесение наличных на счёт"
        open={depositModalVisible}
        onCancel={() => {
          setDepositModalVisible(false);
          form.resetFields();
        }}
        footer={null}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleDepositSubmit}
        >
          <Form.Item
            label="Сумма наличных (TMT)"
            name="cash_amount"
            rules={[
              { required: true, message: 'Введите сумму наличных' },
              {
                validator: (_, value) => {
                  if (dealerMoney && value > Number(dealerMoney.cash_amount)) {
                    return Promise.reject('Недостаточно наличных');
                  }
                  return Promise.resolve();
                }
              }
            ]}
          >
            <InputNumber
              min={0.01}
              precision={2}
              style={{ width: '100%' }}
              placeholder="Введите сумму"
            />
          </Form.Item>
          
          <Form.Item
            label="Комиссия банка (%)"
            name="bank_commission_percent"
            initialValue={0}
          >
            <InputNumber
              min={0}
              max={100}
              precision={2}
              style={{ width: '100%' }}
              placeholder="Комиссия банка"
            />
          </Form.Item>

          <Form.Item
            label="Описание"
            name="description"
          >
            <Input.TextArea
              rows={3}
              placeholder="Необязательное описание"
            />
          </Form.Item>

          <Divider />
          
          {dealerMoney && (
            <div style={{ marginBottom: 16, padding: 12, background: '#f5f5f5', borderRadius: 4 }}>
              <div><strong>Текущий счёт:</strong> {formatMoneyTwoDecimals(dealerMoney.bank_amount)}</div>
              <div><strong>Текущие наличные:</strong> {formatMoneyTwoDecimals(dealerMoney.cash_amount)}</div>
            </div>
          )}

          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              Выполнить внесение
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default DealerCashOperations;