import React, { useEffect, useState } from 'react';
import {
  Table, Tag, Button, Space, Card, Typography,
  Modal, Form, Input, Select, message, Popconfirm, Avatar,
} from 'antd';
import {
  ReloadOutlined, UserAddOutlined, DeleteOutlined,
  EditOutlined, TeamOutlined,
} from '@ant-design/icons';
import api, { unwrapList } from '../../api/client';
import { useAuth } from '../../contexts/AuthContext';

const { Title } = Typography;
const { Option } = Select;

const ROLE_COLORS: Record<string, string> = {
  admin: 'red',
  dealer: 'blue',
  salesperson: 'green',
};

const ROLE_LABELS: Record<string, string> = {
  admin: 'Админ',
  dealer: 'Дилер',
  salesperson: 'Торговый',
};

const Users: React.FC = () => {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingRecord, setEditingRecord] = useState<any>(null);
  const [form] = Form.useForm();

  const isAdmin = user?.role === 'admin';

  const fetchUsers = async () => {
    try {
      setLoading(true);
      const res = await api.get('/users/');
      const list = unwrapList(res.data);
      setData(list);
      const count = Array.isArray(res.data) ? res.data.length : res.data?.count ?? list.length;
      setTotal(count);
    } catch (e) {
      message.error('Ошибка загрузки пользователей');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchUsers(); }, [page, pageSize]);

  const handleCreate = () => {
    setEditingRecord(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (record: any) => {
    setEditingRecord(record);
    form.setFieldsValue({
      username: record.username,
      email: record.email,
      first_name: record.first_name,
      last_name: record.last_name,
      is_staff: record.is_staff,
      is_active: record.is_active,
      role: record.role,
    });
    setModalVisible(true);
  };

  const handleSubmit = async (values: any) => {
    try {
      if (editingRecord) {
        await api.patch(`/users/${editingRecord.id}/`, values);
        message.success('Пользователь обновлён');
      } else {
        // When creating a user with role, also set password and create security
        await api.post('/users/', values);
        message.success('Пользователь создан');
      }
      setModalVisible(false);
      form.resetFields();
      setEditingRecord(null);
      fetchUsers();
    } catch (e: any) {
      const detail = e?.response?.data;
      if (typeof detail === 'object') {
        Object.entries(detail).forEach(([key, errors]: [string, any]) => {
          if (Array.isArray(errors)) {
            message.error(`${key}: ${errors.join(', ')}`);
          } else {
            message.error(`${key}: ${errors}`);
          }
        });
      } else {
        message.error('Ошибка сохранения');
      }
    }
  };

  const handleDelete = async (record: any) => {
    try {
      await api.delete(`/users/${record.id}/`);
      message.success('Пользователь удалён');
      fetchUsers();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || 'Ошибка удаления');
    }
  };

  const columns = [
    {
      title: 'Пользователь',
      key: 'user',
      width: 200,
      render: (_: any, r: any) => (
        <Space>
          <Avatar icon={<UserAddOutlined />} size="small" />
          <span>{r.username}</span>
        </Space>
      ),
    },
    { title: 'Email', dataIndex: 'email', width: 180 },
    { title: 'Имя', dataIndex: 'first_name', width: 120 },
    { title: 'Фамилия', dataIndex: 'last_name', width: 120 },
    {
      title: 'Роль',
      dataIndex: 'role',
      width: 120,
      render: (v: string) => (
        <Tag color={ROLE_COLORS[v] || 'default'}>
          {ROLE_LABELS[v] || v}
        </Tag>
      ),
    },
    {
      title: 'Активен',
      dataIndex: 'is_active',
      width: 80,
      render: (v: boolean) => <Tag color={v ? 'success' : 'default'}>{v ? 'Да' : 'Нет'}</Tag>,
    },
    {
      title: 'Действия',
      width: 150,
      render: (_: any, record: any) => (
        <Space size={4}>
          <Button size="small" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
            Редакт
          </Button>
          {isAdmin && (
            <Popconfirm title="Удалить пользователя?" onConfirm={() => handleDelete(record)}>
              <Button size="small" danger icon={<DeleteOutlined />}>Удалить</Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <Title level={4} style={{ marginBottom: 16 }}>
        <Space>
          <TeamOutlined />
          Управление пользователями
        </Space>
      </Title>

      <Card size="small" style={{ marginBottom: 16 }}>
        <Space>
          <Button type="primary" icon={<UserAddOutlined />} onClick={handleCreate}>
            Новый пользователь
          </Button>
          <Button icon={<ReloadOutlined />} onClick={fetchUsers}>
            Обновить
          </Button>
        </Space>
      </Card>

      <Table
        rowKey="id"
        dataSource={data}
        columns={columns}
        loading={loading}
        pagination={{
          current: page,
          pageSize,
          total,
          showSizeChanger: true,
          pageSizeOptions: ['20', '50', '100'],
          onChange: (p, ps) => { setPage(p); setPageSize(ps); },
        }}
        scroll={{ x: 900 }}
        size="small"
      />

      {/* Create/Edit Modal */}
      <Modal
        title={editingRecord ? 'Редактирование пользователя' : 'Новый пользователь'}
        open={modalVisible}
        onCancel={() => { setModalVisible(false); setEditingRecord(null); form.resetFields(); }}
        footer={null}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
          initialValues={{ is_active: true, role: 'salesperson' }}
        >
          <Form.Item name="username" label="Логин" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="email" label="Email">
            <Input />
          </Form.Item>
          <Form.Item name="first_name" label="Имя">
            <Input />
          </Form.Item>
          <Form.Item name="last_name" label="Фамилия">
            <Input />
          </Form.Item>
          {!editingRecord && (
            <Form.Item name="password" label="Пароль" rules={[{ required: true, min: 4 }]}>
              <Input.Password />
            </Form.Item>
          )}
          <Form.Item name="role" label="Роль" rules={[{ required: true }]}>
            <Select placeholder="Выберите роль">
              <Option value="admin">Админ — полный доступ</Option>
              <Option value="dealer">Дилер — только своё диллерство</Option>
              <Option value="salesperson">Торговый — склад, машина, магазины</Option>
            </Select>
          </Form.Item>
          <Form.Item name="is_staff" valuePropName="checked" label="Доступ к админке">
            <Select>
              <Option value={true}>Да</Option>
              <Option value={false}>Нет</Option>
            </Select>
          </Form.Item>
          <Form.Item name="is_active" valuePropName="checked" label="Активен">
            <Select>
              <Option value={true}>Да</Option>
              <Option value={false}>Нет</Option>
            </Select>
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                {editingRecord ? 'Сохранить' : 'Создать'}
              </Button>
              <Button onClick={() => { setModalVisible(false); form.resetFields(); }}>
                Отмена
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Users;