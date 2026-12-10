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

interface Product {
  id: number;
  name: string;
  category: number;
  price_per_unit: number | null;
  price_per_kg: number | null;
  weight_per_block_kg: number | null;
  blocks_in_box: number | null;
  units_in_block: number | null;
  manual_units_per_box: number | null;
  manual_weight_per_box: number | null;
  units_per_box: number | null;
  weight_per_box: number | null;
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

const SalespersonVehicleDeliveries: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [deliveries, setDeliveries] = useState<VehicleDelivery[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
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
  });

  const fetchDeliveries = async () => {
    try {
      setLoading(true);
      const params: any = {};

      if (filters.warehouse) params.warehouse = filters.warehouse;
      if (filters.product) params.product = filters.product;
      if (filters.vehicle && filters.vehicle !== 'all') params.vehicle = filters.vehicle;
      if (filters.salesperson) params.salesperson = filters.salesperson;
      if (filters.driver) params.driver = filters.driver;
      if (filters.dateRange) {
        params.date_from = filters.dateRange[0].format('YYYY-MM-DD');
        params.date_to = filters.dateRange[1].format('YYYY-MM-DD');
      }

      const res = await api.get('/vehicle-deliveries/', { params });
      const list = unwrapList(res.data);
      setDeliveries(list);
    } catch (error) {
      console.error('Error fetching vehicle deliveries:', error);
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

  const fetchProducts = async () => {
    try {
      const res = await api.get('/products/');
      setProducts(unwrapList(res.data));
    } catch (error) {
      console.error('Error fetching products:', error);
    }
  };

  const handleProductChange = async (productId: number) => {
    try {
      const res = await api.get(`/products/${productId}/`);
      setSelectedProduct(res.data);
    } catch (error) {
      console.error('Error fetching product details:', error);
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
    fetchVehicles();
    fetchDrivers();
    fetchSalespeople();
    fetchProducts();
  }, [filters]);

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

  const handleSalespersonChange = (salespersonId: number | null) => {
    // If "All" or null is selected, clear driver and vehicle
    if (!salespersonId) {
      form.setFieldValue('driver', null);
      form.setFieldValue('vehicle', null);
      return;
    }
    
    // Find the driver associated with this salesperson
    const associatedDriver = drivers.find(d => d.salesperson === salespersonId);
    if (associatedDriver) {
      form.setFieldValue('driver', associatedDriver.id);
      // Auto-select vehicle associated with this driver
      const associatedVehicle = vehicles.find(v => v.driver === associatedDriver.id);
      if (associatedVehicle) {
        form.setFieldValue('vehicle', associatedVehicle.id);
      }
    } else {
      form.setFieldValue('driver', null);
      form.setFieldValue('vehicle', null);
    }
  };

  const handleSubmit = async (values: any) => {
    try {
      setSubmitting(true);

      // Валидация: хотя бы одно поле количества должно быть заполнено
      const units_count = parseFloat(values.units_count) || 0;
      const kg_count = parseFloat(values.kg_count) || 0;
      const block_count = parseFloat(values.block_count) || 0;
      const box_count = parseFloat(values.box_count) || 0;

      if (units_count === 0 && kg_count === 0 && block_count === 0 && box_count === 0) {
        message.error('Укажите количество товара (штук, кг, блоков или коробок)');
        return;
      }

      // Валидация типа продукта
      if (selectedProduct) {
        const productType = getProductType(selectedProduct);

        // Продукт только штучный
        if (productType === 'unit' && kg_count > 0) {
          message.error(`Продукт «${selectedProduct.name}» является штучным. Нельзя указывать количество в кг.`);
          return;
        }

        // Продукт только весовой
        if (productType === 'weight' && units_count > 0) {
          message.error(`Продукт «${selectedProduct.name}» продаётся по весу. Нельзя указывать количество в штуках.`);
          return;
        }

        // Валидация блоков и коробок
        if (block_count > 0 && !hasBlockSettings(selectedProduct)) {
          message.error(`Продукт «${selectedProduct.name}» не имеет настроек блоков. Нельзя указывать количество блоков.`);
          return;
        }

        if (box_count > 0 && !hasBoxSettings(selectedProduct)) {
          message.error(`Продукт «${selectedProduct.name}» не имеет настроек коробок. Нельзя указывать количество коробок.`);
          return;
        }
      }

      await api.post('/vehicle-deliveries/', values);
      message.success('Товар успешно отправлен на машину');
      setModalOpen(false);
      form.resetFields();
      setSelectedProduct(null);
      fetchDeliveries();
    } catch (error: any) {
      const errorMsg = error?.response?.data?.detail || error?.response?.data?.non_field_errors?.[0] || 'Ошибка при отправке товара';
      message.error(errorMsg);
    } finally {
      setSubmitting(false);
    }
  };

  const columns = [
    {
      title: 'Склад',
      dataIndex: 'warehouse_name',
      key: 'warehouse_name',
      filterDropdown: ({ setSelectedKeys, selectedKeys, confirm, clearFilters }: any) => (
        <div style={{ padding: 8 }}>
          <Select
            style={{ width: 200, marginBottom: 8, display: 'block' }}
            placeholder="Выберите склад"
            value={selectedKeys[0]}
            onChange={(value) => setSelectedKeys(value ? [value] : [])}
            allowClear
          >
            {warehouses.map(wh => (
              <Option key={wh.id} value={wh.id}>{wh.location}</Option>
            ))}
          </Select>
          <Button
            type="primary"
            onClick={() => {
              setFilters({ ...filters, warehouse: selectedKeys[0] || null });
              confirm();
            }}
            size="small"
            style={{ width: 90, marginRight: 8 }}
          >
            Фильтр
          </Button>
          <Button
            onClick={() => {
              setFilters({ ...filters, warehouse: null });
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
      render: (val: number) => (Number(val) || 0).toFixed(3),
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
      render: (val: number) => `${(Number(val) || 0).toFixed(2)} TMT`,
    },
    {
      title: 'Дата',
      dataIndex: 'date_sent',
      key: 'date_sent',
      render: (date: string) => date ? dayjs(date).format('DD.MM.YYYY HH:mm') : '-',
      filterDropdown: ({ setSelectedKeys, selectedKeys, confirm, clearFilters }: any) => (
        <div style={{ padding: 8 }}>
          <RangePicker
            style={{ marginBottom: 8, display: 'block' }}
            value={selectedKeys[0]}
            onChange={(dates) => setSelectedKeys(dates ? [dates] : [])}
            allowClear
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

  // Вычисляем итоги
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
            style={{ width: 150 }}
            allowClear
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
              // Also update driver filter when salesperson changes
              if (value) {
                const associatedDriver = drivers.find(d => d.salesperson === value);
                setFilters({ ...filters, salesperson: value, driver: associatedDriver ? associatedDriver.id : null });
              } else {
                setFilters({ ...filters, salesperson: null, driver: null });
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
            {vehicles.map(v => (
              <Option key={v.id} value={v.id}>{v.license_plate || v.name}</Option>
            ))}
          </Select>
          <Select
            placeholder="Водитель"
            style={{ width: 150 }}
            allowClear
            value={filters.driver}
            onChange={(value) => setFilters({ ...filters, driver: value })}
          >
            <Option key="all" value="all">Все</Option>
            {drivers.map(d => (
              <Option key={d.id} value={d.id}>{d.name}</Option>
            ))}
          </Select>
          <RangePicker
            value={filters.dateRange}
            onChange={(dates) => setFilters({ ...filters, dateRange: dates as [dayjs.Dayjs, dayjs.Dayjs] | null })}
            format="YYYY-MM-DD"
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
            pagination={{
              pageSize: 20,
              showSizeChanger: true,
              showTotal: (total) => `Всего: ${total}`,
            }}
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
          setSelectedProduct(null);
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
                {getProductType(selectedProduct) === 'unit' && 'Этот продукт только штучный'}
                {getProductType(selectedProduct) === 'weight' && 'Этот продукт только весовой'}
                {getProductType(selectedProduct) === 'mixed' && 'Этот продукт штучный и весовой'}
                {getProductType(selectedProduct) === 'unknown' && 'У продукта не указаны цены'}
              </div>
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

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={submitting}>
                Отправить
              </Button>
              <Button onClick={() => {
                setModalOpen(false);
                form.resetFields();
                setSelectedProduct(null);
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

export default SalespersonVehicleDeliveries;
