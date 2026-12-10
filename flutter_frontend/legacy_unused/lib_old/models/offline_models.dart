import 'package:uuid/uuid.dart';

// Base model with UUID support for offline-first operation
abstract class OfflineModel {
  String get id;
  String get localId;
  int? get serverId;
  String get syncStatus;
  DateTime get createdAt;
  DateTime get updatedAt;

  Map<String, dynamic> toJson();
  factory OfflineModel.fromJson(Map<String, dynamic> json) {
    throw UnsupportedError('Cannot instantiate abstract class OfflineModel');
  }
}

// Salesperson model
class OfflineSalesperson implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String name;
  final String? phone;
  final String dealerId;
  final String? dealerName;

  OfflineSalesperson({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'pending',
    required this.createdAt,
    required this.updatedAt,
    required this.name,
    this.phone,
    required this.dealerId,
    this.dealerName,
  });

  factory OfflineSalesperson.create({
    required String name,
    String? phone,
    required String dealerId,
    String? dealerName,
  }) {
    final now = DateTime.now();
    return OfflineSalesperson(
      id: const Uuid().v4(),
      localId: const Uuid().v4(),
      createdAt: now,
      updatedAt: now,
      name: name,
      phone: phone,
      dealerId: dealerId,
      dealerName: dealerName,
    );
  }

  factory OfflineSalesperson.fromJson(Map<String, dynamic> json) {
    return OfflineSalesperson(
      id: json['id'] as String,
      localId: json['local_id'] as String? ?? json['id'] as String,
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'pending',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      name: json['name'] as String,
      phone: json['phone'] as String?,
      dealerId: json['dealer_id'] as String,
      dealerName: json['dealer_name'] as String?,
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'name': name,
      'phone': phone,
      'dealer_id': dealerId,
      'dealer_name': dealerName,
    };
  }

  OfflineSalesperson copyWith({
    String? id,
    String? localId,
    int? serverId,
    String? syncStatus,
    DateTime? createdAt,
    DateTime? updatedAt,
    String? name,
    String? phone,
    String? dealerId,
    String? dealerName,
  }) {
    return OfflineSalesperson(
      id: id ?? this.id,
      localId: localId ?? this.localId,
      serverId: serverId ?? this.serverId,
      syncStatus: syncStatus ?? this.syncStatus,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      name: name ?? this.name,
      phone: phone ?? this.phone,
      dealerId: dealerId ?? this.dealerId,
      dealerName: dealerName ?? this.dealerName,
    );
  }
}

// Shop model
class OfflineShop implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String name;
  final String? ownerName;
  final String phone;
  final String? coaCode;
  final String? location;
  final double initialDebt;
  final String dealerId;
  final String salespersonId;

  OfflineShop({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'pending',
    required this.createdAt,
    required this.updatedAt,
    required this.name,
    this.ownerName,
    required this.phone,
    this.coaCode,
    this.location,
    this.initialDebt = 0,
    required this.dealerId,
    required this.salespersonId,
  });

  factory OfflineShop.create({
    required String name,
    String? ownerName,
    required String phone,
    String? coaCode,
    String? location,
    double initialDebt = 0,
    required String dealerId,
    required String salespersonId,
  }) {
    final now = DateTime.now();
    return OfflineShop(
      id: const Uuid().v4(),
      localId: const Uuid().v4(),
      createdAt: now,
      updatedAt: now,
      name: name,
      ownerName: ownerName,
      phone: phone,
      coaCode: coaCode,
      location: location,
      initialDebt: initialDebt,
      dealerId: dealerId,
      salespersonId: salespersonId,
    );
  }

  factory OfflineShop.fromJson(Map<String, dynamic> json) {
    return OfflineShop(
      id: json['id'] as String,
      localId: json['local_id'] as String? ?? json['id'] as String,
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'pending',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      name: json['name'] as String,
      ownerName: json['owner_name'] as String?,
      phone: json['phone'] as String,
      coaCode: json['coa_code'] as String?,
      location: json['location'] as String?,
      initialDebt: (json['initial_debt'] as num?)?.toDouble() ?? 0,
      dealerId: json['dealer_id'] as String,
      salespersonId: json['salesperson_id'] as String,
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'name': name,
      'owner_name': ownerName,
      'phone': phone,
      'coa_code': coaCode,
      'location': location,
      'initial_debt': initialDebt,
      'dealer_id': dealerId,
      'salesperson_id': salespersonId,
    };
  }
}

// Product model (cached from server)
class OfflineProduct implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String name;
  final String? categoryName;
  final String? coaCode;
  final double? pricePerUnit;
  final double? pricePerKg;
  final int? unitsInBlock;
  final double? weightPerBlockKg;
  final int? blocksInBox;
  final int? manualUnitsPerBox;
  final double? manualWeightPerBox;

  OfflineProduct({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'synced',
    required this.createdAt,
    required this.updatedAt,
    required this.name,
    this.categoryName,
    this.coaCode,
    this.pricePerUnit,
    this.pricePerKg,
    this.unitsInBlock,
    this.weightPerBlockKg,
    this.blocksInBox,
    this.manualUnitsPerBox,
    this.manualWeightPerBox,
  });

  factory OfflineProduct.fromJson(Map<String, dynamic> json) {
    return OfflineProduct(
      id: json['id'].toString(),
      localId: json['local_id'] as String? ?? json['id'].toString(),
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'synced',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      name: json['name'] as String,
      categoryName: json['category_name'] as String?,
      coaCode: json['coa_code'] as String?,
      pricePerUnit: (json['price_per_unit'] as num?)?.toDouble(),
      pricePerKg: (json['price_per_kg'] as num?)?.toDouble(),
      unitsInBlock: json['units_in_block'] as int?,
      weightPerBlockKg: (json['weight_per_block_kg'] as num?)?.toDouble(),
      blocksInBox: json['blocks_in_box'] as int?,
      manualUnitsPerBox: json['manual_units_per_box'] as int?,
      manualWeightPerBox: (json['manual_weight_per_box'] as num?)?.toDouble(),
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'name': name,
      'category_name': categoryName,
      'coa_code': coaCode,
      'price_per_unit': pricePerUnit,
      'price_per_kg': pricePerKg,
      'units_in_block': unitsInBlock,
      'weight_per_block_kg': weightPerBlockKg,
      'blocks_in_box': blocksInBox,
      'manual_units_per_box': manualUnitsPerBox,
      'manual_weight_per_box': manualWeightPerBox,
    };
  }
}

// Driver model
class OfflineDriver implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String name;
  final String? phone;
  final String dealerId;
  final String salespersonId;

  OfflineDriver({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'pending',
    required this.createdAt,
    required this.updatedAt,
    required this.name,
    this.phone,
    required this.dealerId,
    required this.salespersonId,
  });

  factory OfflineDriver.create({
    required String name,
    String? phone,
    required String dealerId,
    required String salespersonId,
  }) {
    final now = DateTime.now();
    return OfflineDriver(
      id: const Uuid().v4(),
      localId: const Uuid().v4(),
      createdAt: now,
      updatedAt: now,
      name: name,
      phone: phone,
      dealerId: dealerId,
      salespersonId: salespersonId,
    );
  }

  factory OfflineDriver.fromJson(Map<String, dynamic> json) {
    return OfflineDriver(
      id: json['id'] as String,
      localId: json['local_id'] as String? ?? json['id'] as String,
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'pending',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      name: json['name'] as String,
      phone: json['phone'] as String?,
      dealerId: json['dealer_id'] as String,
      salespersonId: json['salesperson_id'] as String,
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'name': name,
      'phone': phone,
      'dealer_id': dealerId,
      'salesperson_id': salespersonId,
    };
  }
}

// Shop Delivery model
class OfflineShopDelivery implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String dealerId;
  final String salespersonId;
  final String shopId;
  final String productId;
  final String? driverId;
  final int unitsCount;
  final double kgCount;
  final int blockCount;
  final int boxCount;
  final double discountPercentage;
  final double totalPrice;
  final DateTime? sentAt;
  final String? coaCode;

  OfflineShopDelivery({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'pending',
    required this.createdAt,
    required this.updatedAt,
    required this.dealerId,
    required this.salespersonId,
    required this.shopId,
    required this.productId,
    this.driverId,
    this.unitsCount = 0,
    this.kgCount = 0,
    this.blockCount = 0,
    this.boxCount = 0,
    this.discountPercentage = 0,
    this.totalPrice = 0,
    this.sentAt,
    this.coaCode,
  });

  factory OfflineShopDelivery.create({
    required String dealerId,
    required String salespersonId,
    required String shopId,
    required String productId,
    String? driverId,
    int unitsCount = 0,
    double kgCount = 0,
    int blockCount = 0,
    int boxCount = 0,
    double discountPercentage = 0,
    double totalPrice = 0,
    String? coaCode,
  }) {
    final now = DateTime.now();
    return OfflineShopDelivery(
      id: const Uuid().v4(),
      localId: const Uuid().v4(),
      createdAt: now,
      updatedAt: now,
      dealerId: dealerId,
      salespersonId: salespersonId,
      shopId: shopId,
      productId: productId,
      driverId: driverId,
      unitsCount: unitsCount,
      kgCount: kgCount,
      blockCount: blockCount,
      boxCount: boxCount,
      discountPercentage: discountPercentage,
      totalPrice: totalPrice,
      sentAt: now,
      coaCode: coaCode,
    );
  }

  factory OfflineShopDelivery.fromJson(Map<String, dynamic> json) {
    return OfflineShopDelivery(
      id: json['id'] as String,
      localId: json['local_id'] as String? ?? json['id'] as String,
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'pending',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      dealerId: json['dealer_id'] as String,
      salespersonId: json['salesperson_id'] as String,
      shopId: json['shop_id'] as String,
      productId: json['product_id'] as String,
      driverId: json['driver_id'] as String?,
      unitsCount: json['units_count'] as int? ?? 0,
      kgCount: (json['kg_count'] as num?)?.toDouble() ?? 0,
      blockCount: json['block_count'] as int? ?? 0,
      boxCount: json['box_count'] as int? ?? 0,
      discountPercentage: (json['discount_percentage'] as num?)?.toDouble() ?? 0,
      totalPrice: (json['total_price'] as num?)?.toDouble() ?? 0,
      sentAt: json['sent_at'] != null ? DateTime.parse(json['sent_at'] as String) : null,
      coaCode: json['coa_code'] as String?,
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'dealer_id': dealerId,
      'salesperson_id': salespersonId,
      'shop_id': shopId,
      'product_id': productId,
      'driver_id': driverId,
      'units_count': unitsCount,
      'kg_count': kgCount,
      'block_count': blockCount,
      'box_count': boxCount,
      'discount_percentage': discountPercentage,
      'total_price': totalPrice,
      'sent_at': sentAt?.toIso8601String(),
      'coa_code': coaCode,
    };
  }
}

// Shop Return model
class OfflineShopReturn implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String dealerId;
  final String salespersonId;
  final String shopId;
  final String productId;
  final String? driverId;
  final int unitsCount;
  final double kgCount;
  final int blockCount;
  final int boxCount;
  final double discountPercentage;
  final double totalPrice;
  final DateTime sentAt;
  final String? coaCode;

  OfflineShopReturn({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'pending',
    required this.createdAt,
    required this.updatedAt,
    required this.dealerId,
    required this.salespersonId,
    required this.shopId,
    required this.productId,
    this.driverId,
    this.unitsCount = 0,
    this.kgCount = 0,
    this.blockCount = 0,
    this.boxCount = 0,
    this.discountPercentage = 0,
    this.totalPrice = 0,
    required this.sentAt,
    this.coaCode,
  });

  factory OfflineShopReturn.create({
    required String dealerId,
    required String salespersonId,
    required String shopId,
    required String productId,
    String? driverId,
    int unitsCount = 0,
    double kgCount = 0,
    int blockCount = 0,
    int boxCount = 0,
    double discountPercentage = 0,
    double totalPrice = 0,
    String? coaCode,
  }) {
    final now = DateTime.now();
    return OfflineShopReturn(
      id: const Uuid().v4(),
      localId: const Uuid().v4(),
      createdAt: now,
      updatedAt: now,
      dealerId: dealerId,
      salespersonId: salespersonId,
      shopId: shopId,
      productId: productId,
      driverId: driverId,
      unitsCount: unitsCount,
      kgCount: kgCount,
      blockCount: blockCount,
      boxCount: boxCount,
      discountPercentage: discountPercentage,
      totalPrice: totalPrice,
      sentAt: now,
      coaCode: coaCode,
    );
  }

  factory OfflineShopReturn.fromJson(Map<String, dynamic> json) {
    return OfflineShopReturn(
      id: json['id'] as String,
      localId: json['local_id'] as String? ?? json['id'] as String,
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'pending',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      dealerId: json['dealer_id'] as String,
      salespersonId: json['salesperson_id'] as String,
      shopId: json['shop_id'] as String,
      productId: json['product_id'] as String,
      driverId: json['driver_id'] as String?,
      unitsCount: json['units_count'] as int? ?? 0,
      kgCount: (json['kg_count'] as num?)?.toDouble() ?? 0,
      blockCount: json['block_count'] as int? ?? 0,
      boxCount: json['box_count'] as int? ?? 0,
      discountPercentage: (json['discount_percentage'] as num?)?.toDouble() ?? 0,
      totalPrice: (json['total_price'] as num?)?.toDouble() ?? 0,
      sentAt: DateTime.parse(json['sent_at'] as String),
      coaCode: json['coa_code'] as String?,
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'dealer_id': dealerId,
      'salesperson_id': salespersonId,
      'shop_id': shopId,
      'product_id': productId,
      'driver_id': driverId,
      'units_count': unitsCount,
      'kg_count': kgCount,
      'block_count': blockCount,
      'box_count': boxCount,
      'discount_percentage': discountPercentage,
      'total_price': totalPrice,
      'sent_at': sentAt.toIso8601String(),
      'coa_code': coaCode,
    };
  }
}

// Shop Payment model
class OfflineShopPayment implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String dealerId;
  final String salespersonId;
  final String shopId;
  final double amount;
  final String paymentMethod;
  final String? description;
  final DateTime paymentDate;
  final double currentDebt;
  final String? shopCode;

  OfflineShopPayment({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'pending',
    required this.createdAt,
    required this.updatedAt,
    required this.dealerId,
    required this.salespersonId,
    required this.shopId,
    required this.amount,
    required this.paymentMethod,
    this.description,
    required this.paymentDate,
    this.currentDebt = 0,
    this.shopCode,
  });

  factory OfflineShopPayment.create({
    required String dealerId,
    required String salespersonId,
    required String shopId,
    required double amount,
    required String paymentMethod,
    String? description,
    double currentDebt = 0,
    String? shopCode,
  }) {
    final now = DateTime.now();
    return OfflineShopPayment(
      id: const Uuid().v4(),
      localId: const Uuid().v4(),
      createdAt: now,
      updatedAt: now,
      dealerId: dealerId,
      salespersonId: salespersonId,
      shopId: shopId,
      amount: amount,
      paymentMethod: paymentMethod,
      description: description,
      paymentDate: now,
      currentDebt: currentDebt,
      shopCode: shopCode,
    );
  }

  factory OfflineShopPayment.fromJson(Map<String, dynamic> json) {
    return OfflineShopPayment(
      id: json['id'] as String,
      localId: json['local_id'] as String? ?? json['id'] as String,
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'pending',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      dealerId: json['dealer_id'] as String,
      salespersonId: json['salesperson_id'] as String,
      shopId: json['shop_id'] as String,
      amount: (json['amount'] as num?)?.toDouble() ?? 0,
      paymentMethod: json['payment_method'] as String,
      description: json['description'] as String?,
      paymentDate: DateTime.parse(json['payment_date'] as String),
      currentDebt: (json['current_debt'] as num?)?.toDouble() ?? 0,
      shopCode: json['shop_code'] as String?,
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'dealer_id': dealerId,
      'salesperson_id': salespersonId,
      'shop_id': shopId,
      'amount': amount,
      'payment_method': paymentMethod,
      'description': description,
      'payment_date': paymentDate.toIso8601String(),
      'current_debt': currentDebt,
      'shop_code': shopCode,
    };
  }
}

// Vehicle Return model
class OfflineVehicleReturn implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String dealerId;
  final String salespersonId;
  final String warehouseId;
  final String productId;
  final String driverId;
  final int unitsCount;
  final double kgCount;
  final int blockCount;
  final int boxCount;
  final double totalPrice;
  final DateTime dateReturned;

  OfflineVehicleReturn({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'pending',
    required this.createdAt,
    required this.updatedAt,
    required this.dealerId,
    required this.salespersonId,
    required this.warehouseId,
    required this.productId,
    required this.driverId,
    this.unitsCount = 0,
    this.kgCount = 0,
    this.blockCount = 0,
    this.boxCount = 0,
    this.totalPrice = 0,
    required this.dateReturned,
  });

  factory OfflineVehicleReturn.create({
    required String dealerId,
    required String salespersonId,
    required String warehouseId,
    required String productId,
    required String driverId,
    int unitsCount = 0,
    double kgCount = 0,
    int blockCount = 0,
    int boxCount = 0,
    double totalPrice = 0,
  }) {
    final now = DateTime.now();
    return OfflineVehicleReturn(
      id: const Uuid().v4(),
      localId: const Uuid().v4(),
      createdAt: now,
      updatedAt: now,
      dealerId: dealerId,
      salespersonId: salespersonId,
      warehouseId: warehouseId,
      productId: productId,
      driverId: driverId,
      unitsCount: unitsCount,
      kgCount: kgCount,
      blockCount: blockCount,
      boxCount: boxCount,
      totalPrice: totalPrice,
      dateReturned: now,
    );
  }

  factory OfflineVehicleReturn.fromJson(Map<String, dynamic> json) {
    return OfflineVehicleReturn(
      id: json['id'] as String,
      localId: json['local_id'] as String? ?? json['id'] as String,
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'pending',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      dealerId: json['dealer_id'] as String,
      salespersonId: json['salesperson_id'] as String,
      warehouseId: json['warehouse_id'] as String,
      productId: json['product_id'] as String,
      driverId: json['driver_id'] as String,
      unitsCount: json['units_count'] as int? ?? 0,
      kgCount: (json['kg_count'] as num?)?.toDouble() ?? 0,
      blockCount: json['block_count'] as int? ?? 0,
      boxCount: json['box_count'] as int? ?? 0,
      totalPrice: (json['total_price'] as num?)?.toDouble() ?? 0,
      dateReturned: DateTime.parse(json['date_returned'] as String),
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'dealer_id': dealerId,
      'salesperson_id': salespersonId,
      'warehouse_id': warehouseId,
      'product_id': productId,
      'driver_id': driverId,
      'units_count': unitsCount,
      'kg_count': kgCount,
      'block_count': blockCount,
      'box_count': boxCount,
      'total_price': totalPrice,
      'date_returned': dateReturned.toIso8601String(),
    };
  }
}

// Salesperson Dealer Payment model
class OfflineSalespersonDealerPayment implements OfflineModel {
  @override
  final String id;
  @override
  final String localId;
  @override
  final int? serverId;
  @override
  final String syncStatus;
  @override
  final DateTime createdAt;
  @override
  final DateTime updatedAt;

  final String dealerId;
  final String salespersonId;
  final double amount;
  final String paymentMethod;
  final String cardDestination;
  final String? description;
  final DateTime paymentDate;
  final bool isProcessed;

  OfflineSalespersonDealerPayment({
    required this.id,
    required this.localId,
    this.serverId,
    this.syncStatus = 'pending',
    required this.createdAt,
    required this.updatedAt,
    required this.dealerId,
    required this.salespersonId,
    required this.amount,
    required this.paymentMethod,
    this.cardDestination = 'bank',
    this.description,
    required this.paymentDate,
    this.isProcessed = false,
  });

  factory OfflineSalespersonDealerPayment.create({
    required String dealerId,
    required String salespersonId,
    required double amount,
    required String paymentMethod,
    String cardDestination = 'bank',
    String? description,
  }) {
    final now = DateTime.now();
    return OfflineSalespersonDealerPayment(
      id: const Uuid().v4(),
      localId: const Uuid().v4(),
      createdAt: now,
      updatedAt: now,
      dealerId: dealerId,
      salespersonId: salespersonId,
      amount: amount,
      paymentMethod: paymentMethod,
      cardDestination: cardDestination,
      description: description,
      paymentDate: now,
    );
  }

  factory OfflineSalespersonDealerPayment.fromJson(Map<String, dynamic> json) {
    return OfflineSalespersonDealerPayment(
      id: json['id'] as String,
      localId: json['local_id'] as String? ?? json['id'] as String,
      serverId: json['server_id'] as int?,
      syncStatus: json['sync_status'] as String? ?? 'pending',
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      dealerId: json['dealer_id'] as String,
      salespersonId: json['salesperson_id'] as String,
      amount: (json['amount'] as num?)?.toDouble() ?? 0,
      paymentMethod: json['payment_method'] as String,
      cardDestination: json['card_destination'] as String? ?? 'bank',
      description: json['description'] as String?,
      paymentDate: DateTime.parse(json['payment_date'] as String),
      isProcessed: json['is_processed'] == 1 || json['is_processed'] == true,
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'local_id': localId,
      'server_id': serverId,
      'sync_status': syncStatus,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'dealer_id': dealerId,
      'salesperson_id': salespersonId,
      'amount': amount,
      'payment_method': paymentMethod,
      'card_destination': cardDestination,
      'description': description,
      'payment_date': paymentDate.toIso8601String(),
      'is_processed': isProcessed,
    };
  }
}
