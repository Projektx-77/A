import React from 'react';
import {
  DashboardOutlined,
  InboxOutlined,
  CarOutlined,
  ShopOutlined,
  ShoppingCartOutlined,
  ArrowLeftOutlined,
  WalletOutlined,
  SwapOutlined,
  DollarOutlined,
  SendOutlined,
} from '@ant-design/icons';
import AppLayout, { NavItem } from '../../components/AppLayout';

const items: NavItem[] = [
  { key: '/salesperson', icon: <DashboardOutlined />, label: 'Главная' },
  { key: '/salesperson/warehouse', icon: <InboxOutlined />, label: 'Склад' },
  { key: '/salesperson/vehicle', icon: <CarOutlined />, label: 'Машина' },
  { key: '/salesperson/vehicle-deliveries', icon: <SendOutlined />, label: 'Отправка на машину' },
  { key: '/salesperson/shops', icon: <ShopOutlined />, label: 'Магазины' },
  { key: '/salesperson/shop-balances', icon: <DollarOutlined />, label: 'Остатки магазинов' },
  { key: '/salesperson/deliveries', icon: <ShoppingCartOutlined />, label: 'Доставка в магазин' },
  { key: '/salesperson/returns', icon: <ArrowLeftOutlined />, label: 'Возврат от магазина' },
  { key: '/salesperson/vehicle-returns', icon: <SwapOutlined />, label: 'Возврат на склад' },
  { key: '/salesperson/payments', icon: <WalletOutlined />, label: 'Оплата от магазина' },
  { key: '/salesperson/pay-dealer', icon: <DollarOutlined />, label: 'Деньги дилеру' },
  { key: '/salesperson/shop-shelves', icon: <InboxOutlined />, label: 'Полки магазинов' },
  { key: '/salesperson/shop-fridges', icon: <InboxOutlined />, label: 'Холодильники магазинов' },
];

const SalespersonDashboard: React.FC = () => <AppLayout title="Торговый" items={items} />;

export default SalespersonDashboard;
