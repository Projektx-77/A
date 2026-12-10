import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/widgets.dart';

import '../core/api_client.dart';
import '../core/database.dart';
import '../core/models.dart';
import '../core/server_config.dart';
import 'data_store.dart';

enum SyncPhase { idle, checking, sending, receiving }

/// Автоматическая синхронизация с Django.
///
/// • Как только у телефона появляется сеть (Wi-Fi или мобильный интернет) —
///   ищет сервер (интернет-адрес, затем локальный), отправляет очередь и
///   забирает свежие остатки/балансы.
/// • Если сервер (компьютер) выключен или без интернета — операции ждут в
///   очереди на телефоне и уйдут, как только сервер станет доступен
///   (проверка каждые 30 секунд, при смене сети и при открытии приложения).
/// • Повторная отправка безопасна: сервер узнаёт операцию по uuid.
class SyncService extends ChangeNotifier with WidgetsBindingObserver {
  SyncService(this.store) {
    store.onOperationSaved = () => syncNow();
  }

  final DataStore store;
  final _db = AppDatabase.instance;
  final _api = ApiClient.instance;

  StreamSubscription<List<ConnectivityResult>>? _connSub;
  Timer? _timer;
  bool _started = false;
  Future<void>? _running;

  static const _pullDays = 14;

  SyncPhase phase = SyncPhase.idle;
  bool hasNetwork = true;
  String? activeUrl; // сервер, который ответил последним
  bool serverReachable = false;
  bool needsRelogin = false;
  DateTime? lastSuccess;
  String? lastError;

  bool get isBusy => phase != SyncPhase.idle;

  void start() {
    if (_started) return;
    _started = true;
    WidgetsBinding.instance.addObserver(this);
    _connSub = Connectivity().onConnectivityChanged.listen((results) {
      final online = results.any((r) => r != ConnectivityResult.none);
      final cameOnline = online && !hasNetwork;
      hasNetwork = online;
      notifyListeners();
      if (cameOnline) syncNow(fresh: true);
    });
    Connectivity().checkConnectivity().then((results) {
      hasNetwork = results.any((r) => r != ConnectivityResult.none);
      notifyListeners();
    });
    _timer = Timer.periodic(const Duration(seconds: 30), (_) => _tick());
    syncNow();
  }

  void stop() {
    _started = false;
    WidgetsBinding.instance.removeObserver(this);
    _connSub?.cancel();
    _timer?.cancel();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) syncNow(fresh: true);
  }

  void _tick() {
    if (!hasNetwork || needsRelogin) return;
    final stale = lastSuccess == null || DateTime.now().difference(lastSuccess!) > const Duration(minutes: 5);
    if (store.pendingCount > 0 || stale) syncNow();
  }

  /// Запустить синхронизацию (если уже идёт — дождаться её).
  /// [fresh] — проверить все адреса серверов без кэша ошибок.
  Future<void> syncNow({bool fresh = false}) {
    return _running ??= _run(fresh).whenComplete(() => _running = null);
  }

  void _setPhase(SyncPhase p) {
    phase = p;
    notifyListeners();
  }

  Future<void> _run(bool fresh) async {
    if (!ServerConfig.instance.isConfigured) {
      lastError = 'Не указан адрес сервера';
      notifyListeners();
      return;
    }
    try {
      _setPhase(SyncPhase.checking);
      final url = await ServerConfig.instance.findReachable(fresh: fresh);
      activeUrl = url ?? activeUrl;
      serverReachable = url != null;
      if (url == null) {
        lastError = hasNetwork
            ? 'Сервер недоступен. Данные сохранены на телефоне и отправятся автоматически'
            : 'Нет сети. Данные сохранены на телефоне';
        return;
      }

      _setPhase(SyncPhase.sending);
      await _push(url);

      _setPhase(SyncPhase.receiving);
      await _pull(url);

      needsRelogin = false;
      lastError = null;
      lastSuccess = DateTime.now();
    } on AuthExpiredException catch (e) {
      needsRelogin = true;
      lastError = e.message;
    } on ApiException catch (e) {
      lastError = e.message;
    } catch (e) {
      lastError = 'Ошибка синхронизации: $e';
    } finally {
      await store.reload();
      _setPhase(SyncPhase.idle);
    }
  }

  Future<void> _push(String url) async {
    final queue = await _db.queue();
    for (var i = 0; i < queue.length; i += 50) {
      final batch = queue.skip(i).take(50).toList();
      final res = await _api.post(url, '/api/sync/push/', {
        'operations': [
          for (final op in batch)
            {
              'uuid': op.uuid,
              'type': op.type.code,
              'created_at': op.createdAt.toUtc().toIso8601String(),
              'data': op.data,
            }
        ],
      }) as Map<String, dynamic>;

      for (final r in (res['results'] as List).cast<Map<String, dynamic>>()) {
        final uuid = r['uuid'] as String;
        final status = r['status'] as String;
        final total = r['total_price']?.toString();
        if (status == 'ok' || status == 'duplicate') {
          await _db.markResult(uuid, status: OpStatus.synced, serverId: r['server_id'] as int?, total: total);
        } else if (status == 'rejected') {
          await _db.markResult(uuid, status: OpStatus.rejected, error: _errors(r['errors']));
        } else {
          await _db.markResult(uuid, status: OpStatus.error, error: _errors(r['errors']), incAttempts: true);
        }
      }
    }
  }

  Future<void> _pull(String url) async {
    // Отправленные, но ещё не подтверждённые снимком операции
    final unconfirmed = await _db.syncedNotInSnapshotOps();
    final data = await _api.get(url, '/api/sync/pull/?days=$_pullDays') as Map<String, dynamic>;

    await _db.putCache({
      'server_time': data['server_time'],
      'me': data['me'],
      'money': data['money'],
      'categories': data['categories'],
      'products': data['products'],
      'shops': data['shops'],
      'shop_shelves': data['shop_shelves'] ?? const [],
      'shop_fridges': data['shop_fridges'] ?? const [],
      'warehouses': data['warehouses'],
      'warehouse_stock': data['warehouse_stock'],
      'vehicle_stock': data['vehicle_stock'],
    });
    final ops = <Operation>[];
    final seenUuids = <String>{};
    final byType = (data['operations'] as Map<String, dynamic>?) ?? const {};
    byType.forEach((code, rows) {
      final type = OpType.fromCode(code);
      if (type == null) return;
      for (final row in (rows as List).cast<Map<String, dynamic>>()) {
        final op = _serverOperation(type, row);
        ops.add(op);
        if (op.origin == 'local') seenUuids.add(op.uuid);
      }
    });
    await _db.upsertServerOperations(ops);
    await _db.purgeOld(const Duration(days: 30));

    // «Учтёнными в снимке» считаем только операции, которые сервер реально
    // вернул в списке (uuid = client_uuid с телефона), и совсем старые —
    // они старше окна выгрузки и в список не попадают, но их эффект уже
    // в остатках. Операция, отправленная на другой сервер (например, на
    // компьютер дилера, который ещё не переслал её на центральный), в этом
    // снимке отсутствует — остаётся «неприменённой», и её эффект продолжает
    // учитываться локально, а не теряется.
    final serverTime = DateTime.tryParse('${data['server_time']}') ?? DateTime.now();
    final horizon = serverTime.toUtc().subtract(const Duration(days: _pullDays));
    await _db.markInSnapshot([
      for (final o in unconfirmed)
        if (seenUuids.contains(o.uuid) || o.createdAt.toUtc().isBefore(horizon)) o.uuid,
    ]);
  }

  static Operation _serverOperation(OpType type, Map<String, dynamic> j) {
    final uuid = (j['client_uuid'] as String?) ?? 'srv-${type.code}-${j['id']}';
    final dateRaw = (j['sent_at'] ?? j['payment_date'] ?? j['date_sent'] ?? j['date_returned']) as String?;
    var created = DateTime.tryParse(dateRaw ?? '') ?? DateTime.now();
    if (dateRaw != null && dateRaw.length == 10) {
      created = DateTime(created.year, created.month, created.day, 12); // только дата — середина дня
    }
    final isMoney = type == OpType.shopPayment || type == OpType.dealerPayment;
    return Operation(
      uuid: uuid,
      type: type,
      data: {
        for (final k in [
          'shop', 'product', 'warehouse', 'category', 'units_count', 'kg_count', 'block_count', 'box_count',
          'discount_percentage', 'amount', 'payment_method', 'description',
        ])
          if (j[k] != null) k: j[k],
      },
      info: {
        if (j['shop_name'] != null) 'shop_name': j['shop_name'],
        if (j['product_name'] != null) 'product_name': j['product_name'],
        if (j['warehouse_name'] != null) 'warehouse_name': j['warehouse_name'],
        if (j['payment_method'] != null) 'method': PayMethod.fromCode(j['payment_method'] as String).label,
      },
      total: dec(isMoney ? j['amount'] : j['total_price']),
      createdAt: created.toUtc(),
      status: OpStatus.synced,
      serverId: j['id'] as int?,
      inSnapshot: true,
      origin: j['client_uuid'] == null ? 'server' : 'local',
    );
  }

  static String _errors(Object? errors) {
    if (errors is Map) {
      return errors.values.map((v) => v is List ? v.join(' ') : '$v').join('\n');
    }
    return errors?.toString() ?? 'Ошибка';
  }

  @override
  void dispose() {
    stop();
    super.dispose();
  }
}
