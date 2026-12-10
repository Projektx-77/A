import 'package:decimal/decimal.dart';
import 'package:flutter/foundation.dart';
import 'package:uuid/uuid.dart';

import '../core/calc.dart';
import '../core/database.dart';
import '../core/models.dart';

/// Итоги по одному типу операций за день.
class DayTotal {
  final Decimal sum;
  final int count;
  const DayTotal(this.sum, this.count);
}

/// Все данные торгового на телефоне + расчёт с учётом ещё не отправленных операций.
///
/// Остатки/балансы с сервера («снимок» последней синхронизации) + операции,
/// которых ещё нет в снимке = актуальное состояние даже без сети.
class DataStore extends ChangeNotifier {
  final _db = AppDatabase.instance;
  final _uuid = const Uuid();

  /// Вызывается после сохранения операции — чтобы сразу попробовать отправить.
  VoidCallback? onOperationSaved;

  bool loaded = false;
  Me? me;
  DateTime? snapshotTime;
  Map<PayMethod, Decimal> _serverMoney = {for (final m in PayMethod.values) m: Decimal.zero};
  List<ProductCategory> categories = [];
  List<Product> products = [];
  List<Shop> shops = [];
  List<ShopShelf> shelves = [];
  List<ShopFridge> fridges = [];
  List<Warehouse> warehouses = [];
  Map<int, Qty> _serverVehicleStock = {};
  Map<(int, int), Qty> _serverWarehouseStock = {};
  List<Operation> operations = [];

  Map<int, Product> _productById = {};
  Map<int, Shop> _shopById = {};
  Map<String, Shop> _shopByUuid = {};

  /// Неотправленные справочные операции: kind -> {'cu:uuid', 'id:N'}.
  /// Нужны, чтобы локальные правки/удаления не затирались серверным снимком.
  final Map<String, Set<String>> _entSave = {};
  final Map<String, Set<String>> _entDel = {};

  int _tempShopId = -1, _tempShelfId = -1, _tempFridgeId = -1;

  bool get hasData => me != null;

  Product? product(int? id) => id == null ? null : _productById[id];
  Shop? shop(int? id) => id == null ? null : _shopById[id];

  /// Магазин по id или client_uuid — для ссылок из операций и оборудования.
  Shop? shopByRef(Object? ref) {
    if (ref is String) {
      final byUuid = _shopByUuid[ref];
      if (byUuid != null) return byUuid;
      for (final s in shops) {
        if (s.clientUuid == ref) return s;
      }
      return null;
    }
    final id = ref is int ? ref : intOrNull(ref);
    return shop(id);
  }

  /// Оборудование магазина. Ссылка может быть по id (сервер) или по
  /// client_uuid (создан оффлайн) — матчим оба варианта.
  List<ShopShelf> shelvesOfShop(Shop shop) => shelves
      .where((s) => s.shopRef == shop.id ||
          (shop.clientUuid != null && s.shopRef == shop.clientUuid))
      .toList();
  List<ShopFridge> fridgesOfShop(Shop shop) => fridges
      .where((f) => f.shopRef == shop.id ||
          (shop.clientUuid != null && f.shopRef == shop.clientUuid))
      .toList();

  Warehouse? warehouse(int? id) {
    for (final w in warehouses) {
      if (w.id == id) return w;
    }
    return null;
  }

  // ---------------------------------------------------------------- загрузка

  Future<void> reload() async {
    final cache = await _db.getAllCache();
    operations = await _db.operations();
    _computeEntityOps();
    _applyCache(cache);
    loaded = true;
    notifyListeners();
  }

  void _computeEntityOps() {
    _entSave.clear();
    _entDel.clear();
    for (final o in operations) {
      if (o.isSent || !o.type.isEntity) continue;
      final kind = switch (o.type) {
        OpType.shopSave => 'shop',
        OpType.shelfSave || OpType.shelfDelete => 'shelf',
        _ => 'fridge',
      };
      final target = o.type == OpType.shelfDelete || o.type == OpType.fridgeDelete ? _entDel : _entSave;
      final set = target.putIfAbsent(kind, () => {});
      final cu = o.data['client_uuid'];
      final id = intOrNull(o.data['id']);
      if (cu is String && cu.isNotEmpty) set.add('cu:$cu');
      if (id != null && id > 0) set.add('id:$id');
    }
  }

  static Set<String> _refsOf(String? cu, int id) => {
        if (cu != null && cu.isNotEmpty) 'cu:$cu',
        if (id > 0) 'id:$id',
      };

  bool _entPending(String kind, String? cu, int id, {required bool del}) {
    final refs = _refsOf(cu, id);
    final set = (del ? _entDel : _entSave)[kind];
    return set != null && refs.any(set.contains);
  }

  void _applyCache(Map<String, Object?> c) {
    List<Map<String, dynamic>> list(String k) =>
        ((c[k] as List?) ?? const []).cast<Map<String, dynamic>>();

    final meJson = c['me'] as Map<String, dynamic>?;
    me = meJson == null ? null : Me.fromJson(meJson);
    final t = c['server_time'] as String?;
    snapshotTime = t == null ? null : DateTime.tryParse(t);

    final money = (c['money'] as Map<String, dynamic>?) ?? const {};
    _serverMoney = {for (final m in PayMethod.values) m: dec(money[m.code])};

    categories = list('categories').map(ProductCategory.fromJson).toList();
    products = list('products').map(Product.fromJson).toList();
    warehouses = list('warehouses').map(Warehouse.fromJson).toList();

    // Справочники: серверная версия + локальные сущности, которых на сервере
    // ещё нет (созданы оффлайн) или которые правились/удалялись оффлайн.
    shops = _mergeShops(list('shops').map(Shop.fromJson).toList());
    shelves = _mergeShelves(list('shop_shelves').map(ShopShelf.fromJson).toList());
    fridges = _mergeFridges(list('shop_fridges').map(ShopFridge.fromJson).toList());

    _tempShopId = shops.where((s) => s.id < 0).fold(0, (m, s) => s.id < m ? s.id : m) - 1;
    _tempShelfId = shelves.where((s) => s.id < 0).fold(0, (m, s) => s.id < m ? s.id : m) - 1;
    _tempFridgeId = fridges.where((s) => s.id < 0).fold(0, (m, s) => s.id < m ? s.id : m) - 1;

    _productById = {for (final p in products) p.id: p};
    _shopById = {for (final s in shops) s.id: s};
    _shopByUuid = {for (final s in shops) if (s.clientUuid != null) s.clientUuid!: s};

    _serverVehicleStock = {};
    for (final r in list('vehicle_stock').map(StockRow.fromJson)) {
      _serverVehicleStock[r.productId] = r.qty;
    }
    _serverWarehouseStock = {};
    for (final r in list('warehouse_stock').map(StockRow.fromJson)) {
      if (r.warehouseId != null) _serverWarehouseStock[(r.warehouseId!, r.productId)] = r.qty;
    }
  }

  List<Shop> _mergeShops(List<Shop> server) {
    final res = <Shop>[];
    final serverCus = {for (final s in server) if (s.clientUuid != null) s.clientUuid!};
    // Локальные магазины, которых на сервере ещё нет (временные id<0)
    for (final s in shops) {
      if (_entPending('shop', s.clientUuid, s.id, del: true)) continue;
      if (s.isLocal &&
          (s.clientUuid == null || !serverCus.contains(s.clientUuid)) &&
          _entPending('shop', s.clientUuid, s.id, del: false)) {
        res.add(s);
      }
    }
    for (final s in server) {
      // Ожидающее удаление/правка — локальная версия важнее серверной
      if (_entPending('shop', s.clientUuid, s.id, del: true)) continue;
      Shop? local;
      for (final l in shops) {
        final match = s.clientUuid != null
            ? l.clientUuid == s.clientUuid
            : (l.clientUuid == null && l.id == s.id);
        if (match) {
          local = l;
          break;
        }
      }
      res.add(local != null && _entPending('shop', s.clientUuid, s.id, del: false) ? local : s);
    }
    return res;
  }

  List<ShopShelf> _mergeShelves(List<ShopShelf> server) {
    final res = <ShopShelf>[];
    final serverCus = {for (final s in server) if (s.clientUuid != null) s.clientUuid!};
    for (final s in shelves) {
      if (_entPending('shelf', s.clientUuid, s.id, del: true)) continue;
      if (s.isLocal &&
          (s.clientUuid == null || !serverCus.contains(s.clientUuid)) &&
          _entPending('shelf', s.clientUuid, s.id, del: false)) {
        res.add(s);
      }
    }
    for (final s in server) {
      if (_entPending('shelf', s.clientUuid, s.id, del: true)) continue;
      ShopShelf? local;
      for (final l in shelves) {
        final match = s.clientUuid != null
            ? l.clientUuid == s.clientUuid
            : (l.clientUuid == null && l.id == s.id);
        if (match) {
          local = l;
          break;
        }
      }
      res.add(local != null && _entPending('shelf', s.clientUuid, s.id, del: false) ? local : s);
    }
    return res;
  }

  List<ShopFridge> _mergeFridges(List<ShopFridge> server) {
    final res = <ShopFridge>[];
    final serverCus = {for (final f in server) if (f.clientUuid != null) f.clientUuid!};
    for (final f in fridges) {
      if (_entPending('fridge', f.clientUuid, f.id, del: true)) continue;
      if (f.isLocal &&
          (f.clientUuid == null || !serverCus.contains(f.clientUuid)) &&
          _entPending('fridge', f.clientUuid, f.id, del: false)) {
        res.add(f);
      }
    }
    for (final f in server) {
      if (_entPending('fridge', f.clientUuid, f.id, del: true)) continue;
      ShopFridge? local;
      for (final l in fridges) {
        final match = f.clientUuid != null
            ? l.clientUuid == f.clientUuid
            : (l.clientUuid == null && l.id == f.id);
        if (match) {
          local = l;
          break;
        }
      }
      res.add(local != null && _entPending('fridge', f.clientUuid, f.id, del: false) ? local : f);
    }
    return res;
  }

  /// Операции, которых ещё нет в снимке сервера (и которые не отклонены).
  Iterable<Operation> get _unapplied => operations.where((o) => o.isActive && !o.inSnapshot);

  // ---------------------------------------------------------------- остатки и балансы

  /// Остаток в машине по товару с учётом доставок/возвратов, сделанных оффлайн.
  Qty vehicleStock(int productId) {
    final p = product(productId);
    var q = _serverVehicleStock[productId] ?? Qty.zero;
    if (p == null) return q;
    for (final o in _unapplied) {
      if (o.productId != productId) continue;
      switch (o.type) {
        case OpType.shopDelivery:
        case OpType.vehicleReturn:
          q = Calc.adjust(p, q, o.qty, decrease: true);
        case OpType.shopReturn:
        case OpType.vehicleDelivery:
          q = Calc.adjust(p, q, o.qty, decrease: false);
        default:
          break;
      }
    }
    return q;
  }

  Qty warehouseStock(int warehouseId, int productId) {
    final p = product(productId);
    var q = _serverWarehouseStock[(warehouseId, productId)] ?? Qty.zero;
    if (p == null) return q;
    for (final o in _unapplied) {
      if (o.productId != productId || o.warehouseId != warehouseId) continue;
      if (o.type == OpType.vehicleDelivery) q = Calc.adjust(p, q, o.qty, decrease: true);
      if (o.type == OpType.vehicleReturn) q = Calc.adjust(p, q, o.qty, decrease: false);
    }
    return q;
  }

  bool hasWarehouseProduct(int warehouseId, int productId) =>
      _serverWarehouseStock.containsKey((warehouseId, productId));

  /// Товары, которые есть в машине сейчас.
  List<(Product, Qty)> vehicleProducts() {
    final ids = {..._serverVehicleStock.keys, ..._unapplied.map((o) => o.productId).whereType<int>()};
    final res = <(Product, Qty)>[];
    for (final id in ids) {
      final p = product(id);
      if (p == null) continue;
      final q = vehicleStock(id);
      if (!q.isEmpty) res.add((p, q));
    }
    res.sort((a, b) => a.$1.name.compareTo(b.$1.name));
    return res;
  }

  List<(Product, Qty)> warehouseProducts(int warehouseId) {
    final ids = {
      for (final k in _serverWarehouseStock.keys)
        if (k.$1 == warehouseId) k.$2,
    };
    final res = <(Product, Qty)>[];
    for (final id in ids) {
      final p = product(id);
      if (p == null) continue;
      final q = warehouseStock(warehouseId, id);
      if (!q.isEmpty) res.add((p, q));
    }
    res.sort((a, b) => a.$1.name.compareTo(b.$1.name));
    return res;
  }

  /// + магазин должен, − переплата. Магазин может быть временным (id<0) —
  /// матчим и по client_uuid из data['shop'].
  Decimal shopBalance(int shopId) {
    final s = shop(shopId);
    var b = s?.serverBalance ?? Decimal.zero;
    for (final o in _unapplied) {
      if (!_opBelongsToShop(o, s)) continue;
      if (o.type == OpType.shopDelivery) b += o.total;
      if (o.type == OpType.shopReturn || o.type == OpType.shopPayment) b -= o.total;
    }
    return b;
  }

  /// Баланс по магазину, найденному по id или uuid.
  Decimal balanceOf(Shop s) {
    if (s.id > 0) return shopBalance(s.id);
    var b = s.serverBalance;
    for (final o in _unapplied) {
      if (!_opBelongsToShop(o, s)) continue;
      if (o.type == OpType.shopDelivery) b += o.total;
      if (o.type == OpType.shopReturn || o.type == OpType.shopPayment) b -= o.total;
    }
    return b;
  }

  bool _opBelongsToShop(Operation o, Shop? s) {
    if (s == null) return false;
    final su = o.shopUuid;
    if (su != null) return su == s.clientUuid;
    return o.shopId == s.id;
  }

  /// Все активные операции магазина (и с временным id, и с серверным).
  List<Operation> opsOfShop(Shop s) =>
      operations.where((o) => o.isActive && _opBelongsToShop(o, s)).toList();

  /// Деньги у торгового по способу оплаты (собрал с магазинов − сдал дилеру).
  Decimal money(PayMethod m) {
    var v = _serverMoney[m] ?? Decimal.zero;
    for (final o in _unapplied) {
      if (o.method != m) continue;
      if (o.type == OpType.shopPayment) v += o.total;
      if (o.type == OpType.dealerPayment) v -= o.total;
    }
    return v;
  }

  Decimal get moneyTotal => PayMethod.values.fold(Decimal.zero, (s, m) => s + money(m));

  // ---------------------------------------------------------------- за день

  static bool _sameDay(DateTime a, DateTime b) => a.year == b.year && a.month == b.month && a.day == b.day;

  List<Operation> operationsOn(DateTime day, {OpType? type}) {
    final list = operations
        .where((o) => o.isActive && _sameDay(o.createdAt.toLocal(), day) && (type == null || o.type == type))
        .toList();
    list.sort((a, b) => b.createdAt.compareTo(a.createdAt));
    return list;
  }

  DayTotal totalOn(DateTime day, OpType type) {
    final ops = operationsOn(day, type: type);
    return DayTotal(ops.fold(Decimal.zero, (s, o) => s + o.total), ops.length);
  }

  int get unsentCount => operations.where((o) => o.origin == 'local' && !o.isSent).length;
  int get pendingCount =>
      operations.where((o) => o.status == OpStatus.pending || o.status == OpStatus.error).length;
  List<Operation> get rejected => operations.where((o) => o.status == OpStatus.rejected).toList();

  // ---------------------------------------------------------------- создание операций

  Future<void> _save(OpType type, Map<String, dynamic> data, Map<String, dynamic> info, Decimal total) async {
    final op = Operation(
      uuid: _uuid.v4(),
      type: type,
      data: data,
      info: info,
      total: total,
      createdAt: DateTime.now().toUtc(),
    );
    await _db.insertOperation(op);
    operations = await _db.operations();
    notifyListeners();
    onOperationSaved?.call();
  }

  static Map<String, dynamic> _qtyJson(Qty q, int kgScale) => {
        'units_count': q.units,
        'kg_count': q.kg.toStringAsFixed(kgScale),
        'block_count': q.blocks,
        'box_count': q.boxes,
      };

  /// Проверка товара/количества/остатка для операции с товаром. null — всё хорошо.
  String? checkTrade(OpType type, {required Product p, required Qty q, int? warehouseId}) {
    final err = Calc.validateQty(p, q, kgScale: type.kgScale);
    if (err != null) return err;
    switch (type) {
      case OpType.shopDelivery:
      case OpType.vehicleReturn:
        final stock = vehicleStock(p.id);
        if (stock.isEmpty && !_serverVehicleStock.containsKey(p.id)) {
          return type == OpType.shopDelivery ? 'Такой товар отсутствует в машине' : 'Такого товара нет у водителя.';
        }
        if (!Calc.compareStock(p, stock, q).enough) {
          return 'Недостаточно товара в машине! ${Calc.shortageText(p, stock, q)}';
        }
      case OpType.vehicleDelivery:
        if (warehouseId == null) return 'Выберите склад';
        if (!hasWarehouseProduct(warehouseId, p.id)) return 'Товар отсутствует на складе.';
        final stock = warehouseStock(warehouseId, p.id);
        if (!Calc.compareStock(p, stock, q).enough) {
          return 'Недостаточно товара на складе! ${Calc.shortageText(p, stock, q)}';
        }
      default:
        break;
    }
    return null;
  }

  /// Доставка / возврат магазина / товар в машину / возврат на склад.
  Future<String?> saveTrade(
    OpType type, {
    required Product p,
    required Qty q,
    Shop? shop,
    Warehouse? warehouse,
    Decimal? discount,
  }) async {
    if ((type == OpType.shopDelivery || type == OpType.shopReturn) && shop == null) return 'Выберите магазин';
    if ((type == OpType.vehicleDelivery || type == OpType.vehicleReturn) && warehouse == null) return 'Выберите склад';
    if (discount != null && (discount < Decimal.zero || discount > Decimal.fromInt(100))) {
      return 'Скидка должна быть от 0 до 100%';
    }
    final err = checkTrade(type, p: p, q: q, warehouseId: warehouse?.id);
    if (err != null) return err;

    final data = <String, dynamic>{
      'product': p.id,
      if (p.categoryId != null) 'category': p.categoryId,
      if (shop != null) 'shop': shop.serverRef,
      if (warehouse != null) 'warehouse': warehouse.id,
      ..._qtyJson(q, type.kgScale),
      if (discount != null && (type == OpType.shopDelivery || type == OpType.shopReturn))
        'discount_percentage': discount.toStringAsFixed(2),
    };
    final info = <String, dynamic>{
      'product_name': p.name,
      if (shop != null) 'shop_name': shop.name,
      if (warehouse != null) 'warehouse_name': warehouse.name,
    };
    await _save(type, data, info, Calc.totalFor(type, p, q, discount: discount));
    return null;
  }

  Future<String?> saveShopPayment({
    required Shop? shop,
    required Decimal? amount,
    required PayMethod method,
    String description = '',
  }) async {
    if (shop == null) return 'Выберите магазин';
    if (amount == null || amount < Decimal.parse('0.01')) return 'Сумма должна быть не меньше 0.01';
    if (amount.scale > 2) return 'Сумма: не больше 2 знаков после запятой';
    await _save(
      OpType.shopPayment,
      {'shop': shop.serverRef, 'amount': amount.toStringAsFixed(2), 'payment_method': method.code, 'description': description},
      {'shop_name': shop.name, 'method': method.label},
      amount,
    );
    return null;
  }

  Future<String?> saveDealerPayment({
    required Decimal? amount,
    required PayMethod method,
    String cardDestination = 'bank',
    String description = '',
  }) async {
    if (amount == null || amount < Decimal.parse('0.01')) return 'Сумма должна быть не меньше 0.01';
    if (amount.scale > 2) return 'Сумма: не больше 2 знаков после запятой';
    final available = money(method);
    if (amount > available) {
      return 'Недостаточно средств у торгового на ${method.label}. Доступно: ${available.toStringAsFixed(2)}, '
          'требуется: ${amount.toStringAsFixed(2)}';
    }
    await _save(
      OpType.dealerPayment,
      {
        'amount': amount.toStringAsFixed(2),
        'payment_method': method.code,
        if (method == PayMethod.card) 'card_destination': cardDestination,
        'description': description,
      },
      {'method': method.label, 'dealer_name': me?.dealerName ?? ''},
      amount,
    );
    return null;
  }

  // ---------------------------------------------------------------- справочники: магазины, полки, холодильники

  /// Сохранить локальные справочники в кэш — чтобы правки пережили перезапуск
  /// до синхронизации.
  Future<void> _persistEntities() async {
    await _db.putCache({
      'shops': shops.map((s) => s.toJson()).toList(),
      'shop_shelves': shelves.map((s) => s.toJson()).toList(),
      'shop_fridges': fridges.map((f) => f.toJson()).toList(),
    });
  }

  Future<void> _reloadEntities() async {
    operations = await _db.operations();
    _computeEntityOps();
    final cache = await _db.getAllCache();
    _applyCache(cache);
    notifyListeners();
  }

  /// Создать или изменить магазин. Удалять магазины может только дилер —
  /// здесь такой операции нет. Возвращает текст ошибки или null.
  Future<String?> saveShop({
    Shop? existing,
    required String name,
    String owner = '',
    String phone = '',
    String code = '',
    String location = '',
    Decimal? initialDebt,
  }) async {
    final debt = initialDebt ?? Decimal.zero;
    if (name.trim().isEmpty) return 'Введите название магазина';
    if (phone.trim().isEmpty) return 'Введите телефон магазина';
    if (debt < Decimal.zero) return 'Начальный долг не может быть отрицательным';

    final cu = existing?.clientUuid ?? _uuid.v4();
    final shop = existing == null
        ? Shop(
            id: _tempShopId--,
            name: name.trim(),
            owner: owner.trim(),
            phone: phone.trim(),
            code: code.trim(),
            location: location.trim(),
            initialDebt: debt,
            clientUuid: cu,
            serverBalance: Decimal.zero,
          )
        : Shop(
            id: existing.id,
            name: name.trim(),
            owner: owner.trim(),
            phone: phone.trim(),
            code: code.trim(),
            location: location.trim(),
            initialDebt: debt,
            clientUuid: cu,
            serverBalance: existing.serverBalance,
          );

    final data = <String, dynamic>{
      'client_uuid': cu,
      if (existing != null && existing.id > 0) 'id': existing.id,
      'name': shop.name,
      'owner_name': shop.owner,
      'phone': shop.phone,
      'coa_code': shop.code,
      'location': shop.location,
      'initial_debt': shop.initialDebt.toString(),
    };
    await _save(OpType.shopSave, data,
        {'shop_name': shop.name, 'is_new': existing == null}, Decimal.zero);

    shops = [...shops.where((s) => s.id != shop.id && s.clientUuid != cu), shop];
    await _persistEntities();
    await _reloadEntities();
    return null;
  }

  /// Создать/изменить полку магазина.
  Future<String?> saveShelf({
    ShopShelf? existing,
    required Shop shop,
    required String name,
    int quantity = 0,
  }) async {
    if (name.trim().isEmpty) return 'Введите название полки';
    if (quantity < 0) return 'Количество не может быть отрицательным';
    final cu = existing?.clientUuid ?? _uuid.v4();
    final shelf = ShopShelf(
      id: existing?.id ?? _tempShelfId--,
      shopRef: shop.serverRef,
      name: name.trim(),
      quantity: quantity,
      clientUuid: cu,
    );
    final data = <String, dynamic>{
      'client_uuid': cu,
      if (existing != null && existing.id > 0) 'id': existing.id,
      'shop': shop.serverRef,
      'name': shelf.name,
      'quantity': shelf.quantity,
    };
    await _save(OpType.shelfSave, data,
        {'shop_name': shop.name, 'item_name': shelf.name}, Decimal.zero);
    shelves = [...shelves.where((s) => s.id != shelf.id && s.clientUuid != cu), shelf];
    await _persistEntities();
    await _reloadEntities();
    return null;
  }

  /// Создать/изменить холодильник магазина.
  Future<String?> saveFridge({
    ShopFridge? existing,
    required Shop shop,
    required int quantity,
    String description = '',
  }) async {
    if (quantity < 0) return 'Количество не может быть отрицательным';
    final cu = existing?.clientUuid ?? _uuid.v4();
    final fridge = ShopFridge(
      id: existing?.id ?? _tempFridgeId--,
      shopRef: shop.serverRef,
      quantity: quantity,
      description: description.trim(),
      clientUuid: cu,
    );
    final data = <String, dynamic>{
      'client_uuid': cu,
      if (existing != null && existing.id > 0) 'id': existing.id,
      'shop': shop.serverRef,
      'quantity': fridge.quantity,
      'description': fridge.description,
    };
    await _save(OpType.fridgeSave, data,
        {'shop_name': shop.name, 'quantity': '$quantity'}, Decimal.zero);
    fridges = [...fridges.where((f) => f.id != fridge.id && f.clientUuid != cu), fridge];
    await _persistEntities();
    await _reloadEntities();
    return null;
  }

  /// Удалить полку/холодильник (магазин удаляет только дилер — здесь его нет).
  Future<void> deleteShelf(ShopShelf shelf, Shop shop) async {
    await _save(OpType.shelfDelete, {
      'client_uuid': shelf.clientUuid,
      if (shelf.id > 0) 'id': shelf.id,
      'shop': shop.serverRef,
    }, {'shop_name': shop.name, 'item_name': shelf.name}, Decimal.zero);
    shelves = shelves
        .where((s) => s.id != shelf.id &&
            (shelf.clientUuid == null || s.clientUuid != shelf.clientUuid))
        .toList();
    await _persistEntities();
    await _reloadEntities();
  }

  Future<void> deleteFridge(ShopFridge fridge, Shop shop) async {
    await _save(OpType.fridgeDelete, {
      'client_uuid': fridge.clientUuid,
      if (fridge.id > 0) 'id': fridge.id,
      'shop': shop.serverRef,
    }, {'shop_name': shop.name}, Decimal.zero);
    fridges = fridges
        .where((f) => f.id != fridge.id &&
            (fridge.clientUuid == null || f.clientUuid != fridge.clientUuid))
        .toList();
    await _persistEntities();
    await _reloadEntities();
  }

  /// Удалить ещё не отправленную (или отклонённую) операцию.
  Future<void> deleteOperation(Operation op) async {
    if (op.isSent) return;
    await _db.deleteOperation(op.uuid);
    operations = await _db.operations();
    notifyListeners();
  }

  Future<void> clear() async {
    me = null;
    operations = [];
    products = [];
    shops = [];
    shelves = [];
    fridges = [];
    categories = [];
    warehouses = [];
    _serverVehicleStock = {};
    _serverWarehouseStock = {};
    _productById = {};
    _shopById = {};
    loaded = false;
    notifyListeners();
  }
}
