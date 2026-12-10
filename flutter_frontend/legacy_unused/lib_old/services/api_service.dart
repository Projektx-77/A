import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'auth_service.dart';
import '../core/config/api_config.dart';

class ApiService with ChangeNotifier {
  final _baseUrl = '${ApiConfig.baseUrl}/api';
  
  // Generic GET request with query parameters
  Future<Map<String, dynamic>> get(String endpoint, {Map<String, dynamic>? queryParams}) async {
    final authService = AuthService();
    var uri = Uri.parse('$_baseUrl$endpoint');
    
    if (queryParams != null && queryParams.isNotEmpty) {
      uri = uri.replace(queryParameters: queryParams);
    }
    
    final response = await http.get(
      uri,
      headers: {
        'Content-Type': 'application/json',
        'Authorization': authService.getAuthHeader(),
      },
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('GET request failed: ${response.statusCode} - ${response.body}');
    }
  }

  // Generic POST request
  Future<Map<String, dynamic>> post(String endpoint, Map<String, dynamic> data) async {
    final authService = AuthService();
    final response = await http.post(
      Uri.parse('$_baseUrl$endpoint'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': authService.getAuthHeader(),
      },
      body: jsonEncode(data),
    );

    if (response.statusCode == 201 || response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('POST request failed: ${response.statusCode} - ${response.body}');
    }
  }

  // Generic PUT request
  Future<Map<String, dynamic>> put(String endpoint, Map<String, dynamic> data) async {
    final authService = AuthService();
    final response = await http.put(
      Uri.parse('$_baseUrl$endpoint'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': authService.getAuthHeader(),
      },
      body: jsonEncode(data),
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('PUT request failed: ${response.statusCode} - ${response.body}');
    }
  }

  // Generic DELETE request
  Future<bool> delete(String endpoint) async {
    final authService = AuthService();
    final response = await http.delete(
      Uri.parse('$_baseUrl$endpoint'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': authService.getAuthHeader(),
      },
    );

    return response.statusCode == 204 || response.statusCode == 200;
  }

  // Authentication
  Future<Map<String, dynamic>> login(String username, String password) async {
    final response = await http.post(
      Uri.parse('$_baseUrl/token/'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'username': username, 'password': password}),
    );

    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    } else {
      throw Exception('Login failed: ${response.statusCode} - ${response.body}');
    }
  }

  Future<Map<String, dynamic>> getUserInfo() async {
    return await get('/user/');
  }

  // Dealers
  Future<List<dynamic>> getDealers({Map<String, dynamic>? filters}) async {
    final data = await get('/dealers/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> getDealer(int id) async {
    return await get('/dealers/$id/');
  }

  Future<Map<String, dynamic>> createDealer(Map<String, dynamic> data) async {
    return await post('/dealers/', data);
  }

  Future<Map<String, dynamic>> updateDealer(int id, Map<String, dynamic> data) async {
    return await put('/dealers/$id/', data);
  }

  Future<bool> deleteDealer(int id) async {
    return await delete('/dealers/$id/');
  }

  // Salespeople
  Future<List<dynamic>> getSalespeople({Map<String, dynamic>? filters}) async {
    final data = await get('/salespeople/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> getSalesperson(int id) async {
    return await get('/salespeople/$id/');
  }

  Future<Map<String, dynamic>> createSalesperson(Map<String, dynamic> data) async {
    return await post('/salespeople/', data);
  }

  Future<Map<String, dynamic>> updateSalesperson(int id, Map<String, dynamic> data) async {
    return await put('/salespeople/$id/', data);
  }

  Future<bool> deleteSalesperson(int id) async {
    return await delete('/salespeople/$id/');
  }

  // Drivers
  Future<List<dynamic>> getDrivers({Map<String, dynamic>? filters}) async {
    final data = await get('/drivers/', queryParams: filters);
    return data['results'] ?? data;
  }

  // Warehouses
  Future<List<dynamic>> getWarehouses({Map<String, dynamic>? filters}) async {
    final data = await get('/warehouses/', queryParams: filters);
    return data['results'] ?? data;
  }

  // Products
  Future<List<dynamic>> getProducts({Map<String, dynamic>? filters}) async {
    final data = await get('/products/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> getProduct(int id) async {
    return await get('/products/$id/');
  }

  Future<Map<String, dynamic>> getProductData(int productId) async {
    return await get('/product/$productId/');
  }

  // Categories
  Future<List<dynamic>> getCategories() async {
    final data = await get('/categories/');
    return data['results'] ?? data;
  }

  // Vehicles
  Future<List<dynamic>> getVehicles({Map<String, dynamic>? filters}) async {
    final data = await get('/vehicles/', queryParams: filters);
    return data['results'] ?? data;
  }

  // Shops
  Future<List<dynamic>> getShops({Map<String, dynamic>? filters}) async {
    final data = await get('/shops/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> getShop(int id) async {
    return await get('/shops/$id/');
  }

  Future<Map<String, dynamic>> getShopCode(int shopId) async {
    return await get('/shop/get-code/$shopId/');
  }

  Future<Map<String, dynamic>> getShopInfo(int shopId) async {
    return await get('/shop/get-info/$shopId/');
  }

  Future<Map<String, dynamic>> getNextShopCode() async {
    return await get('/get-next-shop-code/');
  }

  // Warehouse Products
  Future<List<dynamic>> getWarehouseProducts({Map<String, dynamic>? filters}) async {
    final data = await get('/warehouse-products/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> getWarehouseProductApi(int warehouseId, int productId) async {
    return await get('/warehouse-product/', queryParams: {
      'warehouse_id': warehouseId,
      'product_id': productId,
    });
  }

  // Vehicle Products
  Future<List<dynamic>> getVehicleProducts({Map<String, dynamic>? filters}) async {
    final data = await get('/vehicle-products/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<List<dynamic>> getVehicleProductsByVehicle(int vehicleId) async {
    final response = await http.get(
      Uri.parse('$_baseUrl/get_vehicle_products/$vehicleId/'),
      headers: {
        'Content-Type': 'application/json',
        'Authorization': AuthService().getAuthHeader(),
      },
    );
    
    if (response.statusCode == 200) {
      return jsonDecode(response.body)['products'] ?? [];
    } else {
      throw Exception('Failed to get vehicle products: ${response.statusCode}');
    }
  }

  // Shop Deliveries
  Future<List<dynamic>> getShopDeliveries({Map<String, dynamic>? filters}) async {
    final data = await get('/shop-deliveries/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createShopDelivery(Map<String, dynamic> data) async {
    return await post('/shop-deliveries/', data);
  }

  // Shop Returns
  Future<List<dynamic>> getShopReturns({Map<String, dynamic>? filters}) async {
    final data = await get('/shop-returns/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createShopReturn(Map<String, dynamic> data) async {
    return await post('/shop-returns/', data);
  }

  // Shop Payments
  Future<List<dynamic>> getShopPayments({Map<String, dynamic>? filters}) async {
    final data = await get('/shop-payments/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createShopPayment(Map<String, dynamic> data) async {
    return await post('/shop-payments/', data);
  }

  // Vehicle Returns
  Future<List<dynamic>> getVehicleReturns({Map<String, dynamic>? filters}) async {
    final data = await get('/vehicle-returns/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createVehicleReturn(Map<String, dynamic> data) async {
    return await post('/vehicle-returns/', data);
  }

  // Vehicle Deliveries
  Future<List<dynamic>> getVehicleDeliveries({Map<String, dynamic>? filters}) async {
    final data = await get('/vehicle-deliveries/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createVehicleDelivery(Map<String, dynamic> data) async {
    return await post('/vehicle-deliveries/', data);
  }

  // Salesperson Dealer Payments
  Future<List<dynamic>> getSalespersonDealerPayments({Map<String, dynamic>? filters}) async {
    final data = await get('/salesperson-dealer-payments/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createSalespersonDealerPayment(Map<String, dynamic> data) async {
    return await post('/salesperson-dealer-payments/', data);
  }

  // Dealer Money
  Future<List<dynamic>> getDealerMoney({Map<String, dynamic>? filters}) async {
    final data = await get('/dealer-money/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> getDealerMoneyDetail() async {
    return await get('/dealer-money/');
  }

  // Account Withdrawals
  Future<List<dynamic>> getAccountWithdrawals({Map<String, dynamic>? filters}) async {
    final data = await get('/account-withdrawals/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createAccountWithdrawal(Map<String, dynamic> data) async {
    return await post('/account-withdrawals/', data);
  }

  // Account Deposits
  Future<List<dynamic>> getAccountDeposits({Map<String, dynamic>? filters}) async {
    final data = await get('/account-deposits/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createAccountDeposit(Map<String, dynamic> data) async {
    return await post('/account-deposits/', data);
  }

  // Expenses
  Future<List<dynamic>> getExpenses({Map<String, dynamic>? filters}) async {
    final data = await get('/expenses/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createExpense(Map<String, dynamic> data) async {
    return await post('/expenses/', data);
  }

  // Expense Types
  Future<List<dynamic>> getExpenseTypes() async {
    final data = await get('/expense-types/');
    return data;
  }

  Future<Map<String, dynamic>> createExpenseType(Map<String, dynamic> data) async {
    return await post('/expense-types/', data);
  }

  // Shop Balances
  Future<List<dynamic>> getShopBalances({Map<String, dynamic>? filters}) async {
    final data = await get('/shop-balances/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> getShopBalanceHistory(int shopId) async {
    return await get('/shop-balances/$shopId/history/');
  }

  // Deliveries
  Future<List<dynamic>> getDeliveries({Map<String, dynamic>? filters}) async {
    final data = await get('/deliveries/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createDelivery(Map<String, dynamic> data) async {
    return await post('/deliveries/', data);
  }

  // Return Deliveries
  Future<List<dynamic>> getReturnDeliveries({Map<String, dynamic>? filters}) async {
    final data = await get('/return-deliveries/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createReturnDelivery(Map<String, dynamic> data) async {
    return await post('/return-deliveries/', data);
  }

  // Factory Payments
  Future<List<dynamic>> getFactoryPayments({Map<String, dynamic>? filters}) async {
    final data = await get('/factory-payments/', queryParams: filters);
    return data['results'] ?? data;
  }

  Future<Map<String, dynamic>> createFactoryPayment(Map<String, dynamic> data) async {
    return await post('/factory-payments/', data);
  }

  // Factory Debt
  Future<List<dynamic>> getFactoryDebt({Map<String, dynamic>? filters}) async {
    final data = await get('/factory-debt/', queryParams: filters);
    return data['results'] ?? data;
  }

  // Shop Shelves
  Future<List<dynamic>> getShopShelves({Map<String, dynamic>? filters}) async {
    final data = await get('/shop-shelves/', queryParams: filters);
    return data['results'] ?? data;
  }

  // Shop Fridges
  Future<List<dynamic>> getShopFridges({Map<String, dynamic>? filters}) async {
    final data = await get('/shop-fridges/', queryParams: filters);
    return data['results'] ?? data;
  }

  // Users
  Future<List<dynamic>> getUsers({Map<String, dynamic>? filters}) async {
    final data = await get('/users/', queryParams: filters);
    return data['results'] ?? data;
  }

  // Audit Logs
  Future<List<dynamic>> getAuditLogs({Map<String, dynamic>? filters}) async {
    final data = await get('/audit-logs/', queryParams: filters);
    return data['results'] ?? data;
  }

  // Stats
  Future<Map<String, dynamic>> getAdminStats() async {
    return await get('/admin/stats/');
  }

  Future<Map<String, dynamic>> getDealerStats() async {
    return await get('/dealer/stats/');
  }

  Future<Map<String, dynamic>> getSalespersonStats() async {
    return await get('/salesperson/stats/');
  }

  // Balance by date endpoints
  Future<Map<String, dynamic>> getWarehouseBalanceByDate(String date) async {
    return await get('/warehouse-balance-by-date/', queryParams: {'date': date});
  }

  Future<Map<String, dynamic>> getVehicleBalanceByDate(String date) async {
    return await get('/vehicle-balance-by-date/', queryParams: {'date': date});
  }

  Future<Map<String, dynamic>> getShopBalanceByDate(String date) async {
    return await get('/shop-balance-by-date/', queryParams: {'date': date});
  }

  // Test endpoint
  Future<Map<String, dynamic>> testConnection() async {
    return await get('/test/');
  }
}
