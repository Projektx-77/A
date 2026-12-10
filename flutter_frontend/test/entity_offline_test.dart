import 'dart:io';

import 'package:decimal/decimal.dart';
import 'package:flutter_frontend/core/database.dart';
import 'package:flutter_frontend/core/models.dart';
import 'package:flutter_frontend/services/data_store.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

/// Оффлайн-CRUD магазинов/полок/холодильников без сервера (sqflite_ffi).
void main() {
  setUpAll(() async {
    sqfliteFfiInit();
    databaseFactory = databaseFactoryFfi;
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final path = await databaseFactory.getDatabasesPath();
    final f = File('$path/trade_offline_v3.db');
    if (f.existsSync()) f.deleteSync();
  });

  test('создание магазина оффлайн: временный id, uuid, операция в очереди', () async {
    final store = DataStore();
    await store.reload();

    expect(await store.saveShop(name: 'Новый магазин', phone: '+993 65 000000'), isNull);
    expect(store.shops, hasLength(1));
    final shop = store.shops.single;
    expect(shop.isLocal, isTrue);
    expect(shop.id, lessThan(0));
    expect(shop.clientUuid, isNotNull);

    final op = store.operations.singleWhere((o) => o.type == OpType.shopSave);
    expect(op.status, OpStatus.pending);
    expect(op.data['client_uuid'], shop.clientUuid);
    expect(op.data['name'], 'Новый магазин');
  });

  test('редактирование магазина создаёт вторую операцию, uuid сохраняется', () async {
    final store = DataStore();
    await store.reload();
    final shop = store.shops.single;

    expect(await store.saveShop(existing: shop, name: 'Магазин у рынка', phone: shop.phone), isNull);
    final ops = store.operations.where((o) => o.type == OpType.shopSave).toList();
    expect(ops, hasLength(2));
    expect(ops.last.data['client_uuid'], shop.clientUuid);
    expect(store.shops.single.name, 'Магазин у рынка');
  });

  test('полки и холодильники оффлайн + удаление', () async {
    final store = DataStore();
    await store.reload();
    final shop = store.shops.single;

    expect(await store.saveShelf(shop: shop, name: 'Витрина', quantity: 3), isNull);
    expect(await store.saveFridge(shop: shop, quantity: 2, description: 'Морозилка'), isNull);
    expect(store.shelvesOfShop(shop), hasLength(1));
    expect(store.fridgesOfShop(shop), hasLength(1));

    // shop ссылается на uuid магазина — операции тоже
    final shelfOp = store.operations.lastWhere((o) => o.type == OpType.shelfSave);
    expect(shelfOp.data['shop'], shop.clientUuid);

    final shelf = store.shelves.single;
    await store.deleteShelf(shelf, shop);
    expect(store.shelves, isEmpty);
    expect(store.operations.any((o) => o.type == OpType.shelfDelete), isTrue);
    expect(store.fridgesOfShop(shop), hasLength(1));
  });

  test('баланс временного магазина учитывает операции по uuid', () async {
    final store = DataStore();
    // Товар в машине — иначе доставку не сохранить (проверка остатка)
    await AppDatabase.instance.putCache({
      'vehicle_stock': [
        {'product': 1, 'units_count': 100, 'kg_count': '0', 'block_count': 0, 'box_count': 0},
      ],
    });
    await store.reload();
    final shop = store.shops.single;

    // Доставка и оплата на временный магазин — в data['shop'] uuid
    await store.saveTrade(
        OpType.shopDelivery,
        p: Product(id: 1, name: 'T', pricePerUnit: Decimal.parse('10')),
        q: Qty(units: 2),
        shop: shop,
        discount: Decimal.zero);
    await store.saveShopPayment(shop: shop, amount: Decimal.parse('5'), method: PayMethod.cash);

    // 2 шт * 10 = 20 доставка, −5 оплата → долг 15
    expect(store.balanceOf(shop), Decimal.parse('15'));
    expect(store.shopBalance(shop.id), Decimal.parse('15'),
        reason: 'временный магазин тоже в _shopById — баланс находится');
    expect(
        store
            .opsOfShop(shop)
            .where((o) =>
                o.type == OpType.shopDelivery ||
                o.type == OpType.shopReturn ||
                o.type == OpType.shopPayment)
            .length,
        2);
  });

  test('реконсиляция: серверный магазин с тем же uuid заменяет временный', () async {
    final store = DataStore();
    await store.reload();
    final shop = store.shops.single;
    final cu = shop.clientUuid!;

    // Операции магазина уже отправлены — локальная правка не должна
    // блокировать замену временного id на серверный
    final db = AppDatabase.instance;
    for (final o in store.operations.where((o) => o.type == OpType.shopSave)) {
      await db.markResult(o.uuid, status: OpStatus.synced);
    }
    await store.reload();

    // Сервер прислал магазин с тем же client_uuid и настоящим id/кодом
    await AppDatabase.instance.putCache({
      'shops': [
        {
          'id': 42,
          'name': 'Магазин у рынка',
          'owner_name': 'Иван',
          'phone': '+993 65 000000',
          'coa_code': 'M-00007',
          'location': '',
          'initial_debt': '0',
          'client_uuid': cu,
          'balance': '100.00',
        }
      ],
      'shop_shelves': [
        {'id': 9, 'shop': 42, 'name': 'Витрина', 'quantity': 3, 'client_uuid': 'shelf-cu-1'},
      ],
      'shop_fridges': const [],
    });
    await store.reload();

    final s = store.shops.singleWhere((x) => x.clientUuid == cu);
    expect(s.id, 42, reason: 'временный id заменён серверным');
    expect(s.code, 'M-00007');
    expect(s.isLocal, isFalse);
    expect(store.balanceOf(s), Decimal.parse('115.00'),
        reason: '100 с сервера + 20 доставка − 5 оплата, ещё не в снимке');

    // Оборудование: серверная полка пришла, локальная удалённая — не воскресла
    expect(store.shelvesOfShop(s), hasLength(1));
  });

  test('удаление полки не воскрешает её из серверного снимка, пока op в очереди', () async {
    final store = DataStore();
    await store.reload();
    final shop = store.shops.single;
    await store.saveShelf(shop: shop, name: 'Полка 2', quantity: 1);
    final shelf = store.shelves.firstWhere((s) => s.name == 'Полка 2');
    await store.deleteShelf(shelf, shop);

    // Сервер (ещё не получивший delete) присылает полку с тем же uuid
    await AppDatabase.instance.putCache({
      'shops': [shop.toJson()],
      'shop_shelves': [
        shelf.toJson()..['id'] = 55,
      ],
      'shop_fridges': const [],
    });
    await store.reload();
    expect(store.shelves.where((s) => s.clientUuid == shelf.clientUuid), isEmpty,
        reason: 'ожидающее удаление прячет серверную версию');
  });
}
