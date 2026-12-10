import 'dart:convert';
import 'package:http/http.dart' as http;
import '../database/local_database.dart';
import '../../models/models.dart';
import '../config/api_config.dart';
import 'network_service.dart';

class SyncService {
  static final SyncService _instance = SyncService._internal();
  factory SyncService() => _instance;
  SyncService._internal();

  final LocalDatabase _db = LocalDatabase();
  final NetworkService _networkService = NetworkService();
  String? _dealerServerUrl;
  bool _isSyncing = false;
  bool _autoSyncEnabled = true;

  // Set the dealer's server URL (IP address of dealer's computer)
  void setDealerServerUrl(String url) {
    if (ApiConfig.isValidUrl(url)) {
      _dealerServerUrl = url;
    }
  }

  String? get dealerServerUrl => _dealerServerUrl;

  bool get isSyncing => _isSyncing;
  
  bool get autoSyncEnabled => _autoSyncEnabled;
  
  void setAutoSync(bool enabled) {
    _autoSyncEnabled = enabled;
  }

  // Sync all pending data to dealer's server
  Future<SyncResult> syncToDealer(String authToken) async {
    if (_isSyncing) {
      return SyncResult(success: false, message: 'Синхронизация уже выполняется');
    }

    // Check network connectivity
    if (!_networkService.isConnectedSync) {
      return SyncResult(success: false, message: 'Нет подключения к интернету. Данные сохранены локально.');
    }

    // Use effective base URL from ApiConfig or dealer server URL
    final serverUrl = _dealerServerUrl ?? await ApiConfig.getEffectiveBaseUrl();
    
    if (serverUrl.isEmpty || !ApiConfig.isValidUrl(serverUrl)) {
      return SyncResult(success: false, message: 'URL сервера не установлен или некорректен');
    }

    _isSyncing = true;

    try {
      final pendingItems = await _db.getPendingSyncItems();
      if (pendingItems.isEmpty) {
        _isSyncing = false;
        return SyncResult(success: true, message: 'Нет данных для синхронизации', syncedCount: 0);
      }

      int syncedCount = 0;
      int failedCount = 0;
      final List<String> errors = [];

      // Group items by table for batch sync
      final Map<String, List<Map<String, dynamic>>> itemsByTable = {};
      for (final item in pendingItems) {
        final tableName = item['table_name'] as String;
        if (!itemsByTable.containsKey(tableName)) {
          itemsByTable[tableName] = [];
        }
        itemsByTable[tableName]!.add(item);
      }

      // Sync each table
      for (final entry in itemsByTable.entries) {
        final tableName = entry.key;
        final items = entry.value;

        for (final item in items) {
          try {
            final data = jsonDecode(item['data'] as String);
            final result = await _syncItem(tableName, data, authToken, serverUrl);
            
            if (result['success'] == true) {
              // Update local record with server ID
              final serverId = result['id'];
              if (serverId != null) {
                await _db.update(
                  tableName,
                  {'server_id': serverId, 'sync_status': 'synced'},
                  'id = ?',
                  [item['record_id']],
                );
              }
              
              // Remove from sync queue
              await _db.removeFromSyncQueue(item['id'] as String);
              syncedCount++;
            } else {
              failedCount++;
              errors.add('${item['record_id']}: ${result['error'] ?? 'Unknown error'}');
              
              // Update retry count
              final newRetryCount = (item['retry_count'] as int) + 1;
              await _db.updateSyncQueueItem(
                item['id'] as String,
                retryCount: newRetryCount,
                lastError: result['error']?.toString(),
              );
            }
          } catch (e) {
            failedCount++;
            errors.add('${item['record_id']}: $e');
          }
        }
      }

      // Update last sync time
      final device = await _db.getOrCreateDeviceRegistration();
      await _db.updateDeviceRegistration({
        ...device,
        'last_sync_at': DateTime.now().toIso8601String(),
      });

      _isSyncing = false;

      if (failedCount == 0) {
        return SyncResult(
          success: true,
          message: 'Синхронизировано $syncedCount записей',
          syncedCount: syncedCount,
        );
      } else {
        return SyncResult(
          success: false,
          message: 'Синхронизировано: $syncedCount, Ошибок: $failedCount',
          syncedCount: syncedCount,
          errors: errors,
        );
      }
    } catch (e) {
      _isSyncing = false;
      return SyncResult(success: false, message: 'Ошибка синхронизации: $e');
    }
  }

  // Sync individual item to dealer server
  Future<Map<String, dynamic>> _syncItem(String tableName, Map<String, dynamic> data, String authToken, String serverUrl) async {
    final endpoint = _getEndpointForTable(tableName);
    if (endpoint == null) {
      return {'success': false, 'error': 'Unknown table: $tableName'};
    }

    try {
      final response = await http.post(
        Uri.parse('$serverUrl$endpoint'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $authToken',
        },
        body: jsonEncode(data),
      ).timeout(
        const Duration(seconds: 30),
        onTimeout: () {
          throw Exception('Connection timeout');
        },
      );

      if (response.statusCode == 200 || response.statusCode == 201) {
        final result = jsonDecode(response.body);
        return {'success': true, 'id': result['id']};
      } else {
        final error = jsonDecode(response.body);
        return {'success': false, 'error': error['detail'] ?? error['error'] ?? 'Unknown error'};
      }
    } catch (e) {
      return {'success': false, 'error': e.toString()};
    }
  }

  String? _getEndpointForTable(String tableName) {
    switch (tableName) {
      case 'shop_deliveries':
        return '/api/shop-deliveries/';
      case 'shop_returns':
        return '/api/shop-returns/';
      case 'shop_payments':
        return '/api/shop-payments/';
      case 'vehicle_returns':
        return '/api/vehicle-returns/';
      case 'salesperson_dealer_payments':
        return '/api/salesperson-dealer-payments/';
      default:
        return null;
    }
  }

  // Pull reference data from dealer server
  Future<SyncResult> pullFromDealer(String authToken) async {
    // Check network connectivity
    if (!_networkService.isConnectedSync) {
      return SyncResult(success: false, message: 'Нет подключения к интернету');
    }

    // Use effective base URL from ApiConfig or dealer server URL
    final serverUrl = _dealerServerUrl ?? await ApiConfig.getEffectiveBaseUrl();
    
    if (serverUrl.isEmpty || !ApiConfig.isValidUrl(serverUrl)) {
      return SyncResult(success: false, message: 'URL сервера не установлен или некорректен');
    }

    try {
      int updatedCount = 0;

      // Pull products
      final productsResult = await _pullTable('products', '/api/products/', authToken, serverUrl);
      if (productsResult['success'] == true) {
        updatedCount += productsResult['count'] as int;
      }

      // Pull categories
      final categoriesResult = await _pullTable('categories', '/api/categories/', authToken, serverUrl);
      if (categoriesResult['success'] == true) {
        updatedCount += categoriesResult['count'] as int;
      }

      // Pull shops
      final shopsResult = await _pullTable('shops', '/api/shops/', authToken, serverUrl);
      if (shopsResult['success'] == true) {
        updatedCount += shopsResult['count'] as int;
      }

      // Pull drivers
      final driversResult = await _pullTable('drivers', '/api/drivers/', authToken, serverUrl);
      if (driversResult['success'] == true) {
        updatedCount += driversResult['count'] as int;
      }

      return SyncResult(
        success: true,
        message: 'Обновлено $updatedCount записей',
        syncedCount: updatedCount,
      );
    } catch (e) {
      return SyncResult(success: false, message: 'Ошибка обновления: $e');
    }
  }
  
  // Auto-sync when internet becomes available
  Future<SyncResult> autoSync(String authToken) async {
    if (!_autoSyncEnabled) {
      return SyncResult(success: false, message: 'Автосинхронизация отключена');
    }
    
    if (!_networkService.isConnectedSync) {
      return SyncResult(success: false, message: 'Нет подключения к интернету');
    }
    
    // First push pending data, then pull reference data
    final pushResult = await syncToDealer(authToken);
    final pullResult = await pullFromDealer(authToken);
    
    if (pushResult.success && pullResult.success) {
      return SyncResult(
        success: true,
        message: 'Автосинхронизация завершена: ${pushResult.message}, ${pullResult.message}',
        syncedCount: pushResult.syncedCount + pullResult.syncedCount,
      );
    } else {
      return SyncResult(
        success: false,
        message: 'Автосинхронизация: ${pushResult.message}, ${pullResult.message}',
      );
    }
  }

  Future<Map<String, dynamic>> _pullTable(String localTable, String endpoint, String authToken, String serverUrl) async {
    try {
      final response = await http.get(
        Uri.parse('$serverUrl$endpoint'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $authToken',
        },
      ).timeout(
        const Duration(seconds: 30),
        onTimeout: () {
          throw Exception('Connection timeout');
        },
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        final items = data['results'] ?? data;
        if (items is List) {
          for (final item in items) {
            await _db.insert(localTable, {
              'id': item['id'].toString(),
              'server_id': item['id'],
              'sync_status': 'synced',
              'created_at': DateTime.now().toIso8601String(),
              'updated_at': DateTime.now().toIso8601String(),
              ...item,
            });
          }
          return {'success': true, 'count': items.length};
        }
      }
      return {'success': false, 'count': 0};
    } catch (e) {
      return {'success': false, 'count': 0, 'error': e.toString()};
    }
  }

  // Get sync status
  Future<Map<String, dynamic>> getSyncStatus() async {
    final pendingItems = await _db.getPendingSyncItems();
    final stats = await _db.getStatistics();
    final device = await _db.getOrCreateDeviceRegistration();

    return {
      'pending_sync_count': pendingItems.length,
      'statistics': stats,
      'last_sync': device['last_sync_at'],
      'is_registered': device['is_registered'] == 1,
      'dealer_server_url': _dealerServerUrl,
    };
  }
}

class SyncResult {
  final bool success;
  final String message;
  final int syncedCount;
  final List<String>? errors;

  SyncResult({
    required this.success,
    required this.message,
    this.syncedCount = 0,
    this.errors,
  });
}
