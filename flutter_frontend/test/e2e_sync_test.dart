// Сквозная проверка синхронизации с настоящим Django-сервером.
// Запуск (сервер на копии базы!):
//   set E2E_SERVER=http://127.0.0.1:8123
//   set E2E_USER=...  set E2E_PASS=...
//   flutter test test/e2e_sync_test.dart
// Без E2E_SERVER тест пропускается.
import 'dart:io';

import 'package:decimal/decimal.dart';
import 'package:flutter_frontend/core/calc.dart';
import 'package:flutter_frontend/core/database.dart';
import 'package:flutter_frontend/core/models.dart';
import 'package:flutter_frontend/core/server_config.dart';
import 'package:flutter_frontend/services/auth_service.dart';
import 'package:flutter_frontend/services/data_store.dart';
import 'package:flutter_frontend/services/sync_service.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  final server = Platform.environment['E2E_SERVER'];
  final user = Platform.environment['E2E_USER'] ?? '';
  final pass = Platform.environment['E2E_PASS'] ?? '';

  setUpAll(() async {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final path = await databaseFactory.getDatabasesPath();
    final f = File('$path/trade_offline_v3.db');
    if (f.existsSync()) f.deleteSync();
  });

  test('полный цикл: вход → pull → оффлайн операции → push без дублей', () async {
    // Несуществующий / неверный адрес не принимается
    expect((await ServerConfig.check('999.999.999.999')).ok, isFalse);
    expect((await ServerConfig.check('192.168.254.254:8000', timeout: const Duration(seconds: 2))).ok, isFalse);
    final ok = await ServerConfig.check(server!);
    expect(ok.ok, isTrue, reason: ok.message);

    final auth = AuthService();
    await auth.init();
    await ServerConfig.instance.save(local: ok.url);
    expect(await auth.login(ok.url, user, pass), isNull);

    final store = DataStore();
    final sync = SyncService(store);
    await sync.syncNow();
    expect(sync.lastError, isNull);
    expect(store.hasData, isTrue);
    expect(store.products, isNotEmpty);
    expect(store.shops, isNotEmpty);

    final vehicle = store.vehicleProducts();
    expect(vehicle, isNotEmpty, reason: 'в машине должен быть товар');
    final (product, stockBefore) = vehicle.first;
    final shop = store.shops.first;
    final balanceBefore = store.shopBalance(shop.id);

    // --- «Нет связи»: сервер недоступен, операции копятся в очереди
    await ServerConfig.instance.save(local: 'http://127.0.0.1:9');
    final one = product.unitsInBlock != null || product.weightPerBlockKg != null ? Qty(blocks: 1) : Qty(units: 1);
    expect(
        await store.saveTrade(OpType.shopDelivery, p: product, q: one, shop: shop, discount: Decimal.zero), isNull);
    expect(
        await store.saveShopPayment(shop: shop, amount: Decimal.parse('5.00'), method: PayMethod.cash), isNull);
    await sync.syncNow();
    expect(sync.serverReachable, isFalse);
    expect(store.pendingCount, 2);

    // Оффлайн: остаток машины и долг магазина уже пересчитаны на телефоне
    final delivery = store.operations.firstWhere((o) => o.type == OpType.shopDelivery && o.status == OpStatus.pending);
    expect(store.shopBalance(shop.id), balanceBefore + delivery.total - Decimal.parse('5.00'));
    final beforeAmount = Calc.compareStock(product, stockBefore, Qty.zero).available;
    final afterAmount = Calc.compareStock(product, store.vehicleStock(product.id), Qty.zero).available;
    expect(afterAmount, lessThan(beforeAmount));

    // Слишком много товара — не сохраняется (как в Django)
    final tooMuch = await store.saveTrade(OpType.shopDelivery,
        p: product, q: Qty(boxes: 100000), shop: shop, discount: Decimal.zero);
    expect(tooMuch, anyOf(contains('Недостаточно'), contains('коробок')));

    // --- Связь появилась: всё уходит на сервер
    await ServerConfig.instance.save(local: ok.url);
    await sync.syncNow();
    expect(sync.lastError, isNull);
    expect(store.pendingCount, 0);
    final sent = store.operations.where((o) => o.uuid == delivery.uuid).single;
    expect(sent.status, OpStatus.synced);
    expect(sent.serverId, isNotNull);
    expect(sent.total, delivery.total, reason: 'сумма телефона = сумма Django');

    // Снимок сервера уже учитывает операции → баланс не удваивается
    expect(store.shopBalance(shop.id), balanceBefore + delivery.total - Decimal.parse('5.00'));

    // --- Повторная отправка той же операции не создаёт дубль
    final db = AppDatabase.instance;
    await db.markResult(delivery.uuid, status: OpStatus.pending);
    await store.reload();
    await sync.syncNow();
    final again = store.operations.where((o) => o.uuid == delivery.uuid).single;
    expect(again.status, OpStatus.synced);
    expect(again.serverId, sent.serverId, reason: 'сервер вернул ту же запись, а не новую');

    // --- Деньги дилеру: больше, чем есть, нельзя
    final cash = store.money(PayMethod.cash);
    final tooMuchMoney =
        await store.saveDealerPayment(amount: cash + Decimal.parse('1000'), method: PayMethod.cash);
    expect(tooMuchMoney, contains('Недостаточно средств'));
    expect(await store.saveDealerPayment(amount: Decimal.parse('1.00'), method: PayMethod.cash), isNull);
    await sync.syncNow();
    expect(store.pendingCount, 0);
    expect(store.rejected, isEmpty);

    // Итоги за сегодня
    final today = store.totalOn(DateTime.now(), OpType.shopDelivery);
    expect(today.count, greaterThanOrEqualTo(1));
  }, skip: server == null ? 'E2E_SERVER не задан' : false, timeout: const Timeout(Duration(minutes: 3)));
}
