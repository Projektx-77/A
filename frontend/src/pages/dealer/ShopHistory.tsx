import React, { useState } from 'react';
import { Card, Table, Typography, Button } from 'antd';
import { EyeOutlined } from '@ant-design/icons';
import StoreHistory from '../../components/StoreHistory';
import api from '../../api/client';
import { unwrapList } from '../../api/client';

const { Title } = Typography;

const ShopHistoryPage: React.FC = () => {
  const [shops, setShops] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedShop, setSelectedShop] = useState<any | null>(null);
  const [historyVisible, setHistoryVisible] = useState(false);

  const fetchShops = async () => {
    try {
      setLoading(true);
      const res = await api.get('/shops/');
      setShops(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching shops:', error);
    } finally {
      setLoading(false);
    }
  };

  React.useEffect(() => {
    fetchShops();
  }, []);

  const handleViewHistory = (shop: any) => {
    setSelectedShop(shop);
    setHistoryVisible(true);
  };

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Название', dataIndex: 'name' },
    { title: 'Код', dataIndex: 'coa_code' },
    { title: 'Телефон', dataIndex: 'phone' },
    { title: 'Адрес', dataIndex: 'location' },
    { title: 'Торговый', dataIndex: 'salesperson_name' },
    {
      title: 'Действия',
      key: 'actions',
      render: (_: any, record: any) => (
        <Button
          type="primary"
          size="small"
          icon={<EyeOutlined />}
          onClick={() => handleViewHistory(record)}
        >
          История
        </Button>
      ),
    },
  ];

  return (
    <div>
      <Title level={2}>История магазинов</Title>
      <Card>
        <Table
          rowKey="id"
          loading={loading}
          dataSource={shops}
          columns={columns}
          pagination={{ pageSize: 10 }}
        />
      </Card>
      <StoreHistory
        visible={historyVisible}
        onClose={() => {
          setHistoryVisible(false);
          setSelectedShop(null);
        }}
        shop={selectedShop}
      />
    </div>
  );
};

export default ShopHistoryPage;