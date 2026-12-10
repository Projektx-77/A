import React from 'react';
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { ConfigProvider, Spin } from 'antd';
import ruRU from 'antd/locale/ru_RU';
import Login from './pages/Login';
import AdminDashboard from './pages/admin/Dashboard';
import DealerDashboard from './pages/dealer/Dashboard';
import SalespersonDashboard from './pages/salesperson/Dashboard';
import AdminHome from './pages/admin/DashboardHome';
import DealerHome from './pages/dealer/DashboardHome';
import SalespersonHome from './pages/salesperson/DashboardHome';
import ShopHistory from './pages/dealer/ShopHistory';
import NodeSync from './pages/dealer/NodeSync';
import DealerDetail from './pages/admin/DealerDetail';
import UsersPage from './pages/admin/Users';
import AuditLogsPage from './pages/admin/AuditLogs';
import DealerShopBalances from './pages/dealer/ShopBalances';
import DealerCashOperations from './pages/dealer/CashOperations';
import AdminCashOperations from './pages/admin/CashOperations';
import SalespersonShopBalances from './pages/salesperson/ShopBalances';
import SalespersonVehicleDeliveries from './pages/salesperson/VehicleDeliveries';
import AdminVehicleDeliveries from './pages/admin/VehicleDeliveries';
import DealerVehicleDeliveries from './pages/dealer/VehicleDeliveries';
import ShopBalanceHistory from './pages/resources/ShopBalanceHistory';
import {
  DealersPage,
  SalespeoplePage,
  DriversPage,
  CategoriesPage,
  ProductsPage,
  WarehousesPage,
  VehiclesPage,
  ShopsPage,
  WarehouseProductsPage,
  VehicleProductsPage,
  ShopDeliveriesPage,
  ShopReturnsPage,
  ShopPaymentsPage,
  VehicleReturnsPage,
  DealerPaymentsPage,
  DealerMoneyPage,
  ShopBalancesPage,
  DeliveryPage,
  ReturnDeliveryPage,
  FactoryPaymentPage,
  DealerBalanceReportsPage,
  DealerExpensesPage,
  ShopShelvesPage,
  ShopFridgesPage,
} from './pages/resources';
import { AuthProvider, useAuth } from './contexts/AuthContext';

const RoleRedirect: React.FC = () => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div style={{ display: 'flex', height: '100vh', alignItems: 'center', justifyContent: 'center' }}>
        <Spin size="large" />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={`/${user.role}`} replace />;
};

const ProtectedRoute: React.FC<{ children: React.ReactNode; allowedRole: string }> = ({
  children,
  allowedRole,
}) => {
  const { user, loading } = useAuth();
  const navigate = useNavigate();

  React.useEffect(() => {
    if (!loading && user && user.role !== allowedRole) {
      navigate(`/${user.role}`, { replace: true });
    }
  }, [user, loading, allowedRole, navigate]);

  if (loading) {
    return (
      <div style={{ display: 'flex', height: '100vh', alignItems: 'center', justifyContent: 'center' }}>
        <Spin size="large" />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (user.role !== allowedRole) return null;
  return <>{children}</>;
};

const App: React.FC = () => {
  return (
    <ConfigProvider locale={ruRU}>
      <AuthProvider>
        <BrowserRouter
          future={{
            v7_startTransition: true,
            v7_relativeSplatPath: true,
          }}
        >
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/" element={<RoleRedirect />} />

            <Route
              path="/admin/*"
              element={
                <ProtectedRoute allowedRole="admin">
                  <AdminDashboard />
                </ProtectedRoute>
              }
            >
              <Route index element={<AdminHome />} />
              <Route path="dealers" element={<DealersPage />} />
              <Route path="dealer/:id" element={<DealerDetail />} />
              <Route path="salespeople" element={<SalespeoplePage />} />
              <Route path="drivers" element={<DriversPage />} />
              <Route path="categories" element={<CategoriesPage />} />
              <Route path="products" element={<ProductsPage />} />
              <Route path="warehouses" element={<WarehousesPage />} />
              <Route path="warehouse-products" element={<WarehouseProductsPage />} />
              <Route path="vehicles" element={<VehiclesPage />} />
              <Route path="vehicle-products" element={<VehicleProductsPage />} />
              <Route path="vehicle-deliveries" element={<AdminVehicleDeliveries />} />
              <Route path="shops" element={<ShopsPage />} />
              <Route path="deliveries" element={<ShopDeliveriesPage />} />
              <Route path="returns" element={<ShopReturnsPage />} />
              <Route path="vehicle-returns" element={<VehicleReturnsPage />} />
              <Route path="payments" element={<ShopPaymentsPage />} />
              <Route path="shop-balances" element={<ShopBalancesPage />} />
              <Route path="shop-balance-history/:shopId" element={<ShopBalanceHistory />} />
              <Route path="dealer-money" element={<DealerMoneyPage />} />
              <Route path="dealer-payments" element={<DealerPaymentsPage />} />
              <Route path="dealer-balance-reports" element={<DealerBalanceReportsPage />} />
              <Route path="dealer-expenses" element={<DealerExpensesPage />} />
              <Route path="cash-operations" element={<AdminCashOperations />} />
              <Route path="shop-shelves" element={<ShopShelvesPage />} />
              <Route path="shop-fridges" element={<ShopFridgesPage />} />
              <Route path="users" element={<UsersPage />} />
              <Route path="audit-logs" element={<AuditLogsPage />} />
            </Route>

            <Route path="/dealer/*"
              element={
                <ProtectedRoute allowedRole="dealer">
                  <DealerDashboard />
                </ProtectedRoute>
              }
            >
              <Route index element={<DealerHome />} />
              <Route path="sync" element={<NodeSync />} />
              <Route path="phone-data" element={<Navigate to="/dealer/sync" replace />} />
              <Route path="salespeople" element={<SalespeoplePage />} />
              <Route path="drivers" element={<DriversPage />} />
              <Route path="products" element={<ProductsPage />} />
              <Route path="warehouses" element={<WarehousesPage />} />
              <Route path="warehouse-products" element={<WarehouseProductsPage />} />
              <Route path="vehicles" element={<VehiclesPage />} />
              <Route path="vehicle-products" element={<VehicleProductsPage />} />
              <Route path="vehicle-deliveries" element={<DealerVehicleDeliveries />} />
              <Route path="shops" element={<ShopsPage />} />
              <Route path="shop-history" element={<ShopHistory />} />
              <Route path="factory-delivery" element={<DeliveryPage />} />
              <Route path="factory-return" element={<ReturnDeliveryPage />} />
              <Route path="factory-payment" element={<FactoryPaymentPage />} />
              <Route path="deliveries" element={<ShopDeliveriesPage />} />
              <Route path="returns" element={<ShopReturnsPage />} />
              <Route path="vehicle-returns" element={<VehicleReturnsPage />} />
              <Route path="payments" element={<ShopPaymentsPage />} />
              <Route path="shop-balances" element={<DealerShopBalances />} />
              <Route path="cash-operations" element={<DealerCashOperations />} />
              <Route path="shop-balance-history/:shopId" element={<ShopBalanceHistory />} />
              <Route path="dealer-money" element={<DealerMoneyPage />} />
              <Route path="dealer-payments" element={<DealerPaymentsPage />} />
              <Route path="dealer-balance-reports" element={<DealerBalanceReportsPage />} />
              <Route path="dealer-expenses" element={<DealerExpensesPage />} />
              <Route path="shop-shelves" element={<ShopShelvesPage />} />
              <Route path="shop-fridges" element={<ShopFridgesPage />} />
            </Route>

            <Route
              path="/salesperson/*"
              element={
                <ProtectedRoute allowedRole="salesperson">
                  <SalespersonDashboard />
                </ProtectedRoute>
              }
            >
              <Route index element={<SalespersonHome />} />
              <Route path="warehouse" element={<WarehouseProductsPage />} />
              <Route path="vehicle" element={<VehicleProductsPage />} />
              <Route path="shops" element={<ShopsPage />} />
              <Route path="deliveries" element={<ShopDeliveriesPage />} />
              <Route path="vehicle-deliveries" element={<SalespersonVehicleDeliveries />} />
              <Route path="returns" element={<ShopReturnsPage />} />
              <Route path="vehicle-returns" element={<VehicleReturnsPage />} />
              <Route path="payments" element={<ShopPaymentsPage />} />
              <Route path="shop-balances" element={<SalespersonShopBalances />} />
              <Route path="shop-balance-history/:shopId" element={<ShopBalanceHistory />} />
              <Route path="pay-dealer" element={<DealerPaymentsPage />} />
              <Route path="shop-shelves" element={<ShopShelvesPage />} />
              <Route path="shop-fridges" element={<ShopFridgesPage />} />
            </Route>

            <Route path="*" element={<RoleRedirect />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ConfigProvider>
  );
};

export default App;
