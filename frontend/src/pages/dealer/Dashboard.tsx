import React from 'react';
import {
  DashboardOutlined,
  ShopOutlined,
  CarOutlined,
  InboxOutlined,
  ShoppingCartOutlined,
  WalletOutlined,
  HomeOutlined,
  DollarOutlined,
  SwapOutlined,
  EyeOutlined,
  ImportOutlined,
  ExportOutlined,
  SendOutlined,
  UndoOutlined,
  CloudSyncOutlined,
} from '@ant-design/icons';
import AppLayout, { NavItem } from '../../components/AppLayout';

const items: NavItem[] = [
  { key: '/dealer', icon: <DashboardOutlined />, label: 'Главная' },
  { key: '/dealer/sync', icon: <CloudSyncOutlined />, label: 'Синхронизация' },
  {
    key: 'stock',
    icon: <InboxOutlined />,
    label: 'Склады и машины',
    children: [
      { key: '/dealer/warehouses', icon: <HomeOutlined />, label: 'Склады' },
      { key: '/dealer/warehouse-products', label: 'Остатки склада' },
      { key: '/dealer/vehicles', icon: <CarOutlined />, label: 'Машины' },
      { key: '/dealer/vehicle-products', label: 'Остатки машины' },
      { key: '/dealer/vehicle-deliveries', icon: <SendOutlined />, label: 'Отправка на машину' },
    ],
  },
  {
    key: 'trade',
    icon: <ShoppingCartOutlined />,
    label: 'Торговля',
    children: [
      { key: '/dealer/shops', icon: <ShopOutlined />, label: 'Магазины' },
      { key: '/dealer/shop-balances', icon: <DollarOutlined />, label: 'Остатки магазинов' },
      { key: '/dealer/shop-history', icon: <EyeOutlined />, label: 'История магазинов' },
      { key: '/dealer/deliveries', label: 'Доставки' },
      { key: '/dealer/returns', label: 'Возвраты' },
      { key: '/dealer/vehicle-returns', icon: <SwapOutlined />, label: 'Возврат на склад' },
      { key: '/dealer/payments', icon: <WalletOutlined />, label: 'Оплаты магазинов' },
      { key: '/dealer/shop-shelves', label: 'Полки магазинов' },
      { key: '/dealer/shop-fridges', label: 'Холодильники магазинов' },
    ],
  },
  {
    key: 'factory',
    icon: <ImportOutlined />,
    label: 'Завод',
    children: [
      { key: '/dealer/factory-delivery', icon: <ImportOutlined />, label: 'Получить товар' },
      { key: '/dealer/factory-return', icon: <UndoOutlined />, label: 'Возврат на завод' },
      { key: '/dealer/factory-payment', icon: <ExportOutlined />, label: 'Отправить деньги' },
    ],
  },
  {
    key: 'finance',
    icon: <DollarOutlined />,
    label: 'Финансы',
    children: [
      { key: '/dealer/dealer-money', label: 'Мои деньги' },
      { key: '/dealer/cash-operations', label: 'Операции с наличными' },
      { key: '/dealer/dealer-payments', label: 'От торговых' },
      { key: '/dealer/dealer-balance-reports', label: 'Отчеты баланса' },
      { key: '/dealer/dealer-expenses', label: 'Расходы' },
    ],
  },
];

const DealerDashboard: React.FC = () => <AppLayout title="Дилер" items={items} syncPath="/dealer/sync" />;

export default DealerDashboard;
