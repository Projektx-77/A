import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../core/api_client.dart';
import '../core/database.dart';
import '../core/server_config.dart';

/// Вход торгового. После первого входа приложение открывается и без сети.
class AuthService extends ChangeNotifier {
  static const _storage = FlutterSecureStorage();
  static const _kUser = 'auth_user';

  Map<String, dynamic>? _user;
  bool _loading = true;

  bool get isLoading => _loading;
  bool get isAuthenticated => _user != null;
  String get username => (_user?['username'] ?? '') as String;
  int? get salespersonId => _user?['salesperson_id'] as int?;

  Future<void> init() async {
    await ServerConfig.instance.load();
    await ApiClient.instance.loadTokens();
    final raw = await _storage.read(key: _kUser);
    if (raw != null && ApiClient.instance.hasTokens) {
      _user = jsonDecode(raw) as Map<String, dynamic>;
    }
    _loading = false;
    notifyListeners();
  }

  /// Возвращает текст ошибки или null при успехе.
  Future<String?> login(String baseUrl, String username, String password) async {
    try {
      final res = await ApiClient.instance.login(baseUrl, username, password);
      final user = res['user'] as Map<String, dynamic>;
      if (user['role'] != 'salesperson' || user['salesperson_id'] == null) {
        await ApiClient.instance.clearTokens();
        return 'Приложение только для торговых. Этот пользователь: ${user['role']}';
      }
      // Другой торговый на этом телефоне — не смешиваем данные
      final prevRaw = await _storage.read(key: _kUser);
      if (prevRaw != null) {
        final prev = jsonDecode(prevRaw) as Map<String, dynamic>;
        if (prev['salesperson_id'] != user['salesperson_id']) {
          await AppDatabase.instance.clearAll();
        }
      }
      _user = user;
      await _storage.write(key: _kUser, value: jsonEncode(user));
      notifyListeners();
      return null;
    } on ApiException catch (e) {
      return e.message;
    } catch (e) {
      return 'Ошибка входа: $e';
    }
  }

  /// Повторный вход, когда токен истёк (данные и очередь не удаляются).
  Future<String?> relogin(String baseUrl, String password) => login(baseUrl, username, password);

  Future<void> logout() async {
    await ApiClient.instance.clearTokens();
    await _storage.delete(key: _kUser);
    await AppDatabase.instance.clearAll();
    _user = null;
    notifyListeners();
  }
}
