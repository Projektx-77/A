import React, { useEffect, useState } from 'react';
import { Card, Row, Col, Statistic, Typography, Button, Table, Spin, Tabs } from 'antd';
import { ArrowLeftOutlined, ShopOutlined, CarOutlined, HomeOutlined, DollarOutlined, BankOutlined } from '@ant-design/icons';
import { useNavigate, useParams } from 'react-router-dom';
import api from '../../api/client';

const { Title, Text } = Typography;
const { TabPane } = Tabs;

const DealerDetail: React.FC = () => {
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const [loading, setLoading] = useState(true);
  const [dealerData, setDealerData] = useState<any>(null);

  const fetchDealerData = async () => {
    try {
      setLoading(true);
      const dealerRes = await api.get(`/dealers/${id}/`);
      setDealerData(dealerRes.data);
    } catch (e) {
      console.error('Error fetching dealer data:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDealerData();
  }, [id]);

  if (loading) return <Spin size="large" />;

  return (
    <div>
      <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/admin/dealers')} style={{ marginBottom: 16 }}>
        Назад к дилерам
      </Button>
      
      <Title level={2}>{dealerData?.name}</Title>
      <Text type="secondary">Город: {dealerData?.city} | Телефон: {dealerData?.phone}</Text>

      <Tabs defaultActiveKey="overview" style={{ marginTop: 24 }}>
        <TabPane tab="Обзор" key="overview">
          <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
            <Col xs={12} md={6}>
              <Card>
                <Statistic title="Наличные" value={dealerData?.cash_amount || 0} prefix={<DollarOutlined />} precision={2} />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card>
                <Statistic title="Счета" value={dealerData?.bank_amount || 0} precision={2} prefix={<BankOutlined />} />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card>
                <Statistic title="Остатки магазинов" value={dealerData?.shop_stock_total || 0} prefix={<ShopOutlined />} precision={2} />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card>
                <Statistic title="Остатки на складе" value={dealerData?.warehouse_stock_total || 0} prefix={<HomeOutlined />} precision={2} />
              </Card>
            </Col>
          </Row>
          
          <Row gutter={[16, 16]}>
            <Col xs={12} md={6}>
              <Card>
                <Statistic title="Остатки в машинах" value={dealerData?.vehicle_stock_total || 0} prefix={<CarOutlined />} precision={2} />
              </Card>
            </Col>
          </Row>
        </TabPane>
        
        <TabPane tab="Торговые" key="salespeople">
          <Card>
            <Table
              rowKey="id"
              dataSource={dealerData?.salespeople || []}
              pagination={false}
              columns={[
                { title: 'Имя', dataIndex: 'name' },
                { title: 'Магазины', dataIndex: 'shops_count' },
                { title: 'Доставки', dataIndex: 'today_deliveries_count' },
              ]}
            />
          </Card>
        </TabPane>
        
        <TabPane tab="Магазины" key="shops">
          <Card>
            <Table
              rowKey="id"
              dataSource={dealerData?.shops || []}
              pagination={{ pageSize: 10 }}
              columns={[
                { title: 'Название', dataIndex: 'name' },
                { title: 'Код', dataIndex: 'coa_code' },
                { title: 'Телефон', dataIndex: 'phone' },
                { title: 'Торговый', dataIndex: 'salesperson_name' },
              ]}
            />
          </Card>
        </TabPane>
      </Tabs>
    </div>
  );
};

export default DealerDetail;
