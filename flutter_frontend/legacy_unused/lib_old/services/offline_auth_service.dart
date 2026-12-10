import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import '../core/database/local_database.dart';
import '../models/offline_models.dart';
import '../core/config/api_config.dart';

class OfflineAuthService with ChangeNotifier {
  final _storage = const FlutterSecureStorage();
  final LocalDatabase _db = LocalDatabase();
  
  static const String _accessTokenKey = 'access_token';
  static const String _refreshTokenKey = 'refresh_token';
  static const String _userDataKey = 'user_data';
  static const String _deviceIdKey = 'device_id';

  String? _accessToken;
  String? _refreshToken;
  Map<String, dynamic>? _userData;
  bool _isLoading = false;
  String? _errorMessage;
  bool _isOnline = true;

  String? get accessToken => _accessToken;
  String? get refreshToken => _refreshToken;
  Map<String, dynamic>? get userData => _userData;
  bool get isLoading => _isLoading;
  bool get isAuthenticated => _accessToken != null;
  String? get errorMessage => _errorMessage;
  bool get isOnline => _isOnline;

  String? get userRole => _userData?['role'];
  int? get userId => _userData?['id'];
  String? get username => _userData?['username'];
  int? get dealerId => _userData?['dealer_id'];
  int? get salespersonId => _userData?['salesperson_id'];
  
  Map<String, dynamic>? get currentSalesperson => _userData;

  OfflineAuthService() {
    _loadCredentials();
  }

  Future<void> _loadCredentials() async {
    _isLoading = true;
    notifyListeners();

    try {
      _accessToken = await _storage.read(key: _accessTokenKey);
      _refreshToken = await _storage.read(key: _refreshTokenKey);
      final userDataStr = await _storage.read(key: _userDataKey);
      if (userDataStr != null) {
        _userData = jsonDecode(userDataStr);
      }

      if (_accessToken != null) {
        // Try to verify token, but don't fail if offline
        final isValid = await _tryVerifyToken();
        if (!isValid) {
          // Try refresh
          final refreshed = await _tryRefreshToken();
          if (!refreshed) {
            await clearCredentials();
          }
        }
      }
    } catch (e) {
      debugPrint('Error loading credentials: $e');
      await clearCredentials();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> _tryVerifyToken() async {
    try {
      final response = await http.get(
        Uri.parse(await ApiConfig.getUserEndpoint()),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $_accessToken',
        },
      ).timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _userData = data;
        await _storage.write(key: _userDataKey, value: jsonEncode(_userData));
        return true;
      }
      return false;
    } catch (e) {
      debugPrint('Token verification failed: $e');
      // Don't fail on network error - allow offline mode
      return _userData != null;
    }
  }

  Future<bool> _tryRefreshToken() async {
    if (_refreshToken == null) return false;

    try {
      final response = await http.post(
        Uri.parse(await ApiConfig.getTokenRefreshEndpoint()),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh': _refreshToken}),
      ).timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _accessToken = data['access'];
        await _storage.write(key: _accessTokenKey, value: _accessToken);
        return true;
      }
      return false;
    } catch (e) {
      debugPrint('Token refresh failed: $e');
      return false;
    }
  }

  Future<bool> login(String username, String password) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await http.post(
        Uri.parse(await ApiConfig.getTokenEndpoint()),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'username': username,
          'password': password,
        }),
      ).timeout(const Duration(seconds: 10));

      debugPrint('Login response status: ${response.statusCode}');
      debugPrint('Login response body: ${response.body}');

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _accessToken = data['access'];
        _refreshToken = data['refresh'];
        _userData = data['user'];

        debugPrint('Login successful. User data: $_userData');

        await _storage.write(key: _accessTokenKey, value: _accessToken);
        await _storage.write(key: _refreshTokenKey, value: _refreshToken);
        await _storage.write(key: _userDataKey, value: jsonEncode(_userData));

        // Initialize local database with user data
        await _initializeLocalData();

        _errorMessage = null;
        notifyListeners();
        return true;
      } else {
        final errorData = jsonDecode(response.body);
        _errorMessage = errorData['error'] ?? 'Login failed';
        debugPrint('Login failed: $_errorMessage');
        notifyListeners();
        return false;
      }
    } catch (e) {
      _errorMessage = 'Ошибка сети: $e';
      debugPrint('Login error: $e');
      notifyListeners();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> _initializeLocalData() async {
    // Cache user info in local database
    final device = await _db.getOrCreateDeviceRegistration();
    await _db.updateDeviceRegistration({
      ...device,
      'salesperson_id': _userData?['salesperson_id']?.toString(),
      'dealer_id': _userData?['dealer_id']?.toString(),
      'is_registered': 1,
    });
  }

  Future<void> logout() async {
    await clearCredentials();
    await _db.clearAllData();
    notifyListeners();
  }

  Future<void> clearCredentials() async {
    _accessToken = null;
    _refreshToken = null;
    _userData = null;
    await _storage.delete(key: _accessTokenKey);
    await _storage.delete(key: _refreshTokenKey);
    await _storage.delete(key: _userDataKey);
  }

  String getAuthHeader() {
    return 'Bearer $_accessToken';
  }

  void setOnlineStatus(bool isOnline) {
    _isOnline = isOnline;
    notifyListeners();
  }
}
