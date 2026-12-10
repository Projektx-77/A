import React from 'react';
import ResourcePage from '../../components/ResourcePage';
import * as configs from './configs';
import DealerBalanceReports from './DealerBalanceReports';
import DealerExpenses from './DealerExpenses';
import ShopBalances from './../admin/ShopBalances';

const make = (config: any) => {
  const Page: React.FC = () => <ResourcePage config={config} />;
  return Page;
};

export const DealersPage = make(configs.dealersConfig);
export const SalespeoplePage = make(configs.salespeopleConfig);
export const DriversPage = make(configs.driversConfig);
export const CategoriesPage = make(configs.categoriesConfig);
export const ProductsPage = make(configs.productsConfig);
export const WarehousesPage = make(configs.warehousesConfig);
export const VehiclesPage = make(configs.vehiclesConfig);
export const ShopsPage = make(configs.shopsConfig);
export const WarehouseProductsPage = make(configs.warehouseProductsConfig);
export const VehicleProductsPage = make(configs.vehicleProductsConfig);
export const ShopDeliveriesPage = make(configs.shopDeliveriesConfig);
export const ShopReturnsPage = make(configs.shopReturnsConfig);
export const ShopPaymentsPage = make(configs.shopPaymentsConfig);
export const VehicleReturnsPage = make(configs.vehicleReturnsConfig);
export const DealerPaymentsPage = make(configs.dealerPaymentsConfig);
export const DealerMoneyPage = make(configs.dealerMoneyConfig);
export const ShopBalancesPage = ShopBalances;
export const DeliveryPage = make(configs.deliveryConfig);
export const ReturnDeliveryPage = make(configs.returnDeliveryConfig);
export const FactoryPaymentPage = make(configs.factoryPaymentConfig);
export const DealerBalanceReportsPage = DealerBalanceReports;
export const DealerExpensesPage = DealerExpenses;
export const ShopShelvesPage = make(configs.shopShelvesConfig);
export const ShopFridgesPage = make(configs.shopFridgesConfig);
export { default as UsersPage } from './../admin/Users';
export { default as AuditLogsPage } from './../admin/AuditLogs';
