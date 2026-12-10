import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

/// Результат проверки адреса сервера.
class ServerCheck {
  final bool ok;
  final String url;
  final String message;
  const ServerCheck(this.ok, this.url, this.message);
}

/// Адреса серверов. Хранятся на телефоне (не теряются после перезапуска).
///
/// localUrl    — компьютер дилера в Wi-Fi (сервер дилера, http://192.168.x.x:8000).
///               Работает без интернета; остатки и суммы в панели дилера меняются сразу.
/// internetUrl — центральный сервер в интернете (когда телефон не в Wi-Fi дилера).
///
/// Синхронизация сама выбирает доступный: сначала компьютер дилера, потом центральный.
/// Операция уходит только один раз (uuid), серверы потом сами обмениваются данными.
class ServerConfig {
  ServerConfig._();
  static final ServerConfig instance = ServerConfig._();

  static const _kInternet = 'server_internet_url';
  static const _kLocal = 'server_local_url';
  static const serverAppId = 'tproekt';

  /// Значение для [save]: «оставить прежний адрес» (этот адрес не меняем).
  static const keepCurrent = '\u0000keep';

  String? internetUrl;
  String? localUrl;

  /// Адреса, которые недавно не ответили, и когда именно. Чтобы каждая
  /// синхронизация не ждала timeout на выключенном компьютере дилера,
  /// пока телефон работает через интернет.
  final Map<String, DateTime> _failedAt = {};
  static const _retryAfter = Duration(seconds: 60);

  List<String> get urls => [
        if (localUrl != null && localUrl!.isNotEmpty) localUrl!,
        if (internetUrl != null && internetUrl!.isNotEmpty) internetUrl!,
      ];

  bool get isConfigured => urls.isNotEmpty;

  Future<void> load() async {
    final prefs = await SharedPreferences.getInstance();
    internetUrl = prefs.getString(_kInternet);
    localUrl = prefs.getString(_kLocal);
  }

  /// Сохраняет адреса. Не переданный параметр (или [keepCurrent]) оставляет
  /// прежний адрес, null или пустая строка — удаляет его.
  ///
  /// Так адрес центрального сервера не теряется, когда его сейчас не видно
  /// (телефон в Wi-Fi дилера без интернета) — операции уйдут туда позже сами.
  Future<void> save({String? internet = keepCurrent, String? local = keepCurrent}) async {
    final prefs = await SharedPreferences.getInstance();
    if (internet != keepCurrent) {
      internetUrl = await _put(prefs, _kInternet, internet);
    }
    if (local != keepCurrent) {
      localUrl = await _put(prefs, _kLocal, local);
    }
  }

  Future<String?> _put(SharedPreferences prefs, String key, String? value) async {
    if (value == null || value.isEmpty) {
      await prefs.remove(key);
      return null;
    }
    await prefs.setString(key, value);
    return value;
  }

  /// Приводит ввод к виду http://host:port без / и /api в конце.
  /// Возвращает null и текст ошибки, если адрес заведомо неверный.
  static (String?, String?) normalize(String input) {
    var s = input.trim();
    if (s.isEmpty) return (null, 'Введите адрес сервера');
    if (!s.startsWith('http://') && !s.startsWith('https://')) s = 'http://$s';
    while (s.endsWith('/')) {
      s = s.substring(0, s.length - 1);
    }
    if (s.endsWith('/api')) s = s.substring(0, s.length - 4);

    final uri = Uri.tryParse(s);
    if (uri == null || uri.host.isEmpty) return (null, 'Неверный адрес');

    // IP-адрес: каждое число 0..255 (раньше принимался даже 999.999.999.999)
    final ipLike = RegExp(r'^\d+(\.\d+)*$');
    if (ipLike.hasMatch(uri.host)) {
      final parts = uri.host.split('.');
      if (parts.length != 4 || parts.any((x) => (int.tryParse(x) ?? 999) > 255)) {
        return (null, 'Неверный IP-адрес: ${uri.host}');
      }
      if (uri.host == '0.0.0.0' || uri.host.startsWith('127.')) {
        return (null, 'Это адрес самого телефона. Укажите IP компьютера (например 192.168.1.10)');
      }
    }
    if (uri.hasPort && (uri.port < 1 || uri.port > 65535)) return (null, 'Неверный порт');

    // Без порта в http-адресе IP почти всегда нужен порт Django 8000
    final withPort = (!uri.hasPort && uri.scheme == 'http' && ipLike.hasMatch(uri.host))
        ? uri.replace(port: 8000)
        : uri;
    final clean = '${withPort.scheme}://${withPort.host}${withPort.hasPort ? ':${withPort.port}' : ''}${withPort.path}';
    return (clean, null);
  }

  /// Реальная проверка: по адресу должен ответить именно наш Django (/api/health/).
  /// Так нельзя сохранить несуществующий IP или чужое устройство.
  static Future<ServerCheck> check(String input, {Duration timeout = const Duration(seconds: 6)}) async {
    final (url, err) = normalize(input);
    if (url == null) return ServerCheck(false, input, err!);
    try {
      final res = await http.get(Uri.parse('$url/api/health/')).timeout(timeout);
      if (res.statusCode == 200) {
        final body = jsonDecode(utf8.decode(res.bodyBytes));
        if (body is Map && body['app'] == serverAppId) {
          return ServerCheck(true, url, 'Сервер найден');
        }
      }
      if (res.statusCode == 404) {
        return ServerCheck(false, url, 'По адресу отвечает другое устройство или старая версия сервера (нет /api/health/)');
      }
      return ServerCheck(false, url, 'Это не сервер приложения (ответ ${res.statusCode})');
    } on TimeoutException {
      return ServerCheck(false, url, 'Нет ответа. Проверьте IP, что компьютер включён и сервер запущен (run_server.bat)');
    } on SocketException catch (e) {
      final m = e.osError?.message ?? e.message;
      return ServerCheck(false, url, 'Адрес недоступен: $m');
    } on FormatException {
      return ServerCheck(false, url, 'По адресу отвечает не сервер приложения');
    } catch (e) {
      return ServerCheck(false, url, 'Ошибка подключения: $e');
    }
  }

  /// Первый отвечающий сервер (компьютер дилера, затем центральный).
  ///
  /// Адрес, не ответивший за последние [_retryAfter], пропускается —
  /// иначе каждый тик синхронизации ждал бы timeout на мёртвом IP.
  /// [fresh] — проверить все адреса без кэша ошибок (ручная синхронизация,
  /// появление сети, повторный вход).
  Future<String?> findReachable({bool fresh = false}) async {
    final now = DateTime.now();
    for (final u in urls) {
      final failed = _failedAt[u];
      if (!fresh && failed != null && now.difference(failed) < _retryAfter) continue;
      final r = await check(u, timeout: Duration(seconds: u == localUrl ? 3 : 6));
      if (r.ok) {
        _failedAt.remove(u);
        return r.url;
      }
      _failedAt[u] = now;
    }
    return null;
  }
}
