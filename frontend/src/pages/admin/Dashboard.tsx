import React from 'react';
import {
  DashboardOutlined,
  ShopOutlined,
  TeamOutlined,
  CarOutlined,
  InboxOutlined,
  ShoppingCartOutlined,
  WalletOutlined,
  HomeOutlined,
  SwapOutlined,
  DollarOutlined,
  UserOutlined,
  SafetyCertificateOutlined,
  AuditOutlined,
  SettingOutlined,
  SendOutlined,
} from '@ant-design/icons';
import AppLayout, { NavItem } from '../../components/AppLayout';

const items: NavItem[] = [
  { key: '/admin', icon: <DashboardOutlined />, label: 'Главная' },
  {
    key: 'system',
    icon: <SafetyCertificateOutlined />,
    label: 'Система',
    children: [
      { key: '/admin/users', icon: <UserOutlined />, label: 'Пользователи' },
      { key: '/admin/audit-logs', icon: <AuditOutlined />, label: 'Изменить (Аудит)' },
    ],
  },
  {
    key: 'people',
    icon: <TeamOutlined />,
    label: 'Люди',
    children: [
      { key: '/admin/dealers', icon: <ShopOutlined />, label: 'Дилеры' },
      { key: '/admin/drivers', icon: <CarOutlined />, label: 'Водители' },
    ],
  },
  {
    key: 'stock',
    icon: <InboxOutlined />,
    label: 'Склады и машины',
    children: [
      { key: '/admin/warehouses', icon: <HomeOutlined />, label: 'Склады' },
      { key: '/admin/warehouse-products', label: 'Остатки склада' },
      { key: '/admin/vehicles', icon: <CarOutlined />, label: 'Машины' },
      { key: '/admin/vehicle-products', label: 'Остатки машины' },
      { key: '/admin/vehicle-deliveries', icon: <SendOutlined />, label: 'Отправка на машину' },
    ],
  },
  {
    key: 'trade',
    icon: <ShoppingCartOutlined />,
    label: 'Торговля',
    children: [
      { key: '/admin/shops', icon: <ShopOutlined />, label: 'Магазины' },
      { key: '/admin/shop-balances', icon: <DollarOutlined />, label: 'Остатки магазинов' },
      { key: '/admin/deliveries', label: 'Доставки' },
      { key: '/admin/returns', label: 'Возвраты магазинов' },
      { key: '/admin/vehicle-returns', icon: <SwapOutlined />, label: 'Возврат на склад' },
      { key: '/admin/payments', icon: <WalletOutlined />, label: 'Оплаты магазинов' },
      { key: '/admin/shop-shelves', label: 'Полки магазинов' },
      { key: '/admin/shop-fridges', label: 'Холодильники магазинов' },
    ],
  },
  {
    key: 'finance',
    icon: <DollarOutlined />,
    label: 'Финансы',
    children: [
      { key: '/admin/dealer-money', label: 'Деньги дилеров' },
      { key: '/admin/cash-operations', label: 'Операции с наличными' },
      { key: '/admin/dealer-payments', label: 'Передачи от торговых' },
      { key: '/admin/dealer-balance-reports', label: 'Отчеты баланса' },
      { key: '/admin/dealer-expenses', label: 'Расходы дилеров' },
    ],
  },
  {
    key: 'settings',
    icon: <SettingOutlined />,
    label: 'Настройки',
    children: [
      { key: '/admin/audit-logs', icon: <AuditOutlined />, label: 'Журнал изменений' },
    ],
  },
];

const AdminDashboard: React.FC = () => <AppLayout title="Админ" items={items} />;

export default AdminDashboard;
