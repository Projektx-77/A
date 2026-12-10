import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../core/database/local_database.dart';
import '../core/services/sync_service.dart';
import '../core/services/network_service.dart';
import '../models/offline_models.dart';
import '../services/offline_auth_service.dart';
import '../core/config/api_config.dart';

class OfflineApiService with ChangeNotifier {
  final LocalDatabase _db = LocalDatabase();
  final SyncService _syncService = SyncService();
  final NetworkService _networkService = NetworkService();

  String? _baseUrl;
  bool _isOnline = true;

  // Cached local data
  List<Map<String, dynamic>> _localWarehouseItems = [];
  List<Map<String, dynamic>> _localShops = [];
  List<Map<String, dynamic>> _localDeliveries = [];
  List<Map<String, dynamic>> _localReturns = [];
  List<Map<String, dynamic>> _localPayments = [];
  List<Map<String, dynamic>> _localVehicles = [];
  List<Map<String, dynamic>> _localDealerPayments = [];
  int _pendingOperationsCount = 0;
  Map<String, dynamic> _statistics = {};

  // Server data
  List<Map<String, dynamic>> _shops = [];
  List<Map<String, dynamic>> _deliveries = [];
  List<Map<String, dynamic>> _returns = [];
  List<Map<String, dynamic>> _payments = [];
  List<Map<String, dynamic>> _vehicleProducts = [];
  List<Map<String, dynamic>> _shopBalances = [];
  List<Map<String, dynamic>> _warehouseProducts = [];
  List<Map<String, dynamic>> _dealerPayments = [];

  // Getters for server data
  List<Map<String, dynamic>> get shops => _shops;
  List<Map<String, dynamic>> get deliveries => _deliveries;
  List<Map<String, dynamic>> get returns => _returns;
  List<Map<String, dynamic>> get payments => _payments;
  List<Map<String, dynamic>> get vehicleProducts => _vehicleProducts;
  List<Map<String, dynamic>> get shopBalances => _shopBalances;
  List<Map<String, dynamic>> get warehouseProducts => _warehouseProducts;
  List<Map<String, dynamic>> get dealerPayments => _dealerPayments;

  OfflineApiService() {
    _baseUrl = '${ApiConfig.baseUrl}/api';
    _checkConnectivity();
  }

  bool get isOnline => _isOnline;
  String? get baseUrl => _baseUrl;

  // Load all local data into cache
  Future<void> loadLocalData() async {
    _localWarehouseItems = await _db.query('warehouse_items');
    _localShops = await _db.query('shops');
    _localDeliveries = await _db.query('shop_deliveries');
    _localReturns = await _db.query('shop_returns');
    _localPayments = await _db.query('shop_payments');
    _localVehicles = await _db.query('vehicle_returns');
    _localDealerPayments = await _db.query('salesperson_dealer_payments');
    _pendingOperationsCount = (await _db.getPendingSyncItems()).length;
    _statistics = await _loadStatistics();
    notifyListeners();
  }

  // Fetch data from Django API
  Future<void> fetchDataFromServer() async {
    if (!_isOnline || _baseUrl == null) return;
    try {
      final authService = OfflineAuthService();
      final headers = {'Content-Type': 'application/json', 'Authorization': authService.getAuthHeader()};

      // Fetch shops
      final shopsRes = await http.get(Uri.parse('$_baseUrl/shops/'), headers: headers).timeout(const Duration(seconds: 10));
      if (shopsRes.statusCode == 200) {
        _shops = (jsonDecode(shopsRes.body) as List).map((e) => Map<String, dynamic>.from(e)).toList();
      }

      // Fetch shop deliveries
      final deliveriesRes = await http.get(Uri.parse('$_baseUrl/shop-deliveries/'), headers: headers).timeout(const Duration(seconds: 10));
      if (deliveriesRes.statusCode == 200) {
        _deliveries = (jsonDecode(deliveriesRes.body) as List).map((e) => Map<String, dynamic>.from(e)).toList();
      }

      // Fetch shop returns
      final returnsRes = await http.get(Uri.parse('$_baseUrl/shop-returns/'), headers: headers).timeout(const Duration(seconds: 10));
      if (returnsRes.statusCode == 200) {
        _returns = (jsonDecode(returnsRes.body) as List).map((e) => Map<String, dynamic>.from(e)).toList();
      }

      // Fetch shop payments
      final paymentsRes = await http.get(Uri.parse('$_baseUrl/shop-payments/'), headers: headers).timeout(const Duration(seconds: 10));
      if (paymentsRes.statusCode == 200) {
        _payments = (jsonDecode(paymentsRes.body) as List).map((e) => Map<String, dynamic>.from(e)).toList();
      }

      // Fetch vehicle products
      final vehicleRes = await http.get(Uri.parse('$_baseUrl/vehicle-products/'), headers: headers).timeout(const Duration(seconds: 10));
      if (vehicleRes.statusCode == 200) {
        _vehicleProducts = (jsonDecode(vehicleRes.body) as List).map((e) => Map<String, dynamic>.from(e)).toList();
      }

      // Fetch shop balances
      final balancesRes = await http.get(Uri.parse('$_baseUrl/shop-balances/'), headers: headers).timeout(const Duration(seconds: 10));
      if (balancesRes.statusCode == 200) {
        _shopBalances = (jsonDecode(balancesRes.body) as List).map((e) => Map<String, dynamic>.from(e)).toList();
      }

      // Fetch warehouse products
      final warehouseRes = await http.get(Uri.parse('$_baseUrl/warehouse-products/'), headers: headers).timeout(const Duration(seconds: 10));
      if (warehouseRes.statusCode == 200) {
        _warehouseProducts = (jsonDecode(warehouseRes.body) as List).map((e) => Map<String, dynamic>.from(e)).toList();
      }

      // Fetch dealer payments
      final dealerPayRes = await http.get(Uri.parse('$_baseUrl/salesperson-dealer-payments/'), headers: headers).timeout(const Duration(seconds: 10));
      if (dealerPayRes.statusCode == 200) {
        _dealerPayments = (jsonDecode(dealerPayRes.body) as List).map((e) => Map<String, dynamic>.from(e)).toList();
      }

      notifyListeners();
    } catch (e) {
      debugPrint('Error fetching data from server: $e');
    }
  }

  Future<Map<String, dynamic>> _loadStatistics() async {
    final stats = await _db.query('statistics');
    if (stats.isNotEmpty) {
      return stats.first;
    }
    return {
      'deliveries': 0,
      'returns': 0,
      'payments': 0,
      'pending': 0,
      'paymentAmount': 0.0,
    };
  }

  void setBaseUrl(String url) {
    _baseUrl = url;
    _syncService.setDealerServerUrl(url);
    notifyListeners();
  }

  Future<void> _checkConnectivity() async {
    _isOnline = await _networkService.isConnectedToInternet();
    notifyListeners();
  }

  // Generic GET request with offline fallback
  Future<dynamic> get(String endpoint, {bool useLocalFallback = true}) async {
    await _checkConnectivity();
    
    if (_isOnline && _baseUrl != null) {
      try {
        final authService = OfflineAuthService();
        final response = await http.get(
          Uri.parse('$_baseUrl$endpoint'),
          headers: {
            'Content-Type': 'application/json',
            'Authorization': authService.getAuthHeader(),
          },
        ).timeout(const Duration(seconds: 10));

        if (response.statusCode == 200) {
          final data = jsonDecode(response.body);
          // Cache the data locally
          await _cacheResponse(endpoint, data);
          return data;
        }
      } catch (e) {
        debugPrint('Network request failed: $e');
        _isOnline = false;
        notifyListeners();
      }
    }

    // Fallback to local data
    if (useLocalFallback) {
      return _getCachedResponse(endpoint);
    }

    throw Exception('No network connection and no local data available');
  }

  // Generic POST request - always stores locally first
  Future<Map<String, dynamic>> post(String endpoint, Map<String, dynamic> data) async {
    await _checkConnectivity();

    // Determine table name from endpoint
    final tableName = _getTableNameFromEndpoint(endpoint);
    if (tableName == null) {
      throw Exception('Unknown endpoint: $endpoint');
    }

    // Create local record with UUID
    final localRecord = _createLocalRecord(tableName, data);
    
    // Store locally
    await _db.insert(tableName, localRecord);
    
    // Add to sync queue
    await _db.addToSyncQueue('create', tableName, localRecord['id'] as String, localRecord);

    // Try to sync if online
    if (_isOnline) {
      final authService = OfflineAuthService();
      final result = await _syncService.syncToDealer(authService.getAuthHeader());
      if (result.success) {
        // Update sync status
        await _db.update(
          tableName,
          {'sync_status': 'synced'},
          'id = ?',
          [localRecord['id']],
        );
      }
    }

    notifyListeners();
    return {'id': localRecord['id'], 'local_id': localRecord['local_id'], 'sync_status': 'pending'};
  }

  // Generic PUT request
  Future<Map<String, dynamic>> put(String endpoint, Map<String, dynamic> data) async {
    await _checkConnectivity();

    final tableName = _getTableNameFromEndpoint(endpoint);
    if (tableName == null) {
      throw Exception('Unknown endpoint: $endpoint');
    }

    final id = data['id'] as String?;
    if (id == null) {
      throw Exception('ID is required for update');
    }

    // Update local record
    final updatedRecord = Map<String, dynamic>.from(data);
    updatedRecord['updated_at'] = DateTime.now().toIso8601String();
    updatedRecord['sync_status'] = 'pending';

    await _db.update(tableName, updatedRecord, 'id = ?', [id]);
    
    // Add to sync queue
    await _db.addToSyncQueue('update', tableName, id, updatedRecord);

    // Try to sync if online
    if (_isOnline) {
      final authService = OfflineAuthService();
      final result = await _syncService.syncToDealer(authService.getAuthHeader());
      if (result.success) {
        await _db.update(
          tableName,
          {'sync_status': 'synced'},
          'id = ?',
          [id],
        );
      }
    }

    notifyListeners();
    return updatedRecord;
  }

  // Generic DELETE request
  Future<bool> delete(String endpoint) async {
    await _checkConnectivity();

    final tableName = _getTableNameFromEndpoint(endpoint);
    if (tableName == null) {
      throw Exception('Unknown endpoint: $endpoint');
    }

    // Extract ID from endpoint
    final id = endpoint.split('/').last;

    // Delete locally
    await _db.delete(tableName, 'id = ?', [id]);
    
    // Add to sync queue
    await _db.addToSyncQueue('delete', tableName, id, {'id': id});

    // Try to sync if online
    if (_isOnline) {
      final authService = OfflineAuthService();
      await _syncService.syncToDealer(authService.getAuthHeader());
    }

    notifyListeners();
    return true;
  }

  // Specific API methods for salesperson
  Future<List<OfflineShop>> getShops() async {
    final data = await get('/shops/');
    final shops = (data['results'] ?? data) as List;
    return shops.map((json) => OfflineShop.fromJson(json)).toList();
  }

  Future<List<OfflineProduct>> getProducts() async {
    final data = await get('/products/');
    final products = (data['results'] ?? data) as List;
    return products.map((json) => OfflineProduct.fromJson(json)).toList();
  }

  Future<List<OfflineDriver>> getDrivers() async {
    final data = await get('/drivers/');
    final drivers = (data['results'] ?? data) as List;
    return drivers.map((json) => OfflineDriver.fromJson(json)).toList();
  }

  Future<List<OfflineShopDelivery>> getShopDeliveries() async {
    final data = await get('/shop-deliveries/');
    final deliveries = (data['results'] ?? data) as List;
    return deliveries.map((json) => OfflineShopDelivery.fromJson(json)).toList();
  }

  Future<List<OfflineShopReturn>> getShopReturns() async {
    final data = await get('/shop-returns/');
    final returns = (data['results'] ?? data) as List;
    return returns.map((json) => OfflineShopReturn.fromJson(json)).toList();
  }

  Future<List<OfflineShopPayment>> getShopPayments() async {
    final data = await get('/shop-payments/');
    final payments = (data['results'] ?? data) as List;
    return payments.map((json) => OfflineShopPayment.fromJson(json)).toList();
  }

  Future<List<OfflineVehicleReturn>> getVehicleReturns() async {
    final data = await get('/vehicle-returns/');
    final returns = (data['results'] ?? data) as List;
    return returns.map((json) => OfflineVehicleReturn.fromJson(json)).toList();
  }

  Future<List<OfflineSalespersonDealerPayment>> getSalespersonDealerPayments() async {
    final data = await get('/salesperson-dealer-payments/');
    final payments = (data['results'] ?? data) as List;
    return payments.map((json) => OfflineSalespersonDealerPayment.fromJson(json)).toList();
  }

  // Create operations
  Future<OfflineShopDelivery> createShopDelivery(Map<String, dynamic> data) async {
    final result = await post('/shop-deliveries/', data);
    return OfflineShopDelivery.fromJson(result);
  }

  Future<OfflineShopReturn> createShopReturn(Map<String, dynamic> data) async {
    final result = await post('/shop-returns/', data);
    return OfflineShopReturn.fromJson(result);
  }

  Future<OfflineShopPayment> createShopPayment(Map<String, dynamic> data) async {
    final result = await post('/shop-payments/', data);
    return OfflineShopPayment.fromJson(result);
  }

  Future<OfflineVehicleReturn> createVehicleReturn(Map<String, dynamic> data) async {
    final result = await post('/vehicle-returns/', data);
    return OfflineVehicleReturn.fromJson(result);
  }

  Future<OfflineSalespersonDealerPayment> createSalespersonDealerPayment(Map<String, dynamic> data) async {
    final result = await post('/salesperson-dealer-payments/', data);
    return OfflineSalespersonDealerPayment.fromJson(result);
  }

  // Sync operations
  Future<SyncResult> syncToDealer() async {
    final authService = OfflineAuthService();
    return await _syncService.syncToDealer(authService.getAuthHeader());
  }

  Future<SyncResult> pullFromDealer() async {
    final authService = OfflineAuthService();
    return await _syncService.pullFromDealer(authService.getAuthHeader());
  }

  Future<Map<String, dynamic>> getSyncStatus() async {
    return await _syncService.getSyncStatus();
  }

  // Statistics and local data access
  Map<String, dynamic> getStatistics() {
    return _statistics;
  }

  List<Map<String, dynamic>> get localWarehouseItems => _localWarehouseItems;
  List<Map<String, dynamic>> get localShops => _localShops;
  List<Map<String, dynamic>> get localDeliveries => _localDeliveries;
  List<Map<String, dynamic>> get localReturns => _localReturns;
  List<Map<String, dynamic>> get localPayments => _localPayments;
  List<Map<String, dynamic>> get localVehicles => _localVehicles;
  List<Map<String, dynamic>> get localDealerPayments => _localDealerPayments;
  int get pendingOperationsCount => _pendingOperationsCount;

  // Helper methods
  String? _getTableNameFromEndpoint(String endpoint) {
    if (endpoint.contains('shop-deliveries')) return 'shop_deliveries';
    if (endpoint.contains('shop-returns')) return 'shop_returns';
    if (endpoint.contains('shop-payments')) return 'shop_payments';
    if (endpoint.contains('vehicle-returns')) return 'vehicle_returns';
    if (endpoint.contains('salesperson-dealer-payments')) return 'salesperson_dealer_payments';
    if (endpoint.contains('shops')) return 'shops';
    if (endpoint.contains('products')) return 'products';
    if (endpoint.contains('drivers')) return 'drivers';
    return null;
  }

  Map<String, dynamic> _createLocalRecord(String tableName, Map<String, dynamic> data) {
    final now = DateTime.now();
    final localId = _db.generateLocalId();
    
    return {
      'id': localId,
      'local_id': localId,
      'server_id': null,
      'sync_status': 'pending',
      'created_at': now.toIso8601String(),
      'updated_at': now.toIso8601String(),
      ...data,
    };
  }

  Future<void> _cacheResponse(String endpoint, dynamic data) async {
    // Cache GET responses for offline use
    final tableName = _getCacheTableName(endpoint);
    if (tableName == null) return;

    final items = data is List ? data : (data['results'] ?? []);
    if (items is! List) return;

    for (final item in items) {
      try {
        await _db.insert(tableName, {
          'id': item['id'].toString(),
          'server_id': item['id'],
          'sync_status': 'synced',
          'created_at': DateTime.now().toIso8601String(),
          'updated_at': DateTime.now().toIso8601String(),
          ...item,
        });
      } catch (e) {
        // Ignore duplicate entries
      }
    }
  }

  String? _getCacheTableName(String endpoint) {
    if (endpoint.contains('shops')) return 'shops';
    if (endpoint.contains('products')) return 'products';
    if (endpoint.contains('drivers')) return 'drivers';
    if (endpoint.contains('categories')) return 'categories';
    return null;
  }

  Future<dynamic> _getCachedResponse(String endpoint) async {
    final tableName = _getCacheTableName(endpoint);
    if (tableName == null) {
      throw Exception('No cached data for endpoint: $endpoint');
    }

    final results = await _db.query(tableName);
    return results;
  }
}
