from django.urls import path, include
from . import views
from .views import DealerLoginView
from rest_framework.routers import DefaultRouter
from .api_endpoints import (
    WarehouseProductViewSet, VehicleProductViewSet, ShopViewSet,
    ShopDeliveryViewSet, ShopReturnViewSet, ShopPaymentViewSet,
    DealerViewSet, SalespersonViewSet, DriverViewSet,
    WarehouseViewSet, ProductViewSet, VehicleViewSet, CategoryViewSet,
    VehicleReturnViewSet, VehicleDeliveryViewSet, SalespersonDealerPaymentViewSet, DealerMoneyViewSet,
    ShopBalanceViewSet, DeliveryViewSet, ReturnDeliveryViewSet, FactoryPaymentViewSet, FactoryDebtViewSet,
    DealerBalanceReportViewSet, ShopShelfViewSet, ShopFridgeViewSet,
    UserViewSet, AuditLogViewSet, DealerExpenseViewSet,
    AccountWithdrawalViewSet, AccountDepositViewSet,
    login_view, user_info, admin_stats, dealer_stats, salesperson_stats,
    shop_balance_history, warehouse_balance_by_date, vehicle_balance_by_date,
    shop_balance_by_date,
)

from rest_framework_simplejwt.views import TokenRefreshView
from .sync_api import health, sync_push, sync_pull
from .node_api import (
    sync_replay, sync_snapshot, node_status, node_sync_now, node_login, node_journal_action,
)

app_name = 'glawnoe'

router = DefaultRouter()
router.register(r'dealers', DealerViewSet, basename='dealers')
router.register(r'salespeople', SalespersonViewSet, basename='salespeople')
router.register(r'drivers', DriverViewSet, basename='drivers')
router.register(r'warehouses', WarehouseViewSet, basename='warehouses')
router.register(r'products', ProductViewSet, basename='products')
router.register(r'categories', CategoryViewSet, basename='categories')
router.register(r'vehicles', VehicleViewSet, basename='vehicles')
router.register(r'warehouse-products', WarehouseProductViewSet, basename='warehouse-products')
router.register(r'vehicle-products', VehicleProductViewSet, basename='vehicle-products')
router.register(r'shops', ShopViewSet, basename='shops')
router.register(r'shop-deliveries', ShopDeliveryViewSet, basename='shop-deliveries')
router.register(r'shop-returns', ShopReturnViewSet, basename='shop-returns')
router.register(r'shop-payments', ShopPaymentViewSet, basename='shop-payments')
router.register(r'vehicle-returns', VehicleReturnViewSet, basename='vehicle-returns')
router.register(r'vehicle-deliveries', VehicleDeliveryViewSet, basename='vehicle-deliveries')
router.register(r'salesperson-dealer-payments', SalespersonDealerPaymentViewSet, basename='salesperson-dealer-payments')
router.register(r'dealer-money', DealerMoneyViewSet, basename='dealer-money')
router.register(r'account-withdrawals', AccountWithdrawalViewSet, basename='account-withdrawals')
router.register(r'account-deposits', AccountDepositViewSet, basename='account-deposits')
router.register(r'shop-balances', ShopBalanceViewSet, basename='shop-balances')
router.register(r'deliveries', DeliveryViewSet, basename='deliveries')
router.register(r'return-deliveries', ReturnDeliveryViewSet, basename='return-deliveries')
router.register(r'factory-payments', FactoryPaymentViewSet, basename='factory-payments')
router.register(r'factory-debt', FactoryDebtViewSet, basename='factory-debt')
router.register(r'dealer-balance-reports', DealerBalanceReportViewSet, basename='dealer-balance-reports')
router.register(r'expenses', DealerExpenseViewSet, basename='expenses')
router.register(r'shop-shelves', ShopShelfViewSet, basename='shop-shelves')
router.register(r'shop-fridges', ShopFridgeViewSet, basename='shop-fridges')
router.register(r'users', UserViewSet, basename='users')
router.register(r'audit-logs', AuditLogViewSet, basename='audit-logs')

urlpatterns = [
    path('api/product/<int:product_id>/', views.product_data_by_id, name='product_data_by_id'),
    path('api/warehouse-product/', views.warehouse_product_api, name='warehouse_product_api'),
    path('api/get_product_data/', views.get_product_data, name='get_product_data'),
    path('get_vehicle_products/<int:vehicle_id>/', views.get_vehicle_products, name='get_vehicle_products'),
    path('test/', views.test_view, name='test_view'),
    path('get-next-shop-code/', views.get_next_shop_code, name='get_next_shop_code'),
    path('api/shop/get-code/<int:shop_id>/', views.get_shop_code, name='get_shop_code'),
    path('api/shop-return/get-code/<int:shop_id>/', views.get_shop_code, name='get_shop_return_code'),
    path('shoppayment/get_shop_info/<int:shop_id>/', views.get_shop_info, name='get_shop_info'),
    path('api/shop-balances/<int:shop_id>/history/', shop_balance_history, name='shop_balance_history'),

    # Flutter legacy
    path('api/login/', DealerLoginView.as_view(), name='dealer_login'),

    # Expenses
    path('api/expense-types/', views.ExpenseTypeListCreateView.as_view(), name='expense_types'),
    path('api/expenses/', views.DealerExpenseListCreateView.as_view(), name='dealer_expenses'),
    path('api/account-withdrawals/', views.AccountWithdrawalListCreateView.as_view(), name='account_withdrawals'),
    path('api/account-deposits/', views.AccountDepositListCreateView.as_view(), name='account_deposits'),

    # Auth & stats
    path('api/token/', login_view, name='api_token'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='api_token_refresh'),

    # Мобильное приложение: проверка сервера и синхронизация
    path('api/health/', health, name='api_health'),
    path('api/sync/push/', sync_push, name='sync_push'),
    path('api/sync/pull/', sync_pull, name='sync_pull'),

    # Сервер дилера ↔ центральный сервер
    path('api/sync/replay/', sync_replay, name='sync_replay'),
    path('api/sync/snapshot/', sync_snapshot, name='sync_snapshot'),
    path('api/node/status/', node_status, name='node_status'),
    path('api/node/sync-now/', node_sync_now, name='node_sync_now'),
    path('api/node/login/', node_login, name='node_login'),
    path('api/node/journal/<int:pk>/<str:action>/', node_journal_action, name='node_journal_action'),
    path('api/user/', user_info, name='user_info'),
    path('api/admin/stats/', admin_stats, name='admin_stats'),
    path('api/dealer/stats/', dealer_stats, name='dealer_stats'),
    path('api/salesperson/stats/', salesperson_stats, name='salesperson_stats'),
    path('api/warehouse-balance-by-date/', warehouse_balance_by_date, name='warehouse_balance_by_date'),
    path('api/vehicle-balance-by-date/', vehicle_balance_by_date, name='vehicle_balance_by_date'),
    path('api/shop-balance-by-date/', shop_balance_by_date, name='shop_balance_by_date'),

    # CRUD API
    path('api/', include(router.urls)),
]
