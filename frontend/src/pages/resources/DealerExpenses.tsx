import React, { useEffect, useState, useMemo } from 'react';
import {
  Table,
  Card,
  Typography,
  Button,
  Modal,
  Form,
  Input,
  Select,
  DatePicker,
  Space,
  message,
  Popconfirm,
  Row,
  Col,
  Statistic,
  Tag
} from 'antd';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  FilterOutlined,
  ClearOutlined,
  SearchOutlined,
  DollarOutlined,
  FileTextOutlined
} from '@ant-design/icons';
import dayjs from 'dayjs';
import api, { unwrapList } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';

const { Title, Text } = Typography;
const { Option } = Select;
const { TextArea } = Input;
const { RangePicker } = DatePicker;

interface DealerExpense {
  id: number;
  dealer?: number;
  dealer_name: string;
  expense_type?: number;
  expense_type_name: string;
  amount: number;
  source: string;
  description: string;
  expense_date: string;
  created_at: string;
}

const DealerExpenses: React.FC = () => {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [loading, setLoading] = useState(true);
  const [expenses, setExpenses] = useState<DealerExpense[]>([]);
  const [dealers, setDealers] = useState<any[]>([]);
  const [expenseTypes, setExpenseTypes] = useState<any[]>([]);

  // Modal states
  const [modalVisible, setModalVisible] = useState(false);
  const [editingExpense, setEditingExpense] = useState<DealerExpense | null>(null);
  const [form] = Form.useForm();

  // Filter states
  const [selectedDealer, setSelectedDealer] = useState<number | 'all'>('all');
  const [selectedType, setSelectedType] = useState<number | 'all'>('all');
  const [selectedSource, setSelectedSource] = useState<string>('all');
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs]>([dayjs(), dayjs()]);
  const [searchText, setSearchText] = useState<string>('');

  const fetchExpenses = async () => {
    try {
      setLoading(true);
      const params: Record<string, string> = {};
      if (dateRange && dateRange[0] && dateRange[1]) {
        params.date_from = dateRange[0].format('YYYY-MM-DD');
        params.date_to = dateRange[1].format('YYYY-MM-DD');
      }
      const response = await api.get('/expenses/', { params });
      setExpenses(unwrapList(response.data));
    } catch (e) {
      console.error('Error fetching dealer expenses:', e);
      message.error('Ошибка при загрузке расходов');
    } finally {
      setLoading(false);
    }
  };

  const fetchExpenseTypes = async () => {
    try {
      const response = await api.get('/expense-types/');
      setExpenseTypes(unwrapList(response.data));
    } catch (e) {
      console.error('Error fetching expense types:', e);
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
    fetchExpenses();
    fetchExpenseTypes();
    if (isAdmin) {
      fetchDealers();
    }
  }, [isAdmin, dateRange]);

  // Reset filters
  const handleResetFilters = () => {
    setSelectedDealer('all');
    setSelectedType('all');
    setSelectedSource('all');
    setDateRange([dayjs(), dayjs()]);
    setSearchText('');
  };

  // Filtered expenses calculation
  const filteredExpenses = useMemo(() => {
    return expenses.filter((item) => {
      // Filter by dealer
      if (selectedDealer !== 'all') {
        if (item.dealer !== selectedDealer && item.dealer_name !== dealers.find(d => d.id === selectedDealer)?.name) {
          return false;
        }
      }

      // Filter by expense type
      if (selectedType !== 'all') {
        if (item.expense_type !== selectedType && item.expense_type_name !== expenseTypes.find(t => t.id === selectedType)?.name) {
          return false;
        }
      }

      // Filter by source
      if (selectedSource !== 'all') {
        if (item.source !== selectedSource) {
          return false;
        }
      }

      // Filter by search text
      if (searchText.trim() !== '') {
        const query = searchText.toLowerCase();
        const descMatch = (item.description || '').toLowerCase().includes(query);
        const dealerMatch = (item.dealer_name || '').toLowerCase().includes(query);
        const typeMatch = (item.expense_type_name || '').toLowerCase().includes(query);
        const amountMatch = String(item.amount).includes(query);
        if (!descMatch && !dealerMatch && !typeMatch && !amountMatch) {
          return false;
        }
      }

      return true;
    });
  }, [expenses, selectedDealer, selectedType, selectedSource, searchText, dealers, expenseTypes]);

  // Total summary for filtered items
  const totalAmount = useMemo(() => {
    return filteredExpenses.reduce((sum, item) => sum + (Number(item.amount) || 0), 0);
  }, [filteredExpenses]);

  const handleAdd = () => {
    setEditingExpense(null);
    form.resetFields();
    form.setFieldsValue({ expense_date: dayjs(), source: 'cash' });
    setModalVisible(true);
  };

  const handleEdit = (expense: DealerExpense) => {
    setEditingExpense(expense);
    form.setFieldsValue({
      ...expense,
      expense_date: dayjs(expense.expense_date),
    });
    setModalVisible(true);
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/expenses/${id}/`);
      message.success('Расход успешно удален');
      fetchExpenses();
    } catch (e) {
      console.error('Error deleting expense:', e);
      message.error('Ошибка при удалении расхода');
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      const data = {
        ...values,
        expense_date: values.expense_date.format('YYYY-MM-DD'),
      };

      if (editingExpense) {
        await api.put(`/expenses/${editingExpense.id}/`, data);
        message.success('Расход успешно обновлен');
      } else {
        await api.post('/expenses/', data);
        message.success('Расход успешно создан');
      }

      setModalVisible(false);
      fetchExpenses();
    } catch (e: any) {
      console.error('Error saving expense:', e);
      if (e.response && e.response.data) {
        const errorData = e.response.data;
        let errorMsg = 'Ошибка при сохранении расхода';
        if (typeof errorData === 'string') {
          errorMsg = errorData;
        } else if (errorData.error) {
          errorMsg = errorData.error;
        } else if (errorData.detail) {
          errorMsg = errorData.detail;
        } else if (typeof errorData === 'object') {
          errorMsg = Object.entries(errorData)
            .map(([field, errs]) => `${field}: ${Array.isArray(errs) ? errs.join(', ') : errs}`)
            .join(' | ');
        }
        message.error(errorMsg);
      } else if (e.message) {
        message.error(e.message);
      } else {
        message.error('Ошибка при сохранении расхода');
      }
    }
  };

  const columns = [
    ...(isAdmin ? [{
      title: 'Дилер',
      dataIndex: 'dealer_name',
      key: 'dealer_name',
      render: (text: string) => <strong>{text || '—'}</strong>,
    }] : []),
    {
      title: 'Тип расхода',
      dataIndex: 'expense_type_name',
      key: 'expense_type_name',
      render: (text: string) => <Tag color="blue">{text || '—'}</Tag>,
    },
    {
      title: 'Сумма',
      dataIndex: 'amount',
      key: 'amount',
      render: (value: number) => (
        <span style={{ fontWeight: 600, color: '#cf1322' }}>
          {Number(value || 0).toLocaleString('ru-RU', { minimumFractionDigits: 2 })} TMT
        </span>
      ),
    },
    {
      title: 'Источник',
      dataIndex: 'source',
      key: 'source',
      render: (value: string) => {
        const sourceMap: { [key: string]: { label: string; color: string } } = {
          cash: { label: 'Наличные', color: 'green' },
          card: { label: 'Карта', color: 'purple' },
          account: { label: 'Счет', color: 'orange' },
        };
        const item = sourceMap[value] || { label: value, color: 'default' };
        return <Tag color={item.color}>{item.label}</Tag>;
      },
    },
    {
      title: 'Описание',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
      render: (text: string) => text || '—',
    },
    {
      title: 'Дата расхода',
      dataIndex: 'expense_date',
      key: 'expense_date',
      render: (date: string) => (date ? dayjs(date).format('DD.MM.YYYY') : '—'),
    },
    {
      title: 'Действия',
      key: 'actions',
      render: (_: any, record: DealerExpense) => (
        <Space>
          <Button icon={<EditOutlined />} onClick={() => handleEdit(record)} title="Редактировать" />
          <Popconfirm
            title="Удалить расход?"
            onConfirm={() => handleDelete(record.id)}
            okText="Да"
            cancelText="Нет"
          >
            <Button icon={<DeleteOutlined />} danger title="Удалить" />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: '0 0 24px 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Title level={2} style={{ margin: 0 }}>Расходы дилеров</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd} size="large">
          Добавить расход
        </Button>
      </div>

      {/* Statistics Header */}
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={24} sm={12} md={8}>
          <Card size="small">
            <Statistic
              title="Записей найдено"
              value={filteredExpenses.length}
              prefix={<FileTextOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={8}>
          <Card size="small">
            <Statistic
              title="Итоговая сумма расходов"
              value={totalAmount}
              precision={2}
              suffix="TMT"
              valueStyle={{ color: '#cf1322', fontWeight: 'bold' }}
              prefix={<DollarOutlined />}
            />
          </Card>
        </Col>
      </Row>

      {/* Filter Card */}
      <Card
        title={
          <span>
            <FilterOutlined style={{ marginRight: 8 }} /> Фильтры
          </span>
        }
        extra={
          <Button icon={<ClearOutlined />} onClick={handleResetFilters}>
            Сбросить фильтры
          </Button>
        }
        style={{ marginBottom: 16 }}
      >
        <Row gutter={[16, 16]}>
          {/* Dealer filter */}
          {isAdmin && (
            <Col xs={24} sm={12} md={6}>
              <Text type="secondary" style={{ display: 'block', marginBottom: 4 }}>
                Дилер:
              </Text>
              <Select
                showSearch
                style={{ width: '100%' }}
                placeholder="Все дилеры"
                optionFilterProp="children"
                value={selectedDealer}
                onChange={(val) => setSelectedDealer(val)}
              >
                <Option value="all">Все дилеры</Option>
                {dealers.map((d) => (
                  <Option key={d.id} value={d.id}>
                    {d.name}
                  </Option>
                ))}
              </Select>
            </Col>
          )}

          {/* Expense type filter */}
          <Col xs={24} sm={12} md={6}>
            <Text type="secondary" style={{ display: 'block', marginBottom: 4 }}>
              Тип расхода:
            </Text>
            <Select
              showSearch
              style={{ width: '100%' }}
              placeholder="Все типы"
              optionFilterProp="children"
              value={selectedType}
              onChange={(val) => setSelectedType(val)}
            >
              <Option value="all">Все типы</Option>
              {expenseTypes.map((t) => (
                <Option key={t.id} value={t.id}>
                  {t.name}
                </Option>
              ))}
            </Select>
          </Col>

          {/* Source filter */}
          <Col xs={24} sm={12} md={6}>
            <Text type="secondary" style={{ display: 'block', marginBottom: 4 }}>
              Источник оплаты:
            </Text>
            <Select
              style={{ width: '100%' }}
              value={selectedSource}
              onChange={(val) => setSelectedSource(val)}
            >
              <Option value="all">Все источники</Option>
              <Option value="cash">Наличные</Option>
              <Option value="card">Карта</Option>
              <Option value="account">Счет</Option>
            </Select>
          </Col>

          {/* Date range filter */}
          <Col xs={24} sm={12} md={6}>
            <Text type="secondary" style={{ display: 'block', marginBottom: 4 }}>
              Период дат:
            </Text>
            <RangePicker
              style={{ width: '100%' }}
              format="DD.MM.YYYY"
              value={dateRange}
              onChange={(dates) => setDateRange(dates as any)}
            />
          </Col>

          {/* Search text filter */}
          <Col xs={24} sm={12} md={isAdmin ? 24 : 6}>
            <Text type="secondary" style={{ display: 'block', marginBottom: 4 }}>
              Поиск:
            </Text>
            <Input
              placeholder="Поиск по описанию, дилеру или типу..."
              prefix={<SearchOutlined />}
              allowClear
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
            />
          </Col>
        </Row>
      </Card>

      {/* Main Table */}
      <Card bodyStyle={{ padding: 0 }}>
        <Table
          dataSource={filteredExpenses}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 15, showSizeChanger: true }}
        />
      </Card>

      {/* Add / Edit Modal */}
      <Modal
        title={editingExpense ? 'Редактировать расход' : 'Добавить расход'}
        open={modalVisible}
        onOk={handleSubmit}
        onCancel={() => setModalVisible(false)}
        width={600}
      >
        <Form form={form} layout="vertical">
          {isAdmin && (
            <Form.Item
              name="dealer"
              label="Дилер"
              rules={[{ required: true, message: 'Выберите дилера' }]}
            >
              <Select placeholder="Выберите дилера">
                {dealers.map((dealer) => (
                  <Option key={dealer.id} value={dealer.id}>
                    {dealer.name}
                  </Option>
                ))}
              </Select>
            </Form.Item>
          )}

          <Form.Item
            name="expense_type"
            label="Тип расхода"
            rules={[{ required: true, message: 'Выберите тип расхода' }]}
          >
            <Select placeholder="Выберите тип расхода">
              {expenseTypes.map((type) => (
                <Option key={type.id} value={type.id}>
                  {type.name}
                </Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="amount"
            label="Сумма (TMT)"
            rules={[
              { required: true, message: 'Укажите сумму' },
              {
                validator: (_, value) => {
                  if (value !== undefined && value !== null && value !== '' && Number(value) < 0) {
                    return Promise.reject(new Error('Сумма не может быть отрицательной'));
                  }
                  return Promise.resolve();
                },
              },
            ]}
          >
            <Input type="number" min={0} step={0.01} placeholder="Введите сумму" />
          </Form.Item>

          <Form.Item
            name="source"
            label="Источник"
            initialValue="cash"
            rules={[{ required: true, message: 'Выберите источник' }]}
          >
            <Select>
              <Option value="cash">Наличные</Option>
              <Option value="card">Карта</Option>
              <Option value="account">Счет</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="expense_date"
            label="Дата расхода"
            rules={[{ required: true, message: 'Укажите дату' }]}
          >
            <DatePicker style={{ width: '100%' }} format="DD.MM.YYYY" />
          </Form.Item>

          <Form.Item name="description" label="Описание">
            <TextArea rows={3} placeholder="Описание расхода" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default DealerExpenses;
