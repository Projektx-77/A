import React, { useEffect, useState } from 'react';
import { Table, Button, Modal, Form, Input, message, Space, Card, Typography } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined, EyeOutlined } from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

const { Title } = Typography;


interface Dealer {
  id: number;
  name: string;
  city: string;
  phone: string;
  percentage: number;
  role: string;
}

const AdminDealers: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [dealers, setDealers] = useState<Dealer[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingDealer, setEditingDealer] = useState<Dealer | null>(null);
  const [form] = Form.useForm();

  const fetchDealers = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const response = await axios.get('http://127.0.0.1:8000/api/dealers/', { headers });
      setDealers(response.data);
    } catch (error) {
      console.error('Error fetching dealers:', error);
      message.error('Failed to fetch dealers');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDealers();
  }, []);

  const handleAdd = () => {
    setEditingDealer(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (dealer: Dealer) => {
    setEditingDealer(dealer);
    form.setFieldsValue(dealer);
    setModalVisible(true);
  };

  const handleDelete = async (id: number) => {
    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      await axios.delete(`http://127.0.0.1:8000/api/dealers/${id}/`, { headers });
      message.success('Dealer deleted successfully');
      fetchDealers();
    } catch (error) {
      console.error('Error deleting dealer:', error);
      message.error('Failed to delete dealer');
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};

      if (editingDealer) {
        await axios.put(`http://127.0.0.1:8000/api/dealers/${editingDealer.id}/`, values, { headers });
        message.success('Dealer updated successfully');
      } else {
        await axios.post('http://127.0.0.1:8000/api/dealers/', values, { headers });
        message.success('Dealer created successfully');
      }

      setModalVisible(false);
      fetchDealers();
    } catch (error) {
      console.error('Error saving dealer:', error);
      message.error('Failed to save dealer');
    }
  };

  const columns = [
    {
      title: t('admin.dealerName'),
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: t('admin.city'),
      dataIndex: 'city',
      key: 'city',
    },
    {
      title: t('admin.phone'),
      dataIndex: 'phone',
      key: 'phone',
    },
    {
      title: t('admin.percentage'),
      dataIndex: 'percentage',
      key: 'percentage',
    },
    {
      title: t('common.actions'),
      key: 'actions',
      render: (_: any, record: Dealer) => (
        <Space>
          <Button icon={<EyeOutlined />} onClick={() => navigate(`/admin/dealer/${record.id}`)} />
          <Button icon={<EditOutlined />} onClick={() => handleEdit(record)} />
          <Button icon={<DeleteOutlined />} danger onClick={() => handleDelete(record.id)} />
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={2}>{t('admin.dealers')}</Title>
      
      <Card>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd} style={{ marginBottom: 16 }}>
          {t('admin.addDealer')}
        </Button>
        
        <Table
          dataSource={dealers}
          columns={columns}
          rowKey="id"
          loading={loading}
        />
      </Card>

      <Modal
        title={editingDealer ? t('admin.editDealer') : t('admin.addDealer')}
        visible={modalVisible}
        onOk={handleSubmit}
        onCancel={() => setModalVisible(false)}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="name"
            label={t('admin.dealerName')}
            rules={[{ required: true, message: 'Please enter dealer name' }]}
          >
            <Input />
          </Form.Item>
          
          <Form.Item
            name="city"
            label={t('admin.city')}
            rules={[{ required: true, message: 'Please enter city' }]}
          >
            <Input />
          </Form.Item>
          
          <Form.Item
            name="phone"
            label={t('admin.phone')}
            rules={[{ required: true, message: 'Please enter phone' }]}
          >
            <Input />
          </Form.Item>
          
          <Form.Item
            name="percentage"
            label={t('admin.percentage')}
            rules={[{ required: true, message: 'Please enter percentage' }]}
          >
            <Input type="number" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default AdminDealers;
