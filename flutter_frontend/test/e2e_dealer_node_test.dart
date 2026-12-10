// Сквозная проверка: телефон ↔ компьютер дилера (Wi-Fi) ↔ центральный сервер.
//   set E2E_NODE=http://192.168.x.x:8202      (сервер дилера, копия данных)
//   set E2E_CENTRAL=http://192.168.x.x:8201   (центральный, копия базы)
//   set E2E_USER=...  set E2E_PASS=...
//   flutter test test/e2e_dealer_node_test.dart
import 'dart:convert';
import 'dart:io';

import 'package:decimal/decimal.dart';
import 'package:flutter_frontend/core/models.dart';
import 'package:flutter_frontend/core/server_config.dart';
import 'package:flutter_frontend/services/auth_service.dart';
import 'package:flutter_frontend/services/data_store.dart';
import 'package:flutter_frontend/services/sync_service.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

Future<Map<String, dynamic>> _json(String method, String url, {String? token, Object? body}) async {
  final h = {'Content-Type': 'application/json', if (token != null) 'Authorization': 'Bearer $token'};
  final r = method == 'GET'
      ? await http.get(Uri.parse(url), headers: h)
      : await http.post(Uri.parse(url), headers: h, body: jsonEncode(body ?? {}));
  return jsonDecode(utf8.decode(r.bodyBytes)) as Map<String, dynamic>;
}

Future<String> _token(String base, String user, String pass) async =>
    (await _json('POST', '$base/api/token/', body: {'username': user, 'password': pass}))['access'] as String;

void main() {
  final node = Platform.environment['E2E_NODE'];
  final central = Platform.environment['E2E_CENTRAL'];
  final user = Platform.environment['E2E_USER'] ?? '';
  final pass = Platform.environment['E2E_PASS'] ?? '';
  final dealerUser = Platform.environment['E2E_DEALER'] ?? '';

  setUpAll(() async {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final path = await databaseFactory.getDatabasesPath();
    final f = File('$path/trade_offline_v3.db');
    if (f.existsSync()) f.deleteSync();
  });

  test('Wi-Fi дилера → сразу в панели; вне Wi-Fi → центральный; потом всё сходится', () async {
    final nodeOk = await ServerConfig.check(node!);
    final centralOk = await ServerConfig.check(central!);
    expect(nodeOk.ok && centralOk.ok, isTrue, reason: '${nodeOk.message} / ${centralOk.message}');

    // Вход у дилера (Wi-Fi), центральный тоже указан
    final auth = AuthService();
    await auth.init();
    await ServerConfig.instance.save(local: nodeOk.url, internet: centralOk.url);
    expect(await auth.login(nodeOk.url, user, pass), isNull);

    final store = DataStore();
    final sync = SyncService(store);
    await sync.syncNow();
    expect(sync.lastError, isNull);
    expect(sync.activeUrl, nodeOk.url, reason: 'в Wi-Fi дилера приоритет у компьютера дилера');

    final shop = store.shops.first;
    final (product, _) = store.vehicleProducts().first;
    final dealerToken = await _token(nodeOk.url, dealerUser, pass);
    final beforeNode = await _json('GET', '${nodeOk.url}/api/node/status/', token: dealerToken);
    final pendingBefore = beforeNode['pending_count'] as int;

    // 1) Доставка в Wi-Fi дилера → сразу на компьютере дилера (баланс магазина вырос)
    final one = product.unitsInBlock != null || product.weightPerBlockKg != null ? Qty(blocks: 1) : Qty(units: 1);
    expect(await store.saveTrade(OpType.shopDelivery, p: product, q: one, shop: shop, discount: Decimal.zero), isNull);
    await sync.syncNow();
    expect(store.pendingCount, 0);
    final delivery = store.operations.lastWhere((o) => o.type == OpType.shopDelivery && o.origin == 'local');
    expect(delivery.isSent, isTrue);

    final phoneToken = await _token(nodeOk.url, user, pass);
    final nodePull = await _json('GET', '${nodeOk.url}/api/sync/pull/?days=1', token: phoneToken);
    final onNode = (nodePull['operations']['shop_delivery'] as List).any((o) => o['client_uuid'] == delivery.uuid);
    expect(onNode, isTrue, reason: 'доставка уже в панели дилера');

    // 2) Ушли из Wi-Fi дилера: компьютер дилера недоступен → телефон сам входит на центральный
    final nodeHost = Uri.parse(nodeOk.url).host;
    await ServerConfig.instance.save(local: 'http://$nodeHost:9', internet: centralOk.url);
    expect(await store.saveShopPayment(shop: shop, amount: Decimal.parse('2.00'), method: PayMethod.cash), isNull);
    await sync.syncNow();
    expect(sync.lastError, isNull, reason: 'авто-вход на центральный по сохранённому логину');
    expect(sync.activeUrl, centralOk.url);
    final payment = store.operations.lastWhere((o) => o.type == OpType.shopPayment && o.origin == 'local');
    expect(payment.isSent, isTrue);

    // 3) Компьютер дилера синхронизируется с центральным → у всех одинаково
    final st = await _json('POST', '${nodeOk.url}/api/node/sync-now/', token: dealerToken);
    expect(st['pending_count'], 0);
    expect(st['last_error'], isNull);
    expect(st['pending_count'] as int, lessThanOrEqualTo(pendingBefore + 1));

    final nodeAfter = await _json('GET', '${nodeOk.url}/api/sync/pull/?days=1', token: phoneToken);
    final centralToken = await _token(centralOk.url, user, pass);
    final centralAfter = await _json('GET', '${centralOk.url}/api/sync/pull/?days=1', token: centralToken);

    bool has(Map<String, dynamic> p, String type, String uuid) =>
        (p['operations'][type] as List).any((o) => o['client_uuid'] == uuid);
    expect(has(centralAfter, 'shop_delivery', delivery.uuid), isTrue, reason: 'доставка дошла до центрального');
    expect(has(nodeAfter, 'shop_payment', payment.uuid), isTrue, reason: 'оплата с центрального пришла дилеру');

    Map<int, String> balances(Map<String, dynamic> p) =>
        {for (final s in (p['shops'] as List)) s['id'] as int: s['balance'].toString()};
    expect(balances(nodeAfter), balances(centralAfter), reason: 'долги магазинов совпадают');
    expect(nodeAfter['money'], centralAfter['money'], reason: 'деньги торгового совпадают');
    List<String> stock(Map<String, dynamic> p) => [
          for (final v in (p['vehicle_stock'] as List))
            '${v['product']}:${v['units_count']}/${v['kg_count']}/${v['block_count']}/${v['box_count']}'
        ]..sort();
    expect(stock(nodeAfter), stock(centralAfter), reason: 'остатки машины совпадают');

    // Ни одной операции дважды
    final cDel = (centralAfter['operations']['shop_delivery'] as List).where((o) => o['client_uuid'] == delivery.uuid);
    expect(cDel.length, 1);
  },
      skip: (node == null || central == null) ? 'E2E_NODE / E2E_CENTRAL не заданы' : false,
      timeout: const Timeout(Duration(minutes: 4)));
}
