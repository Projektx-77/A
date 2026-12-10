import { Tag } from 'antd';
import type { ResourceConfig } from '../../components/ResourcePage';
import { formatMoney } from '../../utils/format';

const money = (v: any) => formatMoney(v, 3);

const dateFmt = (v: any) => (v ? String(v).replace('T', ' ').slice(0, 16) : '—');

const dateFilter = { name: 'date', label: 'Период', type: 'dateRange' as const };
const singleDateFilter = { name: 'date', label: 'Дата', type: 'date' as const };

export const deliveryConfig: ResourceConfig = {
  title: 'Получить товар с завода',
  endpoint: '/deliveries/',
  quantityFields: ['units_count', 'kg_count', 'block_count', 'box_count'],
  showTotal: true,
  totalField: 'total_price',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Категория', dataIndex: 'category_name' },
    { title: 'Склад', dataIndex: 'warehouse_name' },
    { title: 'Дилер', dataIndex: 'dealer_name', hideForRoles: ['dealer'] },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Блоки', dataIndex: 'block_count' },
    { title: 'Коробки', dataIndex: 'box_count' },
    { title: 'Процент дилера', dataIndex: 'dealer_percentage', render: (v: any) => v ? `${v}%` : '—' },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
    { title: 'Дата', dataIndex: 'sent_at', render: dateFmt },
  ],
  filters: [
    {
      name: 'warehouse',
      label: 'Склад',
      type: 'select',
      optionsEndpoint: '/warehouses/',
      optionLabelKey: 'location',
      allowAll: true,
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    dateFilter,
  ],
  fields: [
    {
      name: 'warehouse',
      label: 'Склад',
      type: 'select',
      optionsEndpoint: '/warehouses/',
      required: true,
      optionLabelKey: 'location',
    },
    {
      name: 'category',
      label: 'Категория',
      type: 'select',
      optionsEndpoint: '/categories/',
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      required: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      adminOnly: true,
    },
    {
      name: 'dealer_percentage',
      label: 'Процент дилера',
      type: 'number',
      step: 0.01,
      helpText: 'Процент дилера для расчета долга заводу. Если не указано, используется процент из настроек дилера.'
    },
    { name: 'units_count', label: 'Штук', type: 'number', defaultValue: 0 },
    { name: 'kg_count', label: 'Кг', type: 'number', defaultValue: 0 },
    { name: 'block_count', label: 'Блоков', type: 'number', defaultValue: 0 },
    { name: 'box_count', label: 'Коробок', type: 'number', defaultValue: 0 },
  ],
};

export const returnDeliveryConfig: ResourceConfig = {
  title: 'Возврат товара на завод',
  endpoint: '/return-deliveries/',
  quantityFields: ['units_count', 'kg_count', 'block_count', 'box_count'],
  showTotal: true,
  totalField: 'total_price',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Категория', dataIndex: 'category_name' },
    { title: 'Склад', dataIndex: 'warehouse_name' },
    { title: 'Дилер', dataIndex: 'dealer_name', hideForRoles: ['dealer'] },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Блоки', dataIndex: 'block_count' },
    { title: 'Коробки', dataIndex: 'box_count' },
    { title: 'Процент дилера', dataIndex: 'dealer_percentage', render: (v: any) => v ? `${v}%` : '—' },
    { title: 'Уменьшение долга', dataIndex: 'debt_reduction', render: money },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
    { title: 'Дата', dataIndex: 'sent_at', render: dateFmt },
  ],
  filters: [
    {
      name: 'warehouse',
      label: 'Склад',
      type: 'select',
      optionsEndpoint: '/warehouses/',
      optionLabelKey: 'location',
      allowAll: true,
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    dateFilter,
  ],
  fields: [
    {
      name: 'warehouse',
      label: 'Склад',
      type: 'select',
      optionsEndpoint: '/warehouses/',
      required: true,
      optionLabelKey: 'location',
    },
    {
      name: 'category',
      label: 'Категория',
      type: 'select',
      optionsEndpoint: '/categories/',
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      required: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      adminOnly: true,
    },
    {
      name: 'dealer_percentage',
      label: 'Процент дилера',
      type: 'number',
      step: 0.01,
      helpText: 'Процент дилера для расчета уменьшения долга. Если не указано, используется процент из настроек дилера.'
    },
    { name: 'units_count', label: 'Штук', type: 'number', defaultValue: 0 },
    { name: 'kg_count', label: 'Кг', type: 'number', defaultValue: 0 },
    { name: 'block_count', label: 'Блоков', type: 'number', defaultValue: 0 },
    { name: 'box_count', label: 'Коробок', type: 'number', defaultValue: 0 },
  ],
};

export const factoryPaymentConfig: ResourceConfig = {
  title: 'Отправить деньги на завод',
  endpoint: '/factory-payments/',
  showTotal: true,
  totalField: 'amount',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Дилер', dataIndex: 'dealer_name', hideForRoles: ['dealer'] },
    { title: 'Сумма', dataIndex: 'amount', render: money },
    {
      title: 'Способ',
      dataIndex: 'payment_method_display',
      render: (v: string) => <Tag>{v}</Tag>,
    },
    { title: 'Описание', dataIndex: 'description' },
    { title: 'Дата', dataIndex: 'payment_date', render: dateFmt },
    {
      title: 'Статус',
      dataIndex: 'is_processed',
      render: (v: boolean) => (
        <Tag color={v ? 'green' : 'orange'}>{v ? 'Обработан' : 'В обработке'}</Tag>
      ),
    },
  ],
  filters: [
    {
      name: 'payment_method',
      label: 'Способ',
      type: 'select',
      options: [
        { label: 'Наличные', value: 'cash' },
        { label: 'Банковский перевод', value: 'bank' },
        { label: 'Карта', value: 'card' },
      ],
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    dateFilter,
  ],
  fields: [
    {
      name: 'payment_method',
      label: 'Способ оплаты',
      type: 'select',
      required: true,
      options: [
        { label: 'Наличные', value: 'cash' },
        { label: 'Банковский перевод', value: 'bank' },
        { label: 'Карта', value: 'card' },
      ],
    },
    { name: 'amount', label: 'Сумма', type: 'number', required: true },
    { name: 'description', label: 'Описание', type: 'textarea' },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      adminOnly: true,
    },
  ],
};

export const dealersConfig: ResourceConfig = {
  title: 'Дилеры',
  endpoint: '/dealers/',
  canDelete: true,
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    {
      title: 'Название',
      dataIndex: 'name',
      render: (text: string, record: any) => (
        <a href={`/admin/dealer/${record.id}`} style={{ fontWeight: 'bold', color: '#1890ff' }}>
          {text}
        </a>
      ),
    },
    { title: 'Город', dataIndex: 'city' },
    { title: 'Телефон', dataIndex: 'phone' },
    { title: 'Процент', dataIndex: 'percentage', render: (v: any) => (v ? `${v}%` : '—') },
    {
      title: 'Действие',
      key: 'detail_action',
      render: (_: any, record: any) => (
        <a href={`/admin/dealer/${record.id}`} style={{ color: '#1890ff', fontWeight: 500 }}>
          В раздел дилера →
        </a>
      ),
    },
  ],
  filters: [
    { name: 'search', label: 'Поиск', type: 'text', placeholder: 'Название, город...' },
  ],
  fields: [
    { name: 'name', label: 'Название', required: true },
    { name: 'city', label: 'Город' },
    { name: 'phone', label: 'Телефон' },
    { name: 'percentage', label: 'Процент', type: 'number', required: true },
  ],
};

export const salespeopleConfig: ResourceConfig = {
  title: 'Торговые представители',
  endpoint: '/salespeople/',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Имя', dataIndex: 'name' },
    { title: 'Телефон', dataIndex: 'phone' },
    { title: 'Дилер', dataIndex: 'dealer_name' },
  ],
  filters: [
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
  ],
  fields: [
    { name: 'name', label: 'Имя', required: true },
    { name: 'phone', label: 'Телефон' },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      required: true,
      hideForRoles: ['dealer'],
    },
  ],
};

export const driversConfig: ResourceConfig = {
  title: 'Водители',
  endpoint: '/drivers/',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Имя', dataIndex: 'name' },
    { title: 'Телефон', dataIndex: 'phone' },
    { title: 'Дилер', dataIndex: 'dealer_name' },
    { title: 'Торговый', dataIndex: 'salesperson_name' },
  ],
  filters: [
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
      allowAll: true,
    },
  ],
  fields: [
    { name: 'name', label: 'Имя', required: true },
    { name: 'phone', label: 'Телефон' },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      required: true,
      hideForRoles: ['dealer'],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      required: true,
    },
  ],
};

export const categoriesConfig: ResourceConfig = {
  title: 'Категории',
  endpoint: '/categories/',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Название', dataIndex: 'name' },
  ],
  fields: [{ name: 'name', label: 'Название', required: true }],
};

export const productsConfig: ResourceConfig = {
  title: 'Продукты',
  endpoint: '/products/',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Название', dataIndex: 'name' },
    { title: 'Категория', dataIndex: 'category_name' },
    { title: 'Код', dataIndex: 'coa_code' },
    { title: 'Цена/шт', dataIndex: 'price_per_unit', render: money },
    { title: 'Цена/кг', dataIndex: 'price_per_kg', render: money },
  ],
  filters: [
    {
      name: 'category',
      label: 'Категория',
      type: 'select',
      optionsEndpoint: '/categories/',
    },
  ],
  fields: [
    { name: 'name', label: 'Название', required: true },
    {
      name: 'category',
      label: 'Категория',
      type: 'select',
      optionsEndpoint: '/categories/',
    },
    { name: 'coa_code', label: 'Код' },
    { name: 'price_per_unit', label: 'Цена за шт', type: 'number' },
    { name: 'price_per_kg', label: 'Цена за кг', type: 'number' },
  ],
};

export const warehousesConfig: ResourceConfig = {
  title: 'Склады',
  endpoint: '/warehouses/',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Местоположение', dataIndex: 'location' },
    { title: 'Дилер', dataIndex: 'dealer_name' },
  ],
  filters: [
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
  ],
  fields: [
    { name: 'location', label: 'Местоположение', required: true },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      hideForRoles: ['dealer'],
    },
  ],
};

export const vehiclesConfig: ResourceConfig = {
  title: 'Машины',
  endpoint: '/vehicles/',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Номер', dataIndex: 'license_plate' },
    { title: 'Дилер', dataIndex: 'dealer_name' },
    { title: 'Торговый', dataIndex: 'salesperson_name' },
    { title: 'Водитель', dataIndex: 'driver_name' },
  ],
  filters: [
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
      allowAll: true,
    },
  ],
  fields: [
    { name: 'license_plate', label: 'Номер машины', required: true },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      hideForRoles: ['dealer', 'salesperson'],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      required: true,
    },
    {
      name: 'driver',
      label: 'Водитель',
      type: 'select',
      optionsEndpoint: '/drivers/',
      required: true,
    },
  ],
};

export const shopsConfig: ResourceConfig = {
  title: 'Магазины',
  endpoint: '/shops/',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Название', dataIndex: 'name' },
    { title: 'Код', dataIndex: 'coa_code' },
    { title: 'Телефон', dataIndex: 'phone' },
    { title: 'Адрес', dataIndex: 'location' },
    { title: 'Дилер', dataIndex: 'dealer_name' },
    { title: 'Торговый', dataIndex: 'salesperson_name' },
    { title: 'Нач. долг', dataIndex: 'initial_debt', render: money },
  ],
  filters: [
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
    },
  ],
  fields: [
    { name: 'name', label: 'Название', required: true },
    { name: 'owner_name', label: 'Владелец' },
    { name: 'phone', label: 'Телефон', required: true },
    { name: 'location', label: 'Адрес' },
    { name: 'coa_code', label: 'Код магазина' },
    { name: 'initial_debt', label: 'Начальный долг', type: 'number', defaultValue: 0 },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      hideForRoles: ['dealer', 'salesperson'],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      required: true,
      hideForRoles: ['salesperson'],
    },
  ],
};

export const warehouseProductsConfig: ResourceConfig = {
  title: 'Остатки на складе',
  endpoint: '/warehouse-products/',
  canCreate: false,
  canEdit: false,
  canDelete: false,
  showTotal: true,
  totalField: 'total_price',
  columns: [
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Категория', dataIndex: 'category' },
    { title: 'Склад', dataIndex: 'warehouse_name' },
    { title: 'Дилер', dataIndex: 'dealer_name' },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Блоки', dataIndex: 'block_count' },
    { title: 'Коробки', dataIndex: 'box_count' },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
  ],
  filters: [
    {
      name: 'warehouse',
      label: 'Склад',
      type: 'select',
      optionsEndpoint: '/warehouses/',
      optionLabelKey: 'location',
      allowAll: true,
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    singleDateFilter,
  ],
  fields: [],
};

export const vehicleProductsConfig: ResourceConfig = {
  title: 'Остатки в машине',
  endpoint: '/vehicle-products/',
  canCreate: false,
  canEdit: false,
  canDelete: false,
  showTotal: true,
  totalField: 'total_price',
  columns: [
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Категория', dataIndex: 'category' },
    { title: 'Водитель', dataIndex: 'driver_name', hideForRoles: ['salesperson', 'dealer'] },
    { title: 'Торговый', dataIndex: 'salesperson_name', hideForRoles: ['salesperson'] },
    { title: 'Дилер', dataIndex: 'dealer_name', hideForRoles: ['salesperson', 'dealer'] },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Блоки', dataIndex: 'block_count' },
    { title: 'Коробки', dataIndex: 'box_count' },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
  ],
  filters: [
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
      allowAll: true,
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      allowAll: true,
    },
    {
      name: 'driver',
      label: 'Водитель',
      type: 'select',
      optionsEndpoint: '/drivers/',
      hideForRoles: ['salesperson', 'dealer'],
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    singleDateFilter,
  ],
  fields: [],
};

export const shopDeliveriesConfig: ResourceConfig = {
  title: 'Доставки в магазины',
  endpoint: '/shop-deliveries/',
  quantityFields: ['units_count', 'kg_count', 'block_count', 'box_count', 'discount_percentage'],
  showTotal: true,
  totalField: 'total_price',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Магазин', dataIndex: 'shop_name' },
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Торговый', dataIndex: 'salesperson_name', hideForRoles: ['salesperson'] },
    { title: 'Водитель', dataIndex: 'driver_name', hideForRoles: ['salesperson', 'dealer'] },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Блоки', dataIndex: 'block_count' },
    { title: 'Коробки', dataIndex: 'box_count' },
    { title: 'Скидка %', dataIndex: 'discount_percentage' },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
    { title: 'Дата', dataIndex: 'sent_at', render: dateFmt },
  ],
  filters: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      allowAll: true,
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      allowAll: true,
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    dateFilter,
  ],
  fields: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      required: true,
    },
    {
      name: 'category',
      label: 'Категория',
      type: 'select',
      optionsEndpoint: '/categories/',
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      required: true,
    },
    {
      name: 'driver',
      label: 'Водитель',
      type: 'select',
      optionsEndpoint: '/drivers/',
      hideForRoles: ['salesperson', 'dealer'],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      adminOnly: true,
    },
    { name: 'units_count', label: 'Штук', type: 'number', defaultValue: 0 },
    { name: 'kg_count', label: 'Кг', type: 'number', defaultValue: 0 },
    { name: 'block_count', label: 'Блоков', type: 'number', defaultValue: 0 },
    { name: 'box_count', label: 'Коробок', type: 'number', defaultValue: 0 },
    { name: 'discount_percentage', label: 'Скидка %', type: 'number', defaultValue: 0 },
  ],
};

export const shopReturnsConfig: ResourceConfig = {
  title: 'Возвраты от магазинов',
  endpoint: '/shop-returns/',
  quantityFields: ['units_count', 'kg_count', 'block_count', 'box_count'],
  showTotal: true,
  totalField: 'total_price',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Магазин', dataIndex: 'shop_name' },
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Торговый', dataIndex: 'salesperson_name', hideForRoles: ['salesperson'] },
    { title: 'Водитель', dataIndex: 'driver_name', hideForRoles: ['salesperson', 'dealer'] },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Блоки', dataIndex: 'block_count' },
    { title: 'Коробки', dataIndex: 'box_count' },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
    { title: 'Дата', dataIndex: 'sent_at', render: dateFmt },
  ],
  filters: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      allowAll: true,
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      allowAll: true,
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    dateFilter,
  ],
  fields: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      required: true,
    },
    {
      name: 'category',
      label: 'Категория',
      type: 'select',
      optionsEndpoint: '/categories/',
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      required: true,
    },
    {
      name: 'driver',
      label: 'Водитель',
      type: 'select',
      optionsEndpoint: '/drivers/',
      hideForRoles: ['salesperson', 'dealer'],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      adminOnly: true,
    },
    { name: 'units_count', label: 'Штук', type: 'number', defaultValue: 0 },
    { name: 'kg_count', label: 'Кг', type: 'number', defaultValue: 0 },
    { name: 'block_count', label: 'Блоков', type: 'number', defaultValue: 0 },
    { name: 'box_count', label: 'Коробок', type: 'number', defaultValue: 0 },
  ],
};

export const shopPaymentsConfig: ResourceConfig = {
  title: 'Оплаты от магазинов',
  endpoint: '/shop-payments/',
  showTotal: true,
  totalField: 'amount',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Магазин', dataIndex: 'shop_name' },
    { title: 'Торговый', dataIndex: 'salesperson_name', hideForRoles: ['salesperson'] },
    { title: 'Сумма', dataIndex: 'amount', render: money },
    {
      title: 'Способ',
      dataIndex: 'payment_method',
      render: (v: string) => {
        const map: Record<string, string> = { cash: 'Наличные', card: 'Карта', bank: 'Счёт' };
        return <Tag>{map[v] || v}</Tag>;
      },
    },
    { title: 'Долг (на момент)', dataIndex: 'current_debt', render: money },
    { title: 'Описание', dataIndex: 'description' },
    { title: 'Дата', dataIndex: 'payment_date', render: dateFmt },
  ],
  filters: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      allowAll: true,
    },
    {
      name: 'payment_method',
      label: 'Способ',
      type: 'select',
      options: [
        { label: 'Наличные', value: 'cash' },
        { label: 'Карта', value: 'card' },
        { label: 'Счёт', value: 'bank' },
      ],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
    dateFilter,
  ],
  fields: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      required: true,
    },
    {
      name: 'payment_method',
      label: 'Способ оплаты',
      type: 'select',
      required: true,
      options: [
        { label: 'Наличные', value: 'cash' },
        { label: 'Карта', value: 'card' },
        { label: 'Банковский счёт', value: 'bank' },
      ],
    },
    { name: 'amount', label: 'Сумма', type: 'number', required: true },
    { name: 'description', label: 'Описание', type: 'textarea' },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      adminOnly: true,
    },
  ],
};

export const vehicleReturnsConfig: ResourceConfig = {
  title: 'Возврат с машины на склад',
  endpoint: '/vehicle-returns/',
  quantityFields: ['units_count', 'kg_count', 'block_count', 'box_count'],
  showTotal: true,
  totalField: 'total_price',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Продукт', dataIndex: 'product_name' },
    { title: 'Склад', dataIndex: 'warehouse_name' },
    { title: 'Водитель', dataIndex: 'driver_name', hideForRoles: ['salesperson', 'dealer'] },
    { title: 'Торговый', dataIndex: 'salesperson_name', hideForRoles: ['salesperson'] },
    { title: 'Шт', dataIndex: 'units_count' },
    { title: 'Кг', dataIndex: 'kg_count' },
    { title: 'Блоки', dataIndex: 'block_count' },
    { title: 'Коробки', dataIndex: 'box_count' },
    { title: 'Сумма', dataIndex: 'total_price', render: money },
    { title: 'Дата', dataIndex: 'date_returned', render: dateFmt },
  ],
  filters: [
    {
      name: 'warehouse',
      label: 'Склад',
      type: 'select',
      optionsEndpoint: '/warehouses/',
      optionLabelKey: 'location',
      allowAll: true,
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      allowAll: true,
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
      allowAll: true,
    },
    dateFilter,
  ],
  fields: [
    {
      name: 'warehouse',
      label: 'Склад',
      type: 'select',
      optionsEndpoint: '/warehouses/',
      required: true,
      optionLabelKey: 'location',
    },
    {
      name: 'category',
      label: 'Категория',
      type: 'select',
      optionsEndpoint: '/categories/',
    },
    {
      name: 'product',
      label: 'Продукт',
      type: 'select',
      optionsEndpoint: '/products/',
      required: true,
    },
    {
      name: 'driver',
      label: 'Водитель',
      type: 'select',
      optionsEndpoint: '/drivers/',
      hideForRoles: ['salesperson', 'dealer'],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      adminOnly: true,
    },
    { name: 'units_count', label: 'Штук', type: 'number', defaultValue: 0 },
    { name: 'kg_count', label: 'Кг', type: 'number', defaultValue: 0 },
    { name: 'block_count', label: 'Блоков', type: 'number', defaultValue: 0 },
    { name: 'box_count', label: 'Коробок', type: 'number', defaultValue: 0 },
  ],
};

export const dealerPaymentsConfig: ResourceConfig = {
  title: 'Передача денег дилеру',
  endpoint: '/salesperson-dealer-payments/',
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Дилер', dataIndex: 'dealer_name', hideForRoles: ['dealer'] },
    { title: 'Торговый', dataIndex: 'salesperson_name', hideForRoles: ['salesperson'] },
    { title: 'Сумма', dataIndex: 'amount', render: money },
    {
      title: 'Способ',
      dataIndex: 'payment_method',
      render: (v: string) => {
        const map: Record<string, string> = { cash: 'Наличные', card: 'Карта', bank: 'Счёт' };
        return <Tag>{map[v] || v}</Tag>;
      },
    },
    { title: 'Описание', dataIndex: 'description' },
    { title: 'Дата', dataIndex: 'payment_date', render: dateFmt },
  ],
  filters: [
    {
      name: 'payment_method',
      label: 'Способ',
      type: 'select',
      options: [
        { label: 'Наличные', value: 'cash' },
        { label: 'Карта', value: 'card' },
        { label: 'Счёт', value: 'bank' },
      ],
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
      allowAll: true,
    },
    dateFilter,
  ],
  fields: [
    {
      name: 'payment_method',
      label: 'Способ',
      type: 'select',
      required: true,
      options: [
        { label: 'Наличные', value: 'cash' },
        { label: 'Карта', value: 'card' },
        { label: 'Счёт', value: 'bank' },
      ],
    },
    { name: 'amount', label: 'Сумма', type: 'number', required: true },
    {
      name: 'card_destination',
      label: 'Куда карта',
      type: 'select',
      options: [
        { label: 'На счёт дилера', value: 'bank' },
        { label: 'На карту дилера', value: 'card' },
      ],
      defaultValue: 'bank',
    },
    { name: 'description', label: 'Описание', type: 'textarea' },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      adminOnly: true,
    },
  ],
};

export const dealerMoneyConfig: ResourceConfig = {
  title: 'Деньги дилера',
  endpoint: '/dealer-money/',
  canCreate: false,
  canEdit: false,
  canDelete: false,
  columns: [
    { title: 'Дилер', dataIndex: 'dealer_name' },
    { title: 'Наличные', dataIndex: 'cash_amount', render: money },
    { title: 'Счета', dataIndex: 'bank_amount', render: money },
    { title: 'Карты', dataIndex: 'card_amount', render: money },
    { title: 'От торговых', dataIndex: 'trading_pool', render: money },
    { title: 'Всего', dataIndex: 'total_amount', render: money },
  ],
  filters: [
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
    },
  ],
  fields: [],
};

/** Остатки магазинов: долг нам / мы должны им (из Django ShopBalance) */
export const shopBalancesConfig: ResourceConfig = {
  title: 'Остатки магазинов (долги)',
  endpoint: '/shop-balances/',
  canCreate: false,
  canEdit: false,
  canDelete: false,
  defaultQuery: { latest: '1' },
  showTotal: true,
  totalField: 'debt_amount',
  columns: [
    { title: 'Магазин', dataIndex: 'shop_name' },
    { title: 'Код', dataIndex: 'shop_code' },
    { title: 'Дилер', dataIndex: 'dealer_name', hideForRoles: ['salesperson', 'dealer'] },
    { title: 'Торговый', dataIndex: 'salesperson_name', hideForRoles: ['salesperson'] },
    { title: 'Дата', dataIndex: 'balance_date' },
    {
      title: 'Долг магазина (нам)',
      dataIndex: 'debt_amount',
      render: (v: any) =>
        v && Number(v) > 0 ? (
          <Tag color="red">{money(v)}</Tag>
        ) : (
          money(v)
        ),
    },
    {
      title: 'Мы должны магазину',
      dataIndex: 'credit_amount',
      render: (v: any) =>
        v && Number(v) > 0 ? (
          <Tag color="blue">{money(v)}</Tag>
        ) : (
          money(v)
        ),
    },
    {
      title: 'Статус',
      dataIndex: 'status_label',
      render: (v: string) => {
        if (v === 'Долг магазина') return <Tag color="red">{v}</Tag>;
        if (v === 'Мы должны магазину') return <Tag color="blue">{v}</Tag>;
        return <Tag>{v || '—'}</Tag>;
      },
    },
    { title: 'Доставки (день)', dataIndex: 'deliveries_total', render: money },
    { title: 'Возвраты (день)', dataIndex: 'returns_total', render: money },
    { title: 'Оплаты (день)', dataIndex: 'payments_total', render: money },
  ],
  filters: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
    },
    {
      name: 'salesperson',
      label: 'Торговый',
      type: 'select',
      optionsEndpoint: '/salespeople/',
      hideForRoles: ['salesperson'],
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
    },
    dateFilter,
  ],
  fields: [],
};

export const shopShelvesConfig: ResourceConfig = {
  title: 'Полки магазинов',
  endpoint: '/shop-shelves/',
  canDelete: true,
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Магазин', dataIndex: 'shop_name' },
    { title: 'Дилер', dataIndex: 'dealer_name', hideForRoles: ['dealer', 'salesperson'] },
    { title: 'Название полки', dataIndex: 'name' },
    { title: 'Количество', dataIndex: 'quantity' },
  ],
  filters: [
    { name: 'search', label: 'Поиск', type: 'text', placeholder: 'Название магазина, полки...' },
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
  ],
  fields: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      required: true,
    },
    { name: 'name', label: 'Название полки', required: true },
    { name: 'quantity', label: 'Количество', type: 'number', defaultValue: 0 },
  ],
};

export const shopFridgesConfig: ResourceConfig = {
  title: 'Холодильники магазинов',
  endpoint: '/shop-fridges/',
  canDelete: true,
  columns: [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: 'Магазин', dataIndex: 'shop_name' },
    { title: 'Дилер', dataIndex: 'dealer_name', hideForRoles: ['dealer', 'salesperson'] },
    { title: 'Количество', dataIndex: 'quantity' },
    { title: 'Описание', dataIndex: 'description' },
  ],
  filters: [
    { name: 'search', label: 'Поиск', type: 'text', placeholder: 'Название магазина...' },
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      allowAll: true,
    },
    {
      name: 'dealer',
      label: 'Дилер',
      type: 'select',
      optionsEndpoint: '/dealers/',
      roles: ['admin'],
      allowAll: true,
    },
  ],
  fields: [
    {
      name: 'shop',
      label: 'Магазин',
      type: 'select',
      optionsEndpoint: '/shops/',
      required: true,
    },
    { name: 'quantity', label: 'Количество', type: 'number', defaultValue: 0, required: true },
    { name: 'description', label: 'Описание', type: 'textarea' },
  ],
};
