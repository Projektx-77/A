import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, Input, Space, Tag, Button, Modal } from 'antd';
import { SearchOutlined, EyeOutlined } from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import axios from 'axios';

const { Title } = Typography;

interface Shop {
  id: number;
  name: string;
  address: string;
  phone: string;
  coa_code: string;
  dealer_name: string;
  salesperson_name: string;
  total_debt: number | string;
}

const SalespersonShops: React.FC = () => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [shops, setShops] = useState<Shop[]>([]);
  const [searchText, setSearchText] = useState('');
  const [modalVisible, setModalVisible] = useState(false);
  const [selectedShop, setSelectedShop] = useState<Shop | null>(null);
  const [shopStock, setShopStock] = useState<any[]>([]);
  const [stockLoading, setStockLoading] = useState(false);

  const fetchShops = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const response = await axios.get('http://127.0.0.1:8000/api/shops/', { headers });
      setShops(response.data);
    } catch (error) {
      console.error('Error fetching shops:', error);
      // Временные демо данные
      setShops([
        {
          id: 1,
          name: 'Магазин №1',
          address: 'ул. Абыкова, 12',
          phone: '12345678',
          coa_code: 'M-00001',
          dealer_name: 'Дилер 1',
          salesperson_name: 'Торг 1',
          total_debt: '125 000.00'
        },
        {
          id: 2,
          name: 'Магазин №2',
          address: 'ул. Барысова, 15',
          phone: '87654321',
          coa_code: 'M-00002',
          dealer_name: 'Дилер 1',
          salesperson_name: 'Торг 1',
          total_debt: '85 500.00'
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchShops();
  }, []);

  const showStock = async (shop: Shop) => {
    setSelectedShop(shop);
    setStockLoading(true);
    setModalVisible(true);

    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      // TODO: заменить на реальный API endpoint для получения остатков магазина
      const response = await axios.get(`http://127.0.0.1:8000/api/shops/${shop.id}/stock/`, { headers });
      setShopStock(response.data);
    } catch (error) {
      console.error('Error fetching shop stock:', error);
      setShopStock([]);
    } finally {
      setStockLoading(false);
    }
  };

  const columns = [
    {
      title: t('salesperson.shopName'),
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: t('salesperson.address'),
      dataIndex: 'address',
      key: 'address',
    },
    {
      title: 'Телефон',
      dataIndex: 'phone',
      key: 'phone',
    },
    {
      title: 'Код',
      dataIndex: 'coa_code',
      key: 'coa_code',
    },
    {
      title: t('salesperson.dealer'),
      dataIndex: 'dealer_name',
      key: 'dealer_name',
    },
    {
      title: 'Долг',
      dataIndex: 'total_debt',
      key: 'total_debt',
      render: (amount: any) => (
        <Tag color={typeof amount === 'number' && amount > 0 ? 'red' : 'green'}>
          {amount}
        </Tag>
      ),
    },
    {
      title: 'Действия',
      key: 'actions',
      render: (_: any, record: Shop) => (
        <Space>
          <Button
            icon={<EyeOutlined />}
            size="small"
            onClick={() => showStock(record)}
          >
            Остатки
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={2}>{t('salesperson.shops')}</Title>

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
            dataSource={shops.filter(shop =>
              shop.name.toLowerCase().includes(searchText.toLowerCase()) ||
              shop.address.toLowerCase().includes(searchText.toLowerCase())
            )}
            rowKey="id"
            pagination={{
              pageSize: 10,
              showSizeChanger: true,
              showTotal: (total) => `${t('salesperson.total')}: ${total}`,
            }}
          />
        </Spin>
      </Card>

      <Modal
        title={`Остатки товара: ${selectedShop?.name}`}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
        width={800}
      >
        <Spin spinning={stockLoading}>
          <Table
            dataSource={shopStock}
            columns={[
              { title: 'Продукт', dataIndex: 'product_name', key: 'product_name' },
              { title: 'Шт', dataIndex: 'units_count', key: 'units_count' },
              { title: 'Кг', dataIndex: 'kg_count', key: 'kg_count' },
              { title: 'Блоки', dataIndex: 'block_count', key: 'block_count' },
              { title: 'Коробки', dataIndex: 'box_count', key: 'box_count' },
            ]}
            rowKey="id"
            pagination={false}
          />
        </Spin>
      </Modal>
    </div>
  );
};

export default SalespersonShops;