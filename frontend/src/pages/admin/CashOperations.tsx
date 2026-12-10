import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, DatePicker, Space, Button, Tag, Statistic, Row, Col, message, Select } from 'antd';
import { ReloadOutlined, DollarOutlined, BankOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import api, { unwrapList } from '../../api/client';

const { Title } = Typography;
const { RangePicker } = DatePicker;

interface Dealer {
  id: number;
  name: string;
}

interface DealerMoney {
  id: number;
  dealer: number;
  dealer_name: string;
  cash_amount: number;
  bank_amount: number;
  card_amount: number;
  trading_pool: number;
  total_amount: number;
}

interface AccountWithdrawal {
  id: number;
  dealer: number;
  dealer_name: string;
  amount: number;
  bank_commission_percent: number;
  bank_commission_amount: number;
  net_cash_amount: number;
  bank_balance_after: number;
  description: string;
  withdrawal_date: string;
  is_processed: boolean;
  processed_date: string | null;
}

interface AccountDeposit {
  id: number;
  dealer: number;
  dealer_name: string;
  cash_amount: number;
  bank_commission_percent: number;
  bank_commission_amount: number;
  net_bank_amount: number;
  cash_balance_after: number;
  description: string;
  deposit_date: string;
  is_processed: boolean;
  processed_date: string | null;
}

const AdminCashOperations: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [dealers, setDealers] = useState<Dealer[]>([]);
  const [selectedDealer, setSelectedDealer] = useState<number | null>(null);
  const [dealerMoney, setDealerMoney] = useState<DealerMoney[]>([]);
  const [withdrawals, setWithdrawals] = useState<AccountWithdrawal[]>([]);
  const [deposits, setDeposits] = useState<AccountDeposit[]>([]);
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs] | null>([dayjs().subtract(30, 'day'), dayjs()]);
  const [activeTab, setActiveTab] = useState<'money' | 'withdrawals' | 'deposits'>('money');

  const fetchDealers = async () => {
    try {
      const res = await api.get('/dealers/');
      setDealers(unwrapList(res.data));
    } catch (error: any) {
      console.error('Error fetching dealers:', error);
    }
  };

  const fetchDealerMoney = async () => {
    try {
      setLoading(true);
      const params: any = {};
      if (selectedDealer) {
        params.dealer = selectedDealer;
      }
      const res = await api.get('/dealer-money/', { params });
      setDealerMoney(unwrapList(res.data));
    } catch (error: any) {
      console.error('Error fetching dealer money:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchWithdrawals = async () => {
    try {
      setLoading(true);
      const params: any = {};
      if (selectedDealer) {
        params.dealer = selectedDealer;
      }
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
      if (selectedDealer) {
        params.dealer = selectedDealer;
      }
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
    fetchDealers();
  }, []);

  useEffect(() => {
    if (activeTab === 'money') {
      fetchDealerMoney();
    } else if (activeTab === 'withdrawals') {
      fetchWithdrawals();
    } else {
      fetchDeposits();
    }
  }, [selectedDealer, dateRange, activeTab]);

  const moneyColumns = [
    {
      title: 'Дилер',
      dataIndex: 'dealer_name',
      key: 'dealer_name',
      sorter: (a: DealerMoney, b: DealerMoney) => a.dealer_name.localeCompare(b.dealer_name),
    },
    {
      title: 'Наличные',
      dataIndex: 'cash_amount',
      key: 'cash_amount',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
      sorter: (a: DealerMoney, b: DealerMoney) => Number(a.cash_amount) - Number(b.cash_amount),
    },
    {
      title: 'На счётах',
      dataIndex: 'bank_amount',
      key: 'bank_amount',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
      sorter: (a: DealerMoney, b: DealerMoney) => Number(a.bank_amount) - Number(b.bank_amount),
    },
    {
      title: 'На картах',
      dataIndex: 'card_amount',
      key: 'card_amount',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
      sorter: (a: DealerMoney, b: DealerMoney) => Number(a.card_amount) - Number(b.card_amount),
    },
    {
      title: 'Всего',
      dataIndex: 'total_amount',
      key: 'total_amount',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
      sorter: (a: DealerMoney, b: DealerMoney) => Number(a.total_amount) - Number(b.total_amount),
    },
  ];

  const withdrawalColumns = [
    {
      title: 'Дилер',
      dataIndex: 'dealer_name',
      key: 'dealer_name',
      sorter: (a: AccountWithdrawal, b: AccountWithdrawal) => a.dealer_name.localeCompare(b.dealer_name),
    },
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
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
      sorter: (a: AccountWithdrawal, b: AccountWithdrawal) => 
        Number(a.amount) - Number(b.amount),
    },
    {
      title: 'Комиссия',
      dataIndex: 'bank_commission_amount',
      key: 'bank_commission_amount',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
    },
    {
      title: 'На наличные',
      dataIndex: 'net_cash_amount',
      key: 'net_cash_amount',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
    },
    {
      title: 'Остаток счёта',
      dataIndex: 'bank_balance_after',
      key: 'bank_balance_after',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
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
      title: 'Дилер',
      dataIndex: 'dealer_name',
      key: 'dealer_name',
      sorter: (a: AccountDeposit, b: AccountDeposit) => a.dealer_name.localeCompare(b.dealer_name),
    },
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
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
      sorter: (a: AccountDeposit, b: AccountDeposit) => 
        Number(a.cash_amount) - Number(b.cash_amount),
    },
    {
      title: 'Комиссия',
      dataIndex: 'bank_commission_amount',
      key: 'bank_commission_amount',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
    },
    {
      title: 'На счёт',
      dataIndex: 'net_bank_amount',
      key: 'net_bank_amount',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
    },
    {
      title: 'Остаток наличных',
      dataIndex: 'cash_balance_after',
      key: 'cash_balance_after',
      render: (amount: number) => `${Number(amount).toFixed(2)} TMT`,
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
      <Title level={2}>Операции с наличными (Все дилеры)</Title>

      {/* Фильтры */}
      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <Select
            style={{ width: 250 }}
            placeholder="Выберите дилера"
            allowClear
            value={selectedDealer}
            onChange={setSelectedDealer}
            options={dealers.map(d => ({ label: d.name, value: d.id }))}
          />
          <RangePicker
            value={dateRange}
            onChange={(dates) => setDateRange(dates ? [dates[0], dates[1]] as [dayjs.Dayjs, dayjs.Dayjs] : null)}
            format="DD.MM.YYYY"
          />
          <Button icon={<ReloadOutlined />} onClick={() => {
            if (activeTab === 'money') {
              fetchDealerMoney();
            } else if (activeTab === 'withdrawals') {
              fetchWithdrawals();
            } else {
              fetchDeposits();
            }
          }}>
            Обновить
          </Button>
        </Space>
      </Card>

      {/* Общая статистика */}
      {activeTab === 'money' && dealerMoney.length > 0 && (
        <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
          <Col xs={12} sm={ 8}>
            <Card>
              <Statistic
                title="Всего наличных"
                value={dealerMoney.reduce((sum, m) => sum + (Number(m.cash_amount) || 0), 0)}
                precision={2}
                suffix="TMT"
                prefix={<DollarOutlined style={{ color: '#52c41a' }} />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col xs={12} sm={8}>
            <Card>
              <Statistic
                title="Всего на счетах"
                value={dealerMoney.reduce((sum, m) => sum + (Number(m.bank_amount) || 0), 0)}
                precision={2}
                suffix="TMT"
                prefix={<BankOutlined style={{ color: '#1890ff' }} />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col xs={12} sm={8}>
            <Card>
              <Statistic
                title="Всего на картах"
                value={dealerMoney.reduce((sum, m) => sum + (Number(m.card_amount) || 0), 0)}
                precision={2}
                suffix="TMT"
                prefix={<BankOutlined style={{ color: '#722ed1' }} />}
                valueStyle={{ color: '#722ed1' }}
              />
            </Card>
          </Col>
        </Row>
      )}

      {/* Таблицы */}
      <Card
        tabList={[
          { key: 'money', tab: 'Балансы дилеров' },
          { key: 'withdrawals', tab: 'Выводы со счёта' },
          { key: 'deposits', tab: 'Внесения на счёт' },
        ]}
        activeTabKey={activeTab}
        onTabChange={(key) => setActiveTab(key as 'money' | 'withdrawals' | 'deposits')}
      >
        <Spin spinning={loading}>
          {activeTab === 'money' && (
            <Table
              columns={moneyColumns}
              dataSource={dealerMoney}
              rowKey="id"
              pagination={{
                pageSize: 20,
                showSizeChanger: true,
                showTotal: (total) => `Всего: ${total}`,
              }}
              scroll={{ x: 1200 }}
            />
          )}
          {activeTab === 'withdrawals' && (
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
          )}
          {activeTab === 'deposits' && (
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
          )}
        </Spin>
      </Card>
    </div>
  );
};

export default AdminCashOperations;