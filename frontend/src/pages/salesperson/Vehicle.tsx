import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, Input, Space, Tag } from 'antd';
import { SearchOutlined } from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import axios from 'axios';

const { Title } = Typography;

interface VehicleProduct {
  id: number;
  product_name: string;
  units_count: number;
  kg_count: number;
  block_count: number;
  box_count: number;
  vehicle_name: string;
}

const Vehicle: React.FC = () => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [products, setProducts] = useState<VehicleProduct[]>([]);
  const [searchText, setSearchText] = useState('');

  const fetchVehicleProducts = async () => {
    try {
      setLoading(true);
      // TODO: Заменить на реальный API endpoint
      const response = await axios.get('http://127.0.0.1:8000/api/vehicle-products/');
      setProducts(response.data);
    } catch (error) {
      console.error('Error fetching vehicle products:', error);
      // Временные демо данные
      setProducts([
        {
          id: 1,
          product_name: 'Молоко 1л',
          units_count: 50,
          kg_count: 0,
          block_count: 5,
          box_count: 2,
          vehicle_name: 'Грузовик 1'
        },
        {
          id: 2,
          product_name: 'Хлеб белый',
          units_count: 100,
          kg_count: 25,
          block_count: 10,
          box_count: 5,
          vehicle_name: 'Грузовик 1'
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVehicleProducts();
  }, []);

  const columns = [
    {
      title: t('salesperson.productName'),
      dataIndex: 'product_name',
      key: 'product_name',
      filteredValue: [searchText],
      onFilter: (value: any, record: VehicleProduct) =>
        record.product_name.toLowerCase().includes(value.toLowerCase()),
    },
    {
      title: t('salesperson.vehicle'),
      dataIndex: 'vehicle_name',
      key: 'vehicle_name',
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
      <Title level={2}>{t('salesperson.vehicle')}</Title>
      
      <Card style={{ marginBottom: 16 }}>
        <Space>
          <Input
            placeholder={t('salesperson.searchPlaceholder')}
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: 250 }}
          />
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

export default Vehicle;