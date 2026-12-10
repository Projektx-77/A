import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'api_service.dart';
import '../core/config/api_config.dart';
import '../core/services/network_service.dart';

class AuthService with ChangeNotifier {
  final _storage = const FlutterSecureStorage();
  final _baseUrl = ApiConfig.baseUrl;
  final NetworkService _networkService = NetworkService();
  
  String? _accessToken;
  String? _refreshToken;
  Map<String, dynamic>? _userData;
  bool _isLoading = false;
  String? _errorMessage;
  bool _isOffline = false;

  String? get accessToken => _accessToken;
  String? get refreshToken => _refreshToken;
  Map<String, dynamic>? get userData => _userData;
  bool get isLoading => _isLoading;
  bool get isAuthenticated => _accessToken != null;
  String? get errorMessage => _errorMessage;
  bool get isOffline => _isOffline;
  
  String? get userRole => _userData?['role'];
  int? get userId => _userData?['id'];
  String? get username => _userData?['username'];
  int? get dealerId => _userData?['dealer_id'];
  int? get salespersonId => _userData?['salesperson_id'];

  AuthService() {
    _loadCredentials();
    _initNetworkListener();
  }

  void _initNetworkListener() {
    _networkService.connectivityStream.listen((_) async {
      final connected = await _networkService.isConnectedToInternet();
      if (_isOffline != !connected) {
        _isOffline = !connected;
        notifyListeners();
        
        // If we just came back online and have credentials, verify them
        if (!_isOffline && _accessToken != null) {
          await verifyToken();
        }
      }
    });
  }

  Future<void> _loadCredentials() async {
    _isLoading = true;
    notifyListeners();

    try {
      _accessToken = await _storage.read(key: 'access_token');
      _refreshToken = await _storage.read(key: 'refresh_token');
      _userData = await _storage.read(key: 'user_data').then((data) => 
        data != null ? jsonDecode(data) : null
      );
      
      // Check network status
      _isOffline = !(await _networkService.isConnectedToInternet());
      
      if (_accessToken != null && !_isOffline) {
        // Verify token is still valid (only if online)
        await verifyToken();
      }
    } catch (e) {
      debugPrint('Error loading credentials: $e');
      await clearCredentials();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> login(String username, String password) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      // Check if we're offline
      _isOffline = !(await _networkService.isConnectedToInternet());
      
      if (_isOffline) {
        // Try offline login using stored credentials
        return await _offlineLogin(username, password);
      }

      final response = await http.post(
        Uri.parse('$_baseUrl/api/token/'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'username': username,
          'password': password,
        }),
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _accessToken = data['access'];
        _refreshToken = data['refresh'];
        _userData = data['user'];

        await _storage.write(key: 'access_token', value: _accessToken);
        await _storage.write(key: 'refresh_token', value: _refreshToken);
        await _storage.write(key: 'user_data', value: jsonEncode(_userData));
        
        // Store username for offline login
        await _storage.write(key: 'username', value: username);

        _errorMessage = null;
        notifyListeners();
        return true;
      } else {
        final errorData = jsonDecode(response.body);
        _errorMessage = errorData['error'] ?? 'Login failed';
        notifyListeners();
        return false;
      }
    } catch (e) {
      _errorMessage = 'Network error: $e';
      _isOffline = true;
      notifyListeners();
      
      // Try offline login as fallback
      return await _offlineLogin(username, password);
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> _offlineLogin(String username, String password) async {
    try {
      final storedUsername = await _storage.read(key: 'username');
      final storedUserData = await _storage.read(key: 'user_data');
      
      if (storedUsername == username && storedUserData != null) {
        // For offline mode, we'll just restore the session
        // In production, you'd want to verify the password locally
        _userData = jsonDecode(storedUserData);
        _accessToken = await _storage.read(key: 'access_token');
        _refreshToken = await _storage.read(key: 'refresh_token');
        
        _errorMessage = 'Offline mode - limited functionality';
        notifyListeners();
        return true;
      }
      
      _errorMessage = 'No offline credentials available';
      notifyListeners();
      return false;
    } catch (e) {
      _errorMessage = 'Offline login failed: $e';
      notifyListeners();
      return false;
    }
  }

  Future<bool> verifyToken() async {
    try {
      final response = await http.get(
        Uri.parse('$_baseUrl/api/user/'),
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer $_accessToken',
        },
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _userData = data;
        await _storage.write(key: 'user_data', value: jsonEncode(_userData));
        return true;
      } else if (response.statusCode == 401) {
        // Try to refresh token
        return await refreshTokenMethod();
      } else {
        await clearCredentials();
        return false;
      }
    } catch (e) {
      debugPrint('Token verification failed: $e');
      // If network error, don't clear credentials - might be offline
      _isOffline = true;
      notifyListeners();
      return false;
    }
  }

  Future<bool> refreshTokenMethod() async {
    if (_refreshToken == null) {
      await clearCredentials();
      return false;
    }

    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/api/token/refresh/'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'refresh': _refreshToken}),
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _accessToken = data['access'];
        await _storage.write(key: 'access_token', value: _accessToken);
        return true;
      } else {
        await clearCredentials();
        return false;
      }
    } catch (e) {
      debugPrint('Token refresh failed: $e');
      // If network error, don't clear credentials - might be offline
      _isOffline = true;
      notifyListeners();
      return false;
    }
  }

  Future<void> logout() async {
    await clearCredentials();
    notifyListeners();
  }

  Future<void> clearCredentials() async {
    _accessToken = null;
    _refreshToken = null;
    _userData = null;
    _errorMessage = null;
    await _storage.delete(key: 'access_token');
    await _storage.delete(key: 'refresh_token');
    await _storage.delete(key: 'user_data');
    await _storage.delete(key: 'username');
  }

  String getAuthHeader() {
    return 'Bearer $_accessToken';
  }
  
  // Method to manually sync when coming back online
  Future<bool> syncWhenOnline() async {
    if (await _networkService.isConnectedToInternet()) {
      _isOffline = false;
      if (_accessToken != null) {
        return await verifyToken();
      }
    }
    return false;
  }
}
