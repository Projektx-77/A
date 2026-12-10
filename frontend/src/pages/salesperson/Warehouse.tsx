import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, Input, Select, Space, Tag } from 'antd';
import { SearchOutlined } from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import axios from 'axios';

const { Title } = Typography;
const { Option } = Select;

interface WarehouseProduct {
  id: number;
  product_name: string;
  units_count: number;
  kg_count: number;
  block_count: number;
  box_count: number;
  category: string;
}

const Warehouse: React.FC = () => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [products, setProducts] = useState<WarehouseProduct[]>([]);
  const [searchText, setSearchText] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string>('all');

  const fetchWarehouseProducts = async () => {
    try {
      setLoading(true);
      // TODO: Заменить на реальный API endpoint
      const response = await axios.get('http://127.0.0.1:8000/api/warehouse-products/');
      setProducts(response.data);
    } catch (error) {
      console.error('Error fetching warehouse products:', error);
      // Временные демо данные
      setProducts([
        {
          id: 1,
          product_name: 'Молоко 1л',
          units_count: 100,
          kg_count: 0,
          block_count: 10,
          box_count: 5,
          category: 'Молочные продукты'
        },
        {
          id: 2,
          product_name: 'Хлеб белый',
          units_count: 200,
          kg_count: 50,
          block_count: 20,
          box_count: 10,
          category: 'Выпечка'
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchWarehouseProducts();
  }, []);

  const columns = [
    {
      title: t('salesperson.productName'),
      dataIndex: 'product_name',
      key: 'product_name',
      filteredValue: [searchText],
      onFilter: (value: any, record: WarehouseProduct) =>
        record.product_name.toLowerCase().includes(value.toLowerCase()),
    },
    {
      title: t('salesperson.category'),
      dataIndex: 'category',
      key: 'category',
      filters: [
        { text: 'Молочные продукты', value: 'Молочные продукты' },
        { text: 'Выпечка', value: 'Выпечка' },
      ],
      filteredValue: selectedCategory === 'all' ? null : [selectedCategory],
    },
    {
      title: t('salesperson.units'),
      dataIndex: 'units_count',
      key: 'units_count',
      render: (count: number) => <Tag color="blue">{count}</Tag>,
    },
    {
      title: t('salesperson.kg'),
      dataIndex: 'kg_count',
      key: 'kg_count',
      render: (count: number) => <Tag color="green">{count} кг</Tag>,
    },
    {
      title: t('salesperson.blocks'),
      dataIndex: 'block_count',
      key: 'block_count',
      render: (count: number) => <Tag color="orange">{count}</Tag>,
    },
    {
      title: t('salesperson.boxes'),
      dataIndex: 'box_count',
      key: 'box_count',
      render: (count: number) => <Tag color="purple">{count}</Tag>,
    },
  ];

  return (
    <div>
      <Title level={2}>{t('salesperson.warehouse')}</Title>
      
      <Card style={{ marginBottom: 16 }}>
        <Space>
          <Input
            placeholder={t('salesperson.searchPlaceholder')}
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: 250 }}
          />
          <Select
            defaultValue="all"
            style={{ width: 200 }}
            onChange={setSelectedCategory}
          >
            <Option value="all">{t('salesperson.allCategories')}</Option>
            <Option value="Молочные продукты">{t('salesperson.dairy')}</Option>
            <Option value="Выпечка">{t('salesperson.bakery')}</Option>
          </Select>
        </Space>
      </Card>

      <Card>
        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={products}
            rowKey="id"
            pagination={{
              pageSize: 10,
              showSizeChanger: true,
              showTotal: (total) => `${t('salesperson.total')}: ${total}`,
            }}
          />
        </Spin>
      </Card>
    </div>
  );
};

export default Warehouse;