import React, { useEffect, useState } from 'react';
import { Table, Card, Typography, DatePicker, Space, Select } from 'antd';
import { CalendarOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import api, { unwrapList } from '../../api/client';

const { Title, Text } = Typography;
const { RangePicker } = DatePicker;
const { Option } = Select;

interface DealerBalanceReport {
  id: number;
  dealer_name: string;
  report_date: string;
  factory_debt_e3: number;
  shop_balance_f3: number;
  warehouse_balance_h3: number;
  vehicle_balance_i3: number;
  dealer_cash_j3: number;
  dealer_bank_k3: number;
  dealer_card: number;
  daily_shopdelivery_m3: number;
  salesperson_percentage: number;
  dealer_percentage: number;
  salesperson_percent_amount_f4: number;
  warehouse_percent_amount_h4: number;
  vehicle_percent_amount_i4: number;
  result_amount: number;
  previous_result_amount: number;
  difference_from_previous: number;
  calculated_at: string;
}

const DealerBalanceReports: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [reports, setReports] = useState<DealerBalanceReport[]>([]);
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs]>([
    dayjs(),
    dayjs(),
  ]);
  const [selectedDealer, setSelectedDealer] = useState<number | null>(null);
  const [dealers, setDealers] = useState<any[]>([]);

  const fetchReports = async () => {
    try {
      setLoading(true);
      const params: any = {};
      if (dateRange) {
        params.date_from = dateRange[0].format('YYYY-MM-DD');
        params.date_to = dateRange[1].format('YYYY-MM-DD');
      }
      if (selectedDealer) {
        params.dealer = selectedDealer;
      }
      const response = await api.get('/dealer-balance-reports/', { params });
      setReports(unwrapList(response.data));
    } catch (e) {
      console.error('Error fetching dealer balance reports:', e);
    } finally {
      setLoading(false);
    }
  };

  const fetchDealers = async () => {
    try {
      const response = await api.get('/dealers/');
      setDealers(unwrapList(response.data));
    } catch (e) {
      console.error('Error fetching dealers:', e);
    }
  };

  useEffect(() => {
    fetchReports();
    fetchDealers();
  }, [dateRange, selectedDealer]);

  const columns = [
    {
      title: 'Дилер',
      dataIndex: 'dealer_name',
      key: 'dealer_name',
    },
    {
      title: 'Дата',
      dataIndex: 'report_date',
      key: 'report_date',
      render: (date: string) => dayjs(date).format('DD.MM.YYYY'),
    },
    {
      title: 'Долг заводу (E3)',
      dataIndex: 'factory_debt_e3',
      key: 'factory_debt_e3',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Остаток магазинов (F3)',
      dataIndex: 'shop_balance_f3',
      key: 'shop_balance_f3',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Остаток склада (H3)',
      dataIndex: 'warehouse_balance_h3',
      key: 'warehouse_balance_h3',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Остаток машин (I3)',
      dataIndex: 'vehicle_balance_i3',
      key: 'vehicle_balance_i3',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Наличные (J3)',
      dataIndex: 'dealer_cash_j3',
      key: 'dealer_cash_j3',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Счета (K3)',
      dataIndex: 'dealer_bank_k3',
      key: 'dealer_bank_k3',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Карта',
      dataIndex: 'dealer_card',
      key: 'dealer_card',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Доставка за день (M3)',
      dataIndex: 'daily_shopdelivery_m3',
      key: 'daily_shopdelivery_m3',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Процент реализатора',
      dataIndex: 'salesperson_percentage',
      key: 'salesperson_percentage',
      render: (value: number) => `${value}%`,
    },
    {
      title: 'Процент дилера',
      dataIndex: 'dealer_percentage',
      key: 'dealer_percentage',
      render: (value: number) => `${value}%`,
    },
    {
      title: 'F4 (F3 * %)',
      dataIndex: 'salesperson_percent_amount_f4',
      key: 'salesperson_percent_amount_f4',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'H4 (H3 * %)',
      dataIndex: 'warehouse_percent_amount_h4',
      key: 'warehouse_percent_amount_h4',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'I4 (I3 * %)',
      dataIndex: 'vehicle_percent_amount_i4',
      key: 'vehicle_percent_amount_i4',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Итог +/-',
      dataIndex: 'result_amount',
      key: 'result_amount',
      render: (value: number) => (
        <Text strong style={{ color: value >= 0 ? '#52c41a' : '#ff4d4f' }}>
          {value >= 0 ? '+' : ''}{(Number(value) || 0).toFixed(2)} TMT
        </Text>
      ),
    },
    {
      title: 'Предыдущий итог',
      dataIndex: 'previous_result_amount',
      key: 'previous_result_amount',
      render: (value: number) => `${(Number(value) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Разница',
      dataIndex: 'difference_from_previous',
      key: 'difference_from_previous',
      render: (value: number) => (
        <Text strong style={{ color: value >= 0 ? '#52c41a' : '#ff4d4f' }}>
          {value >= 0 ? '+' : ''}{(Number(value) || 0).toFixed(2)} TMT
        </Text>
      ),
    },
    {
      title: 'Расчет в',
      dataIndex: 'calculated_at',
      key: 'calculated_at',
      render: (date: string) => dayjs(date).format('DD.MM.YYYY HH:mm'),
    },
  ];

  return (
    <div>
      <Title level={2}>Отчеты баланса дилеров</Title>
      
      <Card style={{ marginBottom: 16 }}>
        <Space>
          <CalendarOutlined style={{ fontSize: 18, color: '#1890ff' }} />
          <Text strong>Период:</Text>
          <RangePicker
            value={dateRange}
            onChange={(dates) => setDateRange(dates as [dayjs.Dayjs, dayjs.Dayjs])}
            format="YYYY-MM-DD"
          />
          <Text strong>Дилер:</Text>
          <Select
            style={{ width: 200 }}
            placeholder="Все дилеры"
            allowClear
            value={selectedDealer}
            onChange={setSelectedDealer}
          >
            {dealers.map((dealer) => (
              <Option key={dealer.id} value={dealer.id}>
                {dealer.name}
              </Option>
            ))}
          </Select>
        </Space>
      </Card>

      <Card>
        <Table
          dataSource={reports}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 20 }}
          scroll={{ x: 2000 }}
        />
      </Card>
    </div>
  );
};

export default DealerBalanceReports;
