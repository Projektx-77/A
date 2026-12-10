import 'dart:convert';

import 'package:decimal/decimal.dart';

/// Число из JSON Django (строка "12.50", число или null) → Decimal.
Decimal dec(Object? v) => decOrNull(v) ?? Decimal.zero;

Decimal? decOrNull(Object? v) {
  if (v == null) return null;
  if (v is Decimal) return v;
  if (v is int) return Decimal.fromInt(v);
  if (v is num) return Decimal.parse(v.toString());
  if (v is String) return Decimal.tryParse(v.trim().replaceAll(',', '.'));
  return null;
}

int? intOrNull(Object? v) {
  if (v == null) return null;
  if (v is int) return v;
  if (v is num) return v.toInt();
  if (v is String) return int.tryParse(v);
  return null;
}

/// Количество товара в четырёх единицах, как в Django (units/kg/block/box).
class Qty {
  final int units;
  final Decimal kg;
  final int blocks;
  final int boxes;

  Qty({this.units = 0, Decimal? kg, this.blocks = 0, this.boxes = 0}) : kg = kg ?? Decimal.zero;

  static final Qty zero = Qty();

  bool get isEmpty => units == 0 && kg == Decimal.zero && blocks == 0 && boxes == 0;

  factory Qty.fromJson(Map<String, dynamic> j) => Qty(
        units: intOrNull(j['units_count']) ?? 0,
        kg: dec(j['kg_count']),
        blocks: intOrNull(j['block_count']) ?? 0,
        boxes: intOrNull(j['box_count']) ?? 0,
      );
}

class Product {
  final int id;
  final String name;
  final int? categoryId;
  final String categoryName;
  final String? code;
  final Decimal? pricePerUnit;
  final Decimal? pricePerKg;
  final int? unitsInBlock;
  final Decimal? weightPerBlockKg;
  final int? blocksInBox;
  final Decimal? weightBlocksInBox;
  final int? manualUnitsPerBox;
  final Decimal? manualWeightPerBox;
  final int? unitsPerBox;
  final Decimal? weightPerBox;

  const Product({
    required this.id,
    required this.name,
    this.categoryId,
    this.categoryName = '',
    this.code,
    this.pricePerUnit,
    this.pricePerKg,
    this.unitsInBlock,
    this.weightPerBlockKg,
    this.blocksInBox,
    this.weightBlocksInBox,
    this.manualUnitsPerBox,
    this.manualWeightPerBox,
    this.unitsPerBox,
    this.weightPerBox,
  });

  factory Product.fromJson(Map<String, dynamic> j) => Product(
        id: j['id'] as int,
        name: (j['name'] ?? '') as String,
        categoryId: intOrNull(j['category']),
        categoryName: (j['category_name'] ?? '') as String,
        code: j['coa_code'] as String?,
        pricePerUnit: decOrNull(j['price_per_unit']),
        pricePerKg: decOrNull(j['price_per_kg']),
        unitsInBlock: intOrNull(j['units_in_block']),
        weightPerBlockKg: decOrNull(j['weight_per_block_kg']),
        blocksInBox: intOrNull(j['blocks_in_box']),
        weightBlocksInBox: decOrNull(j['weight_blocks_in_box']),
        manualUnitsPerBox: intOrNull(j['manual_units_per_box']),
        manualWeightPerBox: decOrNull(j['manual_weight_per_box']),
        unitsPerBox: intOrNull(j['units_per_box']),
        weightPerBox: decOrNull(j['weight_per_box']),
      );
}

class ProductCategory {
  final int id;
  final String name;
  const ProductCategory(this.id, this.name);
  factory ProductCategory.fromJson(Map<String, dynamic> j) => ProductCategory(j['id'] as int, (j['name'] ?? '') as String);
}

class Shop {
  final int id;
  final String name;
  final String owner;
  final String phone;
  final String code;
  final String location;
  final Decimal initialDebt;

  /// uuid, который телефон сгенерировал при создании оффлайн. Стабилен
  /// между серверами — по нему матчим магазин до и после синхронизации.
  final String? clientUuid;

  /// Баланс с сервера на момент последней синхронизации:
  /// + магазин должен нам, − переплата (мы должны магазину).
  final Decimal serverBalance;

  Shop({
    required this.id,
    required this.name,
    this.owner = '',
    this.phone = '',
    this.code = '',
    this.location = '',
    Decimal? initialDebt,
    this.clientUuid,
    required this.serverBalance,
  }) : initialDebt = initialDebt ?? Decimal.zero;

  /// true — создан на телефоне и ещё не отправлен (временный отрицательный id).
  bool get isLocal => id < 0;

  /// Ключ ссылки на магазин: uuid приоритетнее id — переживает замену
  /// временного id на серверный после синхронизации.
  String? get uuid => clientUuid;

  /// Значение поля 'shop' в данных операции: uuid-строка или id.
  Object get serverRef => clientUuid ?? id;

  factory Shop.fromJson(Map<String, dynamic> j) => Shop(
        id: j['id'] as int,
        name: (j['name'] ?? '') as String,
        owner: (j['owner_name'] ?? '') as String,
        phone: (j['phone'] ?? '') as String,
        code: (j['coa_code'] ?? '') as String,
        location: (j['location'] ?? '') as String,
        initialDebt: dec(j['initial_debt']),
        clientUuid: j['client_uuid'] as String?,
        serverBalance: dec(j['balance']),
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'name': name,
        'owner_name': owner,
        'phone': phone,
        'coa_code': code,
        'location': location,
        'initial_debt': initialDebt.toString(),
        'client_uuid': clientUuid,
        'balance': serverBalance.toString(),
      };
}

/// Полка магазина (оффлайн CRUD как у магазина).
class ShopShelf {
  final int id;
  final Object shopRef; // uuid магазина или его id — как в data['shop']
  final String name;
  final int quantity;
  final String? clientUuid;

  const ShopShelf({
    required this.id,
    required this.shopRef,
    required this.name,
    this.quantity = 0,
    this.clientUuid,
  });

  bool get isLocal => id < 0;

  factory ShopShelf.fromJson(Map<String, dynamic> j) => ShopShelf(
        id: j['id'] as int,
        shopRef: j['shop'] is String ? j['shop'] as String : (j['shop'] as int? ?? 0),
        name: (j['name'] ?? '') as String,
        quantity: intOrNull(j['quantity']) ?? 0,
        clientUuid: j['client_uuid'] as String?,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'shop': shopRef is String ? shopRef : (shopRef as int?) ?? 0,
        'name': name,
        'quantity': quantity,
        'client_uuid': clientUuid,
      };
}

/// Холодильник магазина.
class ShopFridge {
  final int id;
  final Object shopRef;
  final int quantity;
  final String description;
  final String? clientUuid;

  const ShopFridge({
    required this.id,
    required this.shopRef,
    this.quantity = 0,
    this.description = '',
    this.clientUuid,
  });

  bool get isLocal => id < 0;

  factory ShopFridge.fromJson(Map<String, dynamic> j) => ShopFridge(
        id: j['id'] as int,
        shopRef: j['shop'] is String ? j['shop'] as String : (j['shop'] as int? ?? 0),
        quantity: intOrNull(j['quantity']) ?? 0,
        description: (j['description'] ?? '') as String,
        clientUuid: j['client_uuid'] as String?,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'shop': shopRef is String ? shopRef : (shopRef as int?) ?? 0,
        'quantity': quantity,
        'description': description,
        'client_uuid': clientUuid,
      };
}

class Warehouse {
  final int id;
  final String name;
  const Warehouse(this.id, this.name);
  factory Warehouse.fromJson(Map<String, dynamic> j) => Warehouse(j['id'] as int, (j['location'] ?? 'Склад') as String);
}

class StockRow {
  final int productId;
  final int? warehouseId;
  final Qty qty;
  const StockRow(this.productId, this.warehouseId, this.qty);

  factory StockRow.fromJson(Map<String, dynamic> j) =>
      StockRow(j['product'] as int, intOrNull(j['warehouse']), Qty.fromJson(j));
}

class Me {
  final int salespersonId;
  final String name;
  final int? dealerId;
  final String dealerName;
  final int? driverId;
  final String driverName;
  final String vehiclePlate;

  const Me({
    required this.salespersonId,
    required this.name,
    this.dealerId,
    this.dealerName = '',
    this.driverId,
    this.driverName = '',
    this.vehiclePlate = '',
  });

  factory Me.fromJson(Map<String, dynamic> j) {
    final sp = (j['salesperson'] ?? {}) as Map<String, dynamic>;
    final dealer = j['dealer'] as Map<String, dynamic>?;
    final driver = j['driver'] as Map<String, dynamic>?;
    final vehicle = j['vehicle'] as Map<String, dynamic>?;
    return Me(
      salespersonId: sp['id'] as int,
      name: (sp['name'] ?? '') as String,
      dealerId: dealer?['id'] as int?,
      dealerName: (dealer?['name'] ?? '') as String,
      driverId: driver?['id'] as int?,
      driverName: (driver?['name'] ?? '') as String,
      vehiclePlate: (vehicle?['license_plate'] ?? '') as String,
    );
  }
}

enum PayMethod {
  cash('cash', 'Наличные'),
  card('card', 'Карта'),
  bank('bank', 'Счёт');

  final String code;
  final String label;
  const PayMethod(this.code, this.label);

  static PayMethod fromCode(String? c) => PayMethod.values.firstWhere((m) => m.code == c, orElse: () => PayMethod.cash);
}

enum OpType {
  shopDelivery('shop_delivery', 'Доставка'),
  shopPayment('shop_payment', 'Оплата'),
  shopReturn('shop_return', 'Возврат'),
  vehicleDelivery('vehicle_delivery', 'Товар в машину'),
  vehicleReturn('vehicle_return', 'Возврат на склад'),
  dealerPayment('dealer_payment', 'Деньги дилеру'),
  shopSave('shop_save', 'Магазин'),
  shelfSave('shop_shelf_save', 'Полка'),
  shelfDelete('shop_shelf_delete', 'Удаление полки'),
  fridgeSave('shop_fridge_save', 'Холодильник'),
  fridgeDelete('shop_fridge_delete', 'Удаление холодильника');

  final String code;
  final String label;
  const OpType(this.code, this.label);

  static OpType? fromCode(String c) {
    for (final t in OpType.values) {
      if (t.code == c) return t;
    }
    return null;
  }

  /// Точность кг на сервере: ShopDelivery/VehicleDelivery — 2 знака, остальные — 3.
  int get kgScale => (this == OpType.shopDelivery || this == OpType.vehicleDelivery) ? 2 : 3;

  /// Операция с товаром (есть количество и сумма).
  bool get isGoods =>
      this == OpType.shopDelivery ||
      this == OpType.shopReturn ||
      this == OpType.vehicleDelivery ||
      this == OpType.vehicleReturn;

  /// Справочная операция (магазин/полка/холодильник) — без товара и суммы.
  bool get isEntity =>
      this == OpType.shopSave ||
      this == OpType.shelfSave ||
      this == OpType.shelfDelete ||
      this == OpType.fridgeSave ||
      this == OpType.fridgeDelete;
}

enum OpStatus {
  pending('pending', 'Ожидает отправки'),
  synced('synced', 'Отправлено'),
  error('error', 'Повтор отправки'),
  rejected('rejected', 'Отклонено сервером');

  final String code;
  final String label;
  const OpStatus(this.code, this.label);

  static OpStatus fromCode(String? c) => OpStatus.values.firstWhere((s) => s.code == c, orElse: () => OpStatus.pending);
}

/// Операция торгового. Создаётся оффлайн, хранится в SQLite, уходит на сервер
/// через /api/sync/push/ с тем же uuid (сервер не создаст дубль).
class Operation {
  final String uuid;
  final OpType type;
  final Map<String, dynamic> data; // то, что уходит на сервер
  final Map<String, dynamic> info; // названия для экрана (магазин, товар, ...)
  final Decimal total;
  final DateTime createdAt; // UTC
  final OpStatus status;
  final int? serverId;
  final String? error;
  final int attempts;

  /// true — операция уже учтена в остатках/балансах, пришедших с сервера.
  final bool inSnapshot;

  /// 'local' — создана на телефоне, 'server' — пришла с сервера (например, из React).
  final String origin;

  const Operation({
    required this.uuid,
    required this.type,
    required this.data,
    required this.info,
    required this.total,
    required this.createdAt,
    this.status = OpStatus.pending,
    this.serverId,
    this.error,
    this.attempts = 0,
    this.inSnapshot = false,
    this.origin = 'local',
  });

  bool get isActive => status != OpStatus.rejected;
  bool get isSent => status == OpStatus.synced;

  int? get shopId => intOrNull(data['shop']);

  /// Магазин, созданный оффлайн: в data['shop'] лежит его client_uuid (строка).
  String? get shopUuid => data['shop'] is String ? data['shop'] as String : null;
  int? get productId => intOrNull(data['product']);
  int? get warehouseId => intOrNull(data['warehouse']);
  Qty get qty => Qty.fromJson(data);
  PayMethod get method => PayMethod.fromCode(data['payment_method'] as String?);

  Map<String, Object?> toRow() => {
        'uuid': uuid,
        'type': type.code,
        'data': jsonEncode(data),
        'info': jsonEncode(info),
        'total': total.toString(),
        'created_at': createdAt.toUtc().toIso8601String(),
        'status': status.code,
        'server_id': serverId,
        'error': error,
        'attempts': attempts,
        'in_snapshot': inSnapshot ? 1 : 0,
        'origin': origin,
      };

  static Operation? fromRow(Map<String, Object?> r) {
    final type = OpType.fromCode(r['type'] as String);
    if (type == null) return null;
    return Operation(
      uuid: r['uuid'] as String,
      type: type,
      data: jsonDecode(r['data'] as String) as Map<String, dynamic>,
      info: jsonDecode((r['info'] as String?) ?? '{}') as Map<String, dynamic>,
      total: dec(r['total']),
      createdAt: DateTime.parse(r['created_at'] as String),
      status: OpStatus.fromCode(r['status'] as String?),
      serverId: r['server_id'] as int?,
      error: r['error'] as String?,
      attempts: (r['attempts'] as int?) ?? 0,
      inSnapshot: (r['in_snapshot'] as int?) == 1,
      origin: (r['origin'] as String?) ?? 'local',
    );
  }
}
