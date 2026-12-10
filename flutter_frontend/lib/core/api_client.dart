import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

class ApiException implements Exception {
  final String message;
  final int? statusCode;
  const ApiException(this.message, [this.statusCode]);
  @override
  String toString() => message;
}

/// Вход не удался (пароль сменили и т.п.) — нужен повторный вход. Данные на телефоне сохраняются.
class AuthExpiredException extends ApiException {
  const AuthExpiredException() : super('Сессия истекла. Войдите снова, чтобы отправить данные', 401);
}

/// HTTP-клиент Django API с JWT.
///
/// Телефон работает с двумя серверами: компьютером дилера (Wi-Fi) и центральным
/// (интернет). У каждого сервера свои токены, поэтому токены хранятся по адресу
/// сервера, а логин/пароль — в защищённом хранилище, чтобы телефон сам входил
/// на тот сервер, который сейчас доступен.
class ApiClient {
  ApiClient._();
  static final ApiClient instance = ApiClient._();

  static const _storage = FlutterSecureStorage();
  static const _kTokens = 'jwt_tokens_by_server';
  static const _kCredentials = 'auth_credentials';

  Map<String, Map<String, String>> _tokens = {};
  String? _username;
  String? _password;

  Future<void> loadTokens() async {
    final raw = await _storage.read(key: _kTokens);
    if (raw != null) {
      final m = jsonDecode(raw) as Map<String, dynamic>;
      _tokens = m.map((k, v) => MapEntry(k, Map<String, String>.from(v as Map)));
    }
    final cred = await _storage.read(key: _kCredentials);
    if (cred != null) {
      final c = jsonDecode(cred) as Map<String, dynamic>;
      _username = c['username'] as String?;
      _password = c['password'] as String?;
    }
  }

  Future<void> _saveTokens() => _storage.write(key: _kTokens, value: jsonEncode(_tokens));

  Future<void> clearTokens() async {
    _tokens = {};
    _username = null;
    _password = null;
    await _storage.delete(key: _kTokens);
    await _storage.delete(key: _kCredentials);
  }

  bool get hasTokens => _username != null || _tokens.isNotEmpty;

  /// POST /api/token/ → {access, refresh, user}
  Future<Map<String, dynamic>> login(String baseUrl, String username, String password) async {
    final body = await _tokenRequest(baseUrl, username, password);
    _username = username;
    _password = password;
    await _storage.write(key: _kCredentials, value: jsonEncode({'username': username, 'password': password}));
    return body;
  }

  Future<Map<String, dynamic>> _tokenRequest(String baseUrl, String username, String password) async {
    final res = await _send(() => http
        .post(Uri.parse('$baseUrl/api/token/'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({'username': username, 'password': password}))
        .timeout(const Duration(seconds: 15)));
    if (res.statusCode == 401) throw const ApiException('Неверный логин или пароль', 401);
    final body = _decode(res);
    if (res.statusCode != 200) throw ApiException(_errorText(body, res.statusCode), res.statusCode);
    _tokens[baseUrl] = {'access': body['access'] as String, 'refresh': body['refresh'] as String};
    await _saveTokens();
    return body as Map<String, dynamic>;
  }

  Future<dynamic> get(String baseUrl, String path, {Duration timeout = const Duration(seconds: 30)}) =>
      _authorized(baseUrl, (h) => http.get(Uri.parse('$baseUrl$path'), headers: h).timeout(timeout));

  Future<dynamic> post(String baseUrl, String path, Object body, {Duration timeout = const Duration(seconds: 60)}) =>
      _authorized(
          baseUrl,
          (h) => http
              .post(Uri.parse('$baseUrl$path'),
                  headers: {...h, 'Content-Type': 'application/json'}, body: jsonEncode(body))
              .timeout(timeout));

  Future<dynamic> _authorized(String baseUrl, Future<http.Response> Function(Map<String, String> headers) call) async {
    if (_tokens[baseUrl] == null) await _autoLogin(baseUrl);
    var res = await _send(() => call({'Authorization': 'Bearer ${_tokens[baseUrl]?['access'] ?? ''}'}));
    if (res.statusCode == 401) {
      if (!await _refreshToken(baseUrl)) await _autoLogin(baseUrl);
      res = await _send(() => call({'Authorization': 'Bearer ${_tokens[baseUrl]?['access'] ?? ''}'}));
      if (res.statusCode == 401) throw const AuthExpiredException();
    }
    final body = _decode(res);
    if (res.statusCode >= 200 && res.statusCode < 300) return body;
    throw ApiException(_errorText(body, res.statusCode), res.statusCode);
  }

  /// Вход на другой сервер (компьютер дилера ↔ центральный) с сохранённым логином.
  Future<void> _autoLogin(String baseUrl) async {
    if (_username == null || _password == null) throw const AuthExpiredException();
    try {
      await _tokenRequest(baseUrl, _username!, _password!);
    } on ApiException catch (e) {
      if (e.statusCode == 401) throw const AuthExpiredException();
      rethrow;
    }
  }

  Future<bool> _refreshToken(String baseUrl) async {
    final refresh = _tokens[baseUrl]?['refresh'];
    if (refresh == null) return false;
    try {
      final res = await http
          .post(Uri.parse('$baseUrl/api/token/refresh/'),
              headers: {'Content-Type': 'application/json'}, body: jsonEncode({'refresh': refresh}))
          .timeout(const Duration(seconds: 15));
      if (res.statusCode != 200) return false;
      final body = jsonDecode(utf8.decode(res.bodyBytes)) as Map<String, dynamic>;
      _tokens[baseUrl] = {'access': body['access'] as String, 'refresh': (body['refresh'] as String?) ?? refresh};
      await _saveTokens();
      return true;
    } catch (_) {
      return false;
    }
  }

  Future<http.Response> _send(Future<http.Response> Function() fn) async {
    try {
      return await fn();
    } on TimeoutException {
      throw const ApiException('Сервер не ответил вовремя');
    } on SocketException {
      throw const ApiException('Нет связи с сервером');
    } on http.ClientException catch (e) {
      throw ApiException('Ошибка сети: ${e.message}');
    }
  }

  dynamic _decode(http.Response res) {
    if (res.bodyBytes.isEmpty) return null;
    try {
      return jsonDecode(utf8.decode(res.bodyBytes));
    } on FormatException {
      return null; // HTML-страница ошибки Django и т.п.
    }
  }

  static String _errorText(dynamic body, int code) {
    if (body is Map) {
      if (body['detail'] != null) return body['detail'].toString();
      if (body['error'] != null) return body['error'].toString();
      return body.entries.map((e) => e.value is List ? (e.value as List).join(' ') : '${e.value}').join('; ');
    }
    if (body is List) return body.join('; ');
    return 'Ошибка сервера ($code)';
  }
}
