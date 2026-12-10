import 'dart:io';
import 'package:flutter/foundation.dart';

class ApiConfig {
  static const String _defaultBaseUrl = 'http://127.0.0.1:8000';
  static String? _customUrl;

  // Base URL for API - automatically detects platform
  static String get baseUrl {
    if (_customUrl != null) return _customUrl!;
    if (kIsWeb) return _defaultBaseUrl;
    if (Platform.isAndroid) return 'http://10.0.2.2:8000';
    if (Platform.isIOS) return 'http://127.0.0.1:8000';
    return _defaultBaseUrl;
  }

  // Get effective base URL
  static Future<String> getEffectiveBaseUrl() async => baseUrl;

  // Set custom API URL
  static Future<void> setCustomUrl(String url) async => _customUrl = url;

  // Clear custom URL
  static Future<void> clearCustomUrl() async => _customUrl = null;

  // Validate URL
  static bool isValidUrl(String url) {
    try {
      final uri = Uri.parse(url);
      return uri.hasScheme && (uri.scheme == 'http' || uri.scheme == 'https') && uri.host.isNotEmpty && uri.port > 0;
    } catch (e) {
      return false;
    }
  }

  static Future<String> getTokenEndpoint() async => '$baseUrl/api/token/';
  static Future<String> getTokenRefreshEndpoint() async => '$baseUrl/api/token/refresh/';
  static Future<String> getUserEndpoint() async => '$baseUrl/api/user/';
  static Future<String> getApiEndpoint(String endpoint) async => '$baseUrl$endpoint';
}
