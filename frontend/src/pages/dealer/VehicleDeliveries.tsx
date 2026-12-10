import React, { useState, useEffect } from 'react';
import { Card, Table, Typography, Spin, Button, Modal, Form, Input, Select, message, Space, Statistic, Row, Col, DatePicker } from 'antd';
import { PlusOutlined, ReloadOutlined, CarOutlined, FilterOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';
import api, { unwrapList } from '../../api/client';

const { Title } = Typography;
const { Option } = Select;
const { RangePicker } = DatePicker;

interface VehicleDelivery {
  id: number;
  dealer_name: string;
  warehouse_name: string;
  category_name: string;
  product_name: string;
  salesperson_name: string;
  vehicle_name: string;
  vehicle_license_plate: string;
  units_count: number;
  kg_count: number;
  block_count: number;
  box_count: number;
  total_price: number;
  sent_at: string;
  date_sent: string;
}

interface Warehouse {
  id: number;
  location: string;
}

interface Category {
  id: number;
  name: string;
}

interface Product {
  id: number;
  name: string;
  category: number;
  price_per_unit: number | null;
  price_per_kg: number | null;
  units_in_block: number | null;
  weight_per_block_kg: number | null;
  manual_units_per_box: number | null;
  manual_weight_per_box: number | null;
  blocks_in_box: number | null;
  units_per_box: number | null;
}

interface Vehicle {
  id: number;
  name: string;
  license_plate: string;
  driver: number;
}

interface Driver {
  id: number;
  name: string;
  salesperson: number;
}

const DealerVehicleDeliveries: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [deliveries, setDeliveries] = useState<VehicleDelivery[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [drivers, setDrivers] = useState<Driver[]>([]);
  const [salespeople, setSalespeople] = useState<any[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);

  // Filters
  const [filters, setFilters] = useState({
    warehouse: null as number | null,
    product: null as number | null,
    vehicle: null as number | 'all' | null,
    salesperson: null as number | 'all' | null,
    driver: null as number | 'all' | null,
    dateRange: [dayjs().startOf('day'), dayjs().endOf('day')] as [dayjs.Dayjs, dayjs.Dayjs] | null,
    search: '',
  });

  const fetchDeliveries = async () => {
    try {
      setLoading(true);
      const params: any = {};

      if (filters.warehouse) params.warehouse = filters.warehouse;
      if (filters.product) params.product = filters.product;
      if (filters.vehicle) params.vehicle = filters.vehicle;
      if (filters.salesperson) params.salesperson = filters.salesperson;
      if (filters.driver) params.driver = filters.driver;
      if (filters.dateRange) {
        params.date_from = filters.dateRange[0].format('YYYY-MM-DD');
        params.date_to = filters.dateRange[1].format('YYYY-MM-DD');
      }
      if (filters.search) params.search = filters.search;

      const res = await api.get('/vehicle-deliveries/', { params });
      const list = unwrapList(res.data);
      setDeliveries(list);
    } catch (error: any) {
      console.error('Error fetching vehicle deliveries:', error);
      console.error('Error response:', error?.response?.data);
      const errorMsg = error?.response?.data?.detail || error?.response?.data?.non_field_errors?.[0] || Object.values(error?.response?.data || {}).join(', ') || 'Ошибка при загрузке отправок';
      message.error(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  const fetchWarehouses = async () => {
    try {
      const res = await api.get('/warehouses/');
      setWarehouses(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching warehouses:', error);
    }
  };

  const fetchCategories = async () => {
    try {
      const res = await api.get('/categories/');
      setCategories(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching categories:', error);
    }
  };

  const fetchProducts = async (categoryId: number) => {
    try {
      const res = await api.get(`/products/?category=${categoryId}`);
      setProducts(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching products:', error);
    }
  };

  const fetchAllProducts = async () => {
    try {
      const res = await api.get('/products/');
      setProducts(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching all products:', error);
    }
  };

  const fetchVehicles = async () => {
    try {
      const res = await api.get('/vehicles/');
      setVehicles(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching vehicles:', error);
    }
  };

  const fetchDrivers = async () => {
    try {
      const res = await api.get('/drivers/');
      setDrivers(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching drivers:', error);
    }
  };

  const fetchSalespeople = async () => {
    try {
      const res = await api.get('/salespeople/');
      setSalespeople(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching salespeople:', error);
    }
  };

  useEffect(() => {
    fetchDeliveries();
    fetchWarehouses();
    fetchCategories();
    fetchVehicles();
    fetchAllProducts();
    fetchDrivers();
    fetchSalespeople();
  }, [filters]);

  // Добавляем защитный рендеринг при ошибках
  if (loading && deliveries.length === 0) {
    return (
      <div style={{ padding: '50px', textAlign: 'center' }}>
        <Spin size="large" />
        <p style={{ marginTop: '20px' }}>Загрузка данных...</p>
      </div>
    );
  }

  const handleProductChange = async (productId: number) => {
    try {
      const res = await api.get(`/products/${productId}/`);
      setSelectedProduct(res.data);
    } catch (error) {
      console.error('Error fetching product details:', error);
    }
  };

  // Определяет тип продукта: 'unit', 'weight', 'mixed', 'unknown'
  const getProductType = (product: any): string => {
    if (!product) return 'unknown';
    const hasUnitPrice = product.price_per_unit !== null && product.price_per_unit > 0;
    const hasKgPrice = product.price_per_kg !== null && product.price_per_kg > 0;
    if (hasUnitPrice && hasKgPrice) return 'mixed';
    if (hasUnitPrice) return 'unit';
    if (hasKgPrice) return 'weight';
    return 'unknown';
  };

  const hasBlockSettings = (product: any): boolean => {
    if (!product) return false;
    return (product.units_in_block !== null && product.units_in_block > 0) ||
           (product.weight_per_block_kg !== null && product.weight_per_block_kg > 0);
  };

  const hasBoxSettings = (product: any): boolean => {
    if (!product) return false;
    return (product.manual_units_per_box !== null && product.manual_units_per_box > 0) ||
           (product.manual_weight_per_box !== null && product.manual_weight_per_box > 0) ||
           (hasBlockSettings(product) && product.blocks_in_box !== null && product.blocks_in_box > 0) ||
           (product.units_per_box !== null && product.units_per_box > 0);
  };

  const handleSalespersonChange = (salespersonId: number | null) => {
    // If "All" or null is selected, clear driver
    if (!salespersonId) {
      form.setFieldValue('driver', null);
      return;
    }
    
    // Find the driver associated with this salesperson
    const associatedDriver = drivers.find(d => d.salesperson === salespersonId);
    if (associatedDriver) {
      form.setFieldValue('driver', associatedDriver.id);
    } else {
      form.setFieldValue('driver', null);
    }
  };

  const handleSubmit = async (values: any) => {
    try {
      setSubmitting(true);

      console.log('Submitting values:', values);

      const units_count = parseFloat(values.units_count) || 0;
      const kg_count = parseFloat(values.kg_count) || 0;
      const block_count = parseFloat(values.block_count) || 0;
      const box_count = parseFloat(values.box_count) || 0;

      if (units_count === 0 && kg_count === 0 && block_count === 0 && box_count === 0) {
        message.error('Укажите количество товара (штук, кг, блоков или коробок)');
        return;
      }

      if (selectedProduct) {
        const productType = getProductType(selectedProduct);

        if (productType === 'unit') {
          if (kg_count > 0) {
            message.error(`Продукт «${selectedProduct.name}» является штучным. Нельзя указывать количество в кг.`);
            return;
          }
        } else if (productType === 'weight') {
          if (units_count > 0) {
            message.error(`Продукт «${selectedProduct.name}» продаётся по весу. Нельзя указывать количество в штуках.`);
            return;
          }
        }

        // Проверка блоков/коробок
        if (productType === 'unit' && !hasBlockSettings(selectedProduct) && block_count > 0) {
          message.error(`У продукта «${selectedProduct.name}» не настроены блоки.`);
          return;
        }
        if (productType === 'unit' && !hasBoxSettings(selectedProduct) && box_count > 0) {
          message.error(`У продукта «${selectedProduct.name}» не настроены коробки.`);
          return;
        }
        if (productType === 'weight' && !hasBlockSettings(selectedProduct) && block_count > 0) {
          message.error(`У продукта «${selectedProduct.name}» не настроены блоки.`);
          return;
        }
        if (productType === 'weight' && !hasBoxSettings(selectedProduct) && box_count > 0) {
          message.error(`У продукта «${selectedProduct.name}» не настроены коробки.`);
          return;
        }
      }

      const { driver, ...submitData } = values;

      console.log('Final submit data:', submitData);

      const response = await api.post('/vehicle-deliveries/', submitData);
      console.log('Response:', response);
      message.success('Товар успешно отправлен на машину');
      setModalOpen(false);
      form.resetFields();
      setSelectedProduct(null);

      setFilters({
        warehouse: null,
        product: null,
        vehicle: null,
        salesperson: null,
        driver: null,
        dateRange: null,
        search: '',
      });

      await fetchDeliveries();
    } catch (error: any) {
      console.error('Error submitting:', error);
      console.error('Error response:', error?.response?.data);
      const errorMsg = error?.response?.data?.detail || error?.response?.data?.non_field_errors?.[0] || Object.values(error?.response?.data || {}).join(', ') || 'Ошибка при отправке товара';
      message.error(errorMsg);
    } finally {
      setSubmitting(false);
    }
  };

  const columns = [
    {
      title: 'Продукт',
      dataIndex: 'product_name',
      key: 'product_name',
    },
    {
      title: 'Торговый',
      dataIndex: 'salesperson_name',
      key: 'salesperson_name',
      filterDropdown: ({ setSelectedKeys, selectedKeys, confirm, clearFilters }: any) => (
        <div style={{ padding: 8 }}>
          <Select
            style={{ width: 200, marginBottom: 8, display: 'block' }}
            placeholder="Выберите торгового"
            value={selectedKeys[0]}
            onChange={(value) => {
              setSelectedKeys(value ? [value] : []);
              // Also update driver filter when salesperson changes
              if (value && value !== 'all') {
                const associatedDriver = drivers.find(d => d.salesperson === value);
                setFilters({ ...filters, salesperson: value, driver: associatedDriver ? associatedDriver.id : null });
              } else {
                setFilters({ ...filters, salesperson: value === 'all' ? 'all' : null, driver: value === 'all' ? 'all' : null });
              }
            }}
            allowClear
          >
            <Option key="all" value="all">Все</Option>
            {salespeople.map(sp => (
              <Option key={sp.id} value={sp.id}>{sp.name}</Option>
            ))}
          </Select>
          <Button
            type="primary"
            onClick={() => {
              setFilters({ ...filters, salesperson: selectedKeys[0] === 'all' ? null : selectedKeys[0] || null });
              confirm();
            }}
            size="small"
            style={{ width: 90, marginRight: 8 }}
          >
            Фильтр
          </Button>
          <Button
            onClick={() => {
              setFilters({ ...filters, salesperson: null, driver: null });
              clearFilters();
            }}
            size="small"
            style={{ width: 90 }}
          >
            Сброс
          </Button>
        </div>
      ),
      filterIcon: (filtered: boolean) => <FilterOutlined style={{ color: filtered ? '#1890ff' : undefined }} />,
    },
    {
      title: 'Водитель',
      dataIndex: 'driver_name',
      key: 'driver_name',
      filterDropdown: ({ setSelectedKeys, selectedKeys, confirm, clearFilters }: any) => (
        <div style={{ padding: 8 }}>
          <Select
            style={{ width: 200, marginBottom: 8, display: 'block' }}
            placeholder="Выберите водителя"
            value={selectedKeys[0]}
            onChange={(value) => setSelectedKeys(value ? [value] : [])}
            allowClear
          >
            <Option key="all" value="all">Все</Option>
            {drivers.map(d => (
              <Option key={d.id} value={d.id}>{d.name}</Option>
            ))}
          </Select>
          <Button
            type="primary"
            onClick={() => {
              setFilters({ ...filters, driver: selectedKeys[0] === 'all' ? null : selectedKeys[0] || null });
              confirm();
            }}
            size="small"
            style={{ width: 90, marginRight: 8 }}
          >
            Фильтр
          </Button>
          <Button
            onClick={() => {
              setFilters({ ...filters, driver: null });
              clearFilters();
            }}
            size="small"
            style={{ width: 90 }}
          >
            Сброс
          </Button>
        </div>
      ),
      filterIcon: (filtered: boolean) => <FilterOutlined style={{ color: filtered ? '#1890ff' : undefined }} />,
    },
    {
      title: 'Машина',
      dataIndex: 'vehicle_license_plate',
      key: 'vehicle_license_plate',
      render: (plate: string, record: VehicleDelivery) => plate || record.vehicle_name,
      filterDropdown: ({ setSelectedKeys, selectedKeys, confirm, clearFilters }: any) => (
        <div style={{ padding: 8 }}>
          <Select
            style={{ width: 200, marginBottom: 8, display: 'block' }}
            placeholder="Выберите машину"
            value={selectedKeys[0]}
            onChange={(value) => setSelectedKeys(value ? [value] : [])}
            allowClear
          >
            {vehicles.map(v => (
              <Option key={v.id} value={v.id}>{v.license_plate || v.name}</Option>
            ))}
          </Select>
          <Button
            type="primary"
            onClick={() => {
              setFilters({ ...filters, vehicle: selectedKeys[0] || null });
              confirm();
            }}
            size="small"
            style={{ width: 90, marginRight: 8 }}
          >
            Фильтр
          </Button>
          <Button
            onClick={() => {
              setFilters({ ...filters, vehicle: null });
              clearFilters();
            }}
            size="small"
            style={{ width: 90 }}
          >
            Сброс
          </Button>
        </div>
      ),
      filterIcon: (filtered: boolean) => <FilterOutlined style={{ color: filtered ? '#1890ff' : undefined }} />,
    },
    {
      title: 'Штук',
      dataIndex: 'units_count',
      key: 'units_count',
      render: (val: number) => val || 0,
    },
    {
      title: 'Кг',
      dataIndex: 'kg_count',
      key: 'kg_count',
      render: (val: number) => (val != null ? Number(val).toFixed(3) : '0'),
    },
    {
      title: 'Блоков',
      dataIndex: 'block_count',
      key: 'block_count',
      render: (val: number) => val || 0,
    },
    {
      title: 'Коробок',
      dataIndex: 'box_count',
      key: 'box_count',
      render: (val: number) => val || 0,
    },
    {
      title: 'Сумма',
      dataIndex: 'total_price',
      key: 'total_price',
      render: (val: number) => `${val != null ? Number(val).toFixed(2) : '0'} TMT`,
    },
    {
      title: 'Дата',
      dataIndex: 'sent_at',
      key: 'sent_at',
      render: (date: string) => dayjs(date).format('DD.MM.YYYY HH:mm'),
      filterDropdown: ({ setSelectedKeys, selectedKeys, confirm, clearFilters }: any) => (
        <div style={{ padding: 8 }}>
          <RangePicker
            style={{ marginBottom: 8, display: 'block' }}
            value={selectedKeys[0]}
            onChange={(dates) => setSelectedKeys(dates ? [dates] : [])}
            allowClear
            format="DD.MM.YYYY"
          />
          <Button
            type="primary"
            onClick={() => {
              setFilters({ ...filters, dateRange: selectedKeys[0] || null });
              confirm();
            }}
            size="small"
            style={{ width: 90, marginRight: 8 }}
          >
            Фильтр
          </Button>
          <Button
            onClick={() => {
              setFilters({ ...filters, dateRange: null });
              clearFilters();
            }}
            size="small"
            style={{ width: 90 }}
          >
            Сброс
          </Button>
        </div>
      ),
      filterIcon: (filtered: boolean) => <FilterOutlined style={{ color: filtered ? '#1890ff' : undefined }} />,
    },
  ];

  const totalSum = deliveries.reduce((sum, d) => sum + (Number(d.total_price) || 0), 0);

  const selectedVehicle = vehicles.find(v => v.id === filters.vehicle);
  const vehicleDisplay = selectedVehicle ? (selectedVehicle.license_plate || selectedVehicle.name) : null;

  return (
    <div>
      <Title level={2}>Отправка товара с склада на машину</Title>

      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setModalOpen(true)}
          >
            Отправить товар
          </Button>
          <Button icon={<ReloadOutlined />} onClick={fetchDeliveries}>
            Обновить
          </Button>
        </Space>
      </Card>

      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <Select
            placeholder="Продукт"
            style={{ width: 200 }}
            allowClear
            showSearch
            optionFilterProp="children"
            value={filters.product}
            onChange={(value) => setFilters({ ...filters, product: value })}
          >
            <Option key="all" value="all">Все</Option>
            {products.map(prod => (
              <Option key={prod.id} value={prod.id}>{prod.name}</Option>
            ))}
          </Select>
          <Select
            placeholder="Торговый"
            style={{ width: 150 }}
            allowClear
            value={filters.salesperson}
            onChange={(value) => {
              if (value && value !== 'all') {
                const associatedDriver = drivers.find(d => d.salesperson === value);
                const associatedVehicle = associatedDriver ? vehicles.find(v => v.driver === associatedDriver.id) : null;
                setFilters({
                  ...filters,
                  salesperson: value,
                  driver: associatedDriver ? associatedDriver.id : 'all',
                  vehicle: associatedVehicle ? associatedVehicle.id : 'all',
                });
              } else {
                setFilters({
                  ...filters,
                  salesperson: value === 'all' ? 'all' : null,
                  driver: value === 'all' ? 'all' : null,
                  vehicle: value === 'all' ? 'all' : null,
                });
              }
            }}
          >
            <Option key="all" value="all">Все</Option>
            {salespeople.map(sp => (
              <Option key={sp.id} value={sp.id}>{sp.name}</Option>
            ))}
          </Select>
          <Select
            placeholder="Машина"
            style={{ width: 150 }}
            allowClear
            value={filters.vehicle}
            onChange={(value) => setFilters({ ...filters, vehicle: value })}
          >
            <Option key="all" value="all">Все</Option>
            {vehicles.map(v => (
              <Option key={v.id} value={v.id}>{v.license_plate || v.name}</Option>
            ))}
          </Select>
          <RangePicker
            value={filters.dateRange}
            onChange={(dates) => setFilters({ ...filters, dateRange: dates as [dayjs.Dayjs, dayjs.Dayjs] | null })}
            format="DD.MM.YYYY"
          />
        </Space>
      </Card>

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col xs={24}>
          <Card>
            <Statistic
              title={vehicleDisplay ? `Машина: ${vehicleDisplay}` : 'Общая сумма'}
              value={totalSum}
              precision={2}
              suffix="TMT"
              prefix={<CarOutlined style={{ color: '#1890ff' }} />}
            />
          </Card>
        </Col>
      </Row>

      <Card>
        <Spin spinning={loading}>
          <Table
            columns={columns}
            dataSource={deliveries}
            rowKey="id"
            pagination={{pageSize: 20, showSizeChanger: true, showTotal: (total) => `Всего: ${total}`}}
            scroll={{ x: 1200 }}
          />
        </Spin>
      </Card>

      <Modal
        title="Отправить товар с склада на машину"
        open={modalOpen}
        onCancel={() => {
          setModalOpen(false);
          form.resetFields();
        }}
        footer={null}
        width={600}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item
            name="warehouse"
            label="Склад"
            rules={[{ required: true, message: 'Выберите склад' }]}
          >
            <Select placeholder="Выберите склад">
              {warehouses.map(wh => (
                <Option key={wh.id} value={wh.id}>{wh.location}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="category"
            label="Категория"
            rules={[{ required: true, message: 'Выберите категорию' }]}
          >
            <Select
              placeholder="Выберите категорию"
              onChange={(value) => fetchProducts(value)}
            >
              {categories.map(cat => (
                <Option key={cat.id} value={cat.id}>{cat.name}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="product"
            label="Продукт"
            rules={[{ required: true, message: 'Выберите продукт' }]}
          >
            <Select
              placeholder="Выберите продукт"
              onChange={handleProductChange}
            >
              {products.map(prod => (
                <Option key={prod.id} value={prod.id}>{prod.name}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="salesperson"
            label="Торговый представитель"
            rules={[{ required: true, message: 'Выберите торгового' }]}
          >
            <Select 
              placeholder="Выберите торгового"
              onChange={handleSalespersonChange}
            >
              {salespeople.map(sp => (
                <Option key={sp.id} value={sp.id}>{sp.name}</Option>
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
                {selectedProduct.price_per_unit && !selectedProduct.price_per_kg && 'Этот продукт только штучный'}
                {!selectedProduct.price_per_unit && selectedProduct.price_per_kg && 'Этот продукт только весовой'}
                {selectedProduct.price_per_unit && selectedProduct.price_per_kg && 'Этот продукт штучный и весовой'}
              </div>
              {hasBlockSettings(selectedProduct) && (
                <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
                  {selectedProduct.units_in_block && selectedProduct.units_in_block > 0 && `В блоке: ${selectedProduct.units_in_block} шт`}
                  {selectedProduct.units_in_block && selectedProduct.units_in_block > 0 && selectedProduct.weight_per_block_kg && selectedProduct.weight_per_block_kg > 0 && ' | '}
                  {selectedProduct.weight_per_block_kg && selectedProduct.weight_per_block_kg > 0 && `В блоке: ${selectedProduct.weight_per_block_kg} кг`}
                </div>
              )}
              {hasBoxSettings(selectedProduct) && (
                <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
                  {selectedProduct.manual_units_per_box && selectedProduct.manual_units_per_box > 0 && `В коробке: ${selectedProduct.manual_units_per_box} шт`}
                  {selectedProduct.manual_units_per_box && selectedProduct.manual_units_per_box > 0 && selectedProduct.blocks_in_box && selectedProduct.blocks_in_box > 0 && ' | '}
                  {selectedProduct.blocks_in_box && selectedProduct.blocks_in_box > 0 && `В коробке: ${selectedProduct.blocks_in_box} блоков`}
                  {((selectedProduct.manual_units_per_box && selectedProduct.manual_units_per_box > 0) || (selectedProduct.blocks_in_box && selectedProduct.blocks_in_box > 0)) && selectedProduct.manual_weight_per_box && selectedProduct.manual_weight_per_box > 0 && ' | '}
                  {selectedProduct.manual_weight_per_box && selectedProduct.manual_weight_per_box > 0 && `В коробке: ${selectedProduct.manual_weight_per_box} кг`}
                </div>
              )}
            </div>
          )}

          <Form.Item
            name="driver"
            label="Водитель"
          >
            <Select placeholder="Выберите водителя" allowClear>
              {drivers.map(d => (
                <Option key={d.id} value={d.id}>{d.name}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="vehicle"
            label="Машина"
            rules={[{ required: true, message: 'Выберите машину' }]}
          >
            <Select placeholder="Выберите машину">
              {vehicles.map(v => (
                <Option key={v.id} value={v.id}>{v.license_plate || v.name}</Option>
              ))}
            </Select>
          </Form.Item>

          <Form.Item
            name="date_sent"
            label="Дата отправки"
            rules={[{ required: true, message: 'Укажите дату отправки' }]}
            initialValue={dayjs()}
          >
            <DatePicker style={{ width: '100%' }} format="YYYY-MM-DD HH:mm" showTime />
          </Form.Item>

          {(() => {
            return (
              <>
                <Form.Item
                  name="units_count"
                  label="Штук"
                >
                  <Input type="number" min={0} placeholder="0" />
                </Form.Item>

                <Form.Item
                  name="kg_count"
                  label="Кг"
                >
                  <Input type="number" min={0} step={0.001} placeholder="0.000" />
                </Form.Item>

                <Form.Item
                  name="block_count"
                  label="Блоков"
                >
                  <Input type="number" min={0} placeholder="0" />
                </Form.Item>

                <Form.Item
                  name="box_count"
                  label="Коробок"
                >
                  <Input type="number" min={0} placeholder="0" />
                </Form.Item>
              </>
            );
          })()}

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={submitting}>
                Отправить
              </Button>
              <Button onClick={() => {
                setModalOpen(false);
                form.resetFields();
              }}>
                Отмена
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default DealerVehicleDeliveries;
