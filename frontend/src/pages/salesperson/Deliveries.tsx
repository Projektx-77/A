import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, Input, Space, Tag, Button, Modal, Form, Select, message, DatePicker } from 'antd';
import { SearchOutlined, PlusOutlined } from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import axios from 'axios';
import dayjs from 'dayjs';

const { Title } = Typography;
const { Option } = Select;

interface Delivery {
  id: number;
  shop_name: string;
  product_name: string;
  units_count: number;
  kg_count: number;
  block_count: number;
  box_count: number;
  total_price: number | string;
  discount_percentage: number;
  sent_at: string;
  driver_name: string;
}

interface Shop {
  id: number;
  name: string;
  coa_code?: string;
  phone?: string;
}

interface Category {
  id: number;
  name: string;
}

interface Product {
  id: number;
  name: string;
  category?: number;
  price_per_unit?: number | null;
  price_per_kg?: number | null;
  units_in_block?: number | null;
  weight_per_block_kg?: number | null;
  manual_units_per_box?: number | null;
  manual_weight_per_box?: number | null;
  blocks_in_box?: number | null;
  units_per_box?: number | null;
  weight_per_box?: number | null;
}

const SalespersonDeliveries: React.FC = () => {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [deliveries, setDeliveries] = useState<Delivery[]>([]);
  const [searchText, setSearchText] = useState('');
  const [modalVisible, setModalVisible] = useState(false);
  const [shops, setShops] = useState<Shop[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [selectedDate, setSelectedDate] = useState<dayjs.Dayjs>(dayjs());
  const [historyModalVisible, setHistoryModalVisible] = useState(false);
  const [selectedDeliveryHistory, setSelectedDeliveryHistory] = useState<any[]>([]);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);

  const [form] = Form.useForm();
  const selectedCategory = Form.useWatch('category', form);

  const fetchDeliveries = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};
      const dateStr = selectedDate.format('YYYY-MM-DD');
      const response = await axios.get(`http://127.0.0.1:8000/api/shop-deliveries/?date_from=${dateStr}&date_to=${dateStr}`, { headers });
      setDeliveries(response.data);
    } catch (error) {
      console.error('Error fetching deliveries:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchReferenceData = async () => {
    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};

      const [shopsRes, categoriesRes, productsRes] = await Promise.all([
        axios.get('http://127.0.0.1:8000/api/shops/', { headers }),
        axios.get('http://127.0.0.1:8000/api/categories/', { headers }).catch(() => ({ data: [] })),
        axios.get('http://127.0.0.1:8000/api/products/', { headers }),
      ]);

      setShops(shopsRes.data);
      setCategories(categoriesRes.data);
      setProducts(productsRes.data);
    } catch (error) {
      console.error('Error fetching reference data:', error);
    }
  };

  useEffect(() => {
    fetchDeliveries();
    fetchReferenceData();
  }, []);

  useEffect(() => {
    fetchDeliveries();
  }, [selectedDate]);

  const getProductType = (product: Product) => {
    const hasUnitPrice = product.price_per_unit !== null && product.price_per_unit !== undefined && product.price_per_unit > 0;
    const hasKgPrice = product.price_per_kg !== null && product.price_per_kg !== undefined && product.price_per_kg > 0;

    if (hasUnitPrice && hasKgPrice) return 'mixed';
    if (hasUnitPrice) return 'unit';
    if (hasKgPrice) return 'weight';
    return 'unknown';
  };

  const hasBlockSettings = (product: Product) => {
    return (
      (product.units_in_block !== null && product.units_in_block !== undefined && product.units_in_block > 0) ||
      (product.weight_per_block_kg !== null && product.weight_per_block_kg !== undefined && product.weight_per_block_kg > 0)
    );
  };

  const hasBoxSettings = (product: Product) => {
    return (
      (product.manual_units_per_box !== null && product.manual_units_per_box !== undefined && product.manual_units_per_box > 0) ||
      (product.manual_weight_per_box !== null && product.manual_weight_per_box !== undefined && product.manual_weight_per_box > 0) ||
      (hasBlockSettings(product) && product.blocks_in_box !== null && product.blocks_in_box !== undefined && product.blocks_in_box > 0) ||
      (product.units_per_box !== null && product.units_per_box !== undefined && product.units_per_box > 0) ||
      (product.weight_per_box !== null && product.weight_per_box !== undefined && product.weight_per_box > 0)
    );
  };

  const validateBlockSettings = (values: any, product: Product) => {
    const errors: any = {};

    const block_count = values.block_count || 0;
    const box_count = values.box_count || 0;

    if (block_count > 0 && !hasBlockSettings(product)) {
      errors.block_count = `Продукт «${product.name}» не имеет настроек блоков (units_in_block, weight_per_block_kg). Нельзя указывать количество блоков.`;
    }

    if (box_count > 0 && !hasBoxSettings(product)) {
      errors.box_count = `Продукт «${product.name}» не имеет настроек коробок (manual_units_per_box, manual_weight_per_box, blocks_in_box). Нельзя указывать количество коробок.`;
    }

    return errors;
  };

  const validateProductType = (values: any, product: Product) => {
    const errors: any = {};

    const productType = getProductType(product);

    // Проверка: должно быть указано хотя бы одно количество
    const units_count = values.units_count || 0;
    const kg_count = values.kg_count || 0;
    const block_count = values.block_count || 0;
    const box_count = values.box_count || 0;

    if (units_count === 0 && kg_count === 0 && block_count === 0 && box_count === 0) {
      errors.units_count = 'Укажите количество товара (штуки, кг, блоки или коробки)';
      return errors;
    }

    if (productType === 'unit') {
      // Продукт только штучный - нельзя указывать кг
      if (kg_count > 0) {
        errors.kg_count = `Продукт «${product.name}» является штучным (цена за штуку: ${product.price_per_unit}). Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.`;
      }
    } else if (productType === 'weight') {
      // Продукт только весовой - нельзя указывать штуки
      if (units_count > 0) {
        errors.units_count = `Продукт «${product.name}» продаётся по весу (цена за кг: ${product.price_per_kg}). Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.`;
      }
    } else if (productType === 'unknown') {
      // Продукт без цен - разрешаем любые поля
      return errors;
    }

    return errors;
  };

  const handleProductChange = (productId: number) => {
    const product = products.find(p => p.id === productId);
    setSelectedProduct(product || null);
  };

  const handleCreateDelivery = async (values: any) => {
    try {
      // Валидация на клиенте
      const productId = values.product;
      const product = products.find(p => p.id === productId);

      if (product) {
        const typeErrors = validateProductType(values, product);
        const blockErrors = validateBlockSettings(values, product);

        if (Object.keys(typeErrors).length > 0 || Object.keys(blockErrors).length > 0) {
          const allErrors = { ...typeErrors, ...blockErrors };
          Object.keys(allErrors).forEach(field => {
            form.setFields([
              {
                name: field,
                errors: [allErrors[field]],
              },
            ]);
          });
          message.error('Исправьте ошибки в форме');
          return;
        }
      }

      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};

      await axios.post('http://127.0.0.1:8000/api/shop-deliveries/', values, { headers });
      message.success('Поставка успешно создана');
      setModalVisible(false);
      form.resetFields();
      setSelectedProduct(null);
      fetchDeliveries();
    } catch (error: any) {
      console.error('Error creating delivery:', error);

      // Обработка ошибок от сервера
      if (error.response?.data) {
        const serverErrors = error.response.data;
        if (typeof serverErrors === 'object') {
          Object.keys(serverErrors).forEach(field => {
            const errorMessage = Array.isArray(serverErrors[field])
              ? serverErrors[field][0]
              : serverErrors[field];
            form.setFields([
              {
                name: field,
                errors: [errorMessage],
              },
            ]);
          });
          message.error('Исправьте ошибки в форме');
        } else {
          message.error(serverErrors.detail || 'Ошибка при создании поставки');
        }
      } else {
        message.error('Ошибка при создании поставки');
      }
    }
  };

  const handleRowClick = async (record: Delivery) => {
    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : {};

      // Получаем историю по магазину и продукту
      const response = await axios.get(
        `http://127.0.0.1:8000/api/shop-deliveries/?shop=${record.shop_name}&product=${record.product_name}`,
        { headers }
      );

      setSelectedDeliveryHistory(response.data);
      setHistoryModalVisible(true);
    } catch (error) {
      console.error('Error fetching history:', error);
      message.error('Ошибка при загрузке истории');
    }
  };

  const columns = [
    {
      title: t('salesperson.shopName'),
      dataIndex: 'shop_name',
      key: 'shop_name',
    },
    {
      title: 'Продукт',
      dataIndex: 'product_name',
      key: 'product_name',
    },
    {
      title: 'Шт',
      dataIndex: 'units_count',
      key: 'units_count',
      render: (count: number) => count > 0 ? <Tag color="blue">{count}</Tag> : '-',
    },
    {
      title: 'Кг',
      dataIndex: 'kg_count',
      key: 'kg_count',
      render: (count: number) => count > 0 ? <Tag color="green">{count} кг</Tag> : '-',
    },
    {
      title: 'Блоки',
      dataIndex: 'block_count',
      key: 'block_count',
      render: (count: number) => count > 0 ? <Tag color="orange">{count}</Tag> : '-',
    },
    {
      title: 'Коробки',
      dataIndex: 'box_count',
      key: 'box_count',
      render: (count: number) => count > 0 ? <Tag color="purple">{count}</Tag> : '-',
    },
    {
      title: 'Сумма',
      dataIndex: 'total_price',
      key: 'total_price',
      render: (price: any) => `${price} TMT`,
    },
    {
      title: 'Скидка',
      dataIndex: 'discount_percentage',
      key: 'discount_percentage',
      render: (discount: number) => `${discount}%`,
    },
    {
      title: 'Дата',
      dataIndex: 'sent_at',
      key: 'sent_at',
    },
    {
      title: 'Водитель',
      dataIndex: 'driver_name',
      key: 'driver_name',
    },
  ];

  const filteredProducts = selectedCategory
    ? products.filter(p => p.category === selectedCategory)
    : products;

  return (
    <div>
      <Title level={2}>{t('salesperson.deliveries')}</Title>

      <Card style={{ marginBottom: 16 }}>
        <Space>
          <DatePicker
            value={selectedDate}
            onChange={(date) => setSelectedDate(date || dayjs())}
            format="YYYY-MM-DD"
            allowClear={false}
          />
          <Input
            placeholder={t('salesperson.searchPlaceholder')}
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: 250 }}
          />
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setModalVisible(true)}
          >
            Добавить поставку
          </Button>
        </Space>
      </Card>

      <Card>
        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={deliveries.filter(d =>
              d.shop_name.toLowerCase().includes(searchText.toLowerCase()) ||
              d.product_name.toLowerCase().includes(searchText.toLowerCase())
            )}
            rowKey="id"
            onRow={(record) => ({
              onClick: () => handleRowClick(record),
              style: { cursor: 'pointer' }
            })}
            pagination={{
              pageSize: 10,
              showSizeChanger: true,
              showTotal: (total) => `${t('salesperson.total')}: ${total}`,
            }}
          />
        </Spin>
      </Card>

      <Modal
        title="Новая поставка"
        open={modalVisible}
        onCancel={() => {
          setModalVisible(false);
          form.resetFields();
          setSelectedProduct(null);
        }}
        footer={null}
        width={700}
      >
        <Form form={form} layout="vertical" onFinish={handleCreateDelivery}>
          <Form.Item
            name="shop"
            label="Магазин (Поиск по коду, имени, тел)"
            rules={[{ required: true, message: 'Выберите магазин' }]}
          >
            <Select
              showSearch
              placeholder="Выберите или найдите магазин"
              optionFilterProp="children"
              filterOption={(input, option: any) =>
                String(option?.children || '').toLowerCase().includes(input.toLowerCase())
              }
            >
              {shops.map(shop => {
                const label = `${shop.name} ${shop.coa_code ? `[Код: ${shop.coa_code}]` : ''} ${shop.phone ? `[Тел: ${shop.phone}]` : ''}`;
                return (
                  <Option key={shop.id} value={shop.id}>{label}</Option>
                );
              })}
            </Select>
          </Form.Item>

          <Form.Item name="category" label="Категория товаров">
            <Select placeholder="Все категории" allowClear onChange={() => {
              form.setFieldValue('product', undefined);
              setSelectedProduct(null);
            }}>
              {categories.map(c => (
                <Option key={c.id} value={c.id}>{c.name}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="product"
            label="Продукт"
            rules={[{ required: true, message: 'Выберите продукт' }]}
          >
            <Select
              showSearch
              placeholder={selectedCategory && filteredProducts.length === 0 ? "Нет продуктов в категории" : "Выберите продукт"}
              optionFilterProp="children"
              filterOption={(input, option: any) =>
                String(option?.children || '').toLowerCase().includes(input.toLowerCase())
              }
              onChange={handleProductChange}
            >
              {filteredProducts.map(product => (
                <Option key={product.id} value={product.id}>{product.name}</Option>
              ))}
            </Select>
          </Form.Item>

          {selectedProduct && (
            <div style={{ marginBottom: 16, padding: 8, background: '#f0f2f5', borderRadius: 4 }}>
              <div style={{ fontSize: 12, color: '#666' }}>
                {selectedProduct.price_per_unit && 'Цена за штуку: ' + selectedProduct.price_per_unit + ' TMT'}
                {selectedProduct.price_per_unit && selectedProduct.price_per_kg && ' | '}
                {selectedProduct.price_per_kg && 'Цена за кг: ' + selectedProduct.price_per_kg + ' TMT'}
              </div>
              <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
                {getProductType(selectedProduct) === 'unit' && 'Этот продукт только штучный'}
                {getProductType(selectedProduct) === 'weight' && 'Этот продукт только весовой'}
                {getProductType(selectedProduct) === 'mixed' && 'Этот продукт штучный и весовой'}
                {getProductType(selectedProduct) === 'unknown' && 'У продукта не указаны цены'}
              </div>
            </div>
          )}

          <Form.Item name="units_count" label="Штуки">
            <Input type="number" min={0} />
          </Form.Item>

          <Form.Item name="kg_count" label="Килограммы">
            <Input type="number" min={0} step={0.01} />
          </Form.Item>

          <Form.Item name="block_count" label="Блоки">
            <Input type="number" min={0} />
          </Form.Item>

          <Form.Item name="box_count" label="Коробки">
            <Input type="number" min={0} />
          </Form.Item>

          <Form.Item name="discount_percentage" label="Скидка (%)">
            <Input type="number" min={0} max={100} defaultValue={7} />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                Создать
              </Button>
              <Button onClick={() => {
                setModalVisible(false);
                form.resetFields();
                setSelectedProduct(null);
              }}>
                Отмена
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="История доставок"
        open={historyModalVisible}
        onCancel={() => setHistoryModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setHistoryModalVisible(false)}>
            Закрыть
          </Button>
        ]}
        width={800}
      >
        <Table
          dataSource={selectedDeliveryHistory}
          rowKey="id"
          pagination={{ pageSize: 5 }}
          columns={[
            { title: 'Дата', dataIndex: 'sent_at', key: 'sent_at' },
            { title: 'Магазин', dataIndex: 'shop_name', key: 'shop_name' },
            { title: 'Продукт', dataIndex: 'product_name', key: 'product_name' },
            { title: 'Шт', dataIndex: 'units_count', key: 'units_count' },
            { title: 'Кг', dataIndex: 'kg_count', key: 'kg_count' },
            { title: 'Сумма', dataIndex: 'total_price', key: 'total_price' },
          ]}
        />
      </Modal>
    </div>
  );
};

export default SalespersonDeliveries;
