// Модели данных для API ответов
// Эти модели используются для типизации данных из API

class User {
  final int id;
  final String username;
  final String role;
  final int? dealerId;
  final int? salespersonId;
  final double? percentage;

  User({
    required this.id,
    required this.username,
    required this.role,
    this.dealerId,
    this.salespersonId,
    this.percentage,
  });

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'],
      username: json['username'],
      role: json['role'],
      dealerId: json['dealer_id'],
      salespersonId: json['salesperson_id'],
      percentage: json['percentage']?.toDouble(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'username': username,
      'role': role,
      'dealer_id': dealerId,
      'salesperson_id': salespersonId,
      'percentage': percentage,
    };
  }
}

class Dealer {
  final int? id;
  final String? name;
  final String? city;
  final String? phone;
  final double? percentage;
  final double? dealerPercentage;

  Dealer({
    this.id,
    this.name,
    this.city,
    this.phone,
    this.percentage,
    this.dealerPercentage,
  });

  factory Dealer.fromJson(Map<String, dynamic> json) {
    return Dealer(
      id: json['id'],
      name: json['name'],
      city: json['city'],
      phone: json['phone'],
      percentage: json['percentage']?.toDouble(),
      dealerPercentage: json['dealer_percentage']?.toDouble(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'city': city,
      'phone': phone,
      'percentage': percentage,
      'dealer_percentage': dealerPercentage,
    };
  }
}

class Salesperson {
  final int? id;
  final String? name;
  final String? phone;
  final int? dealerId;
  final String? dealerName;
  final int? userId;

  Salesperson({
    this.id,
    this.name,
    this.phone,
    this.dealerId,
    this.dealerName,
    this.userId,
  });

  factory Salesperson.fromJson(Map<String, dynamic> json) {
    return Salesperson(
      id: json['id'],
      name: json['name'],
      phone: json['phone'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      userId: json['user'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'phone': phone,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'user': userId,
    };
  }
}

class Driver {
  final int? id;
  final String? name;
  final String? phone;
  final int? dealerId;
  final int? salespersonId;
  final String? dealerName;
  final String? salespersonName;

  Driver({
    this.id,
    this.name,
    this.phone,
    this.dealerId,
    this.salespersonId,
    this.dealerName,
    this.salespersonName,
  });

  factory Driver.fromJson(Map<String, dynamic> json) {
    return Driver(
      id: json['id'],
      name: json['name'],
      phone: json['phone'],
      dealerId: json['dealer'],
      salespersonId: json['salesperson'],
      dealerName: json['dealer_name'],
      salespersonName: json['salesperson_name'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'phone': phone,
      'dealer': dealerId,
      'salesperson': salespersonId,
      'dealer_name': dealerName,
      'salesperson_name': salespersonName,
    };
  }
}

class Shop {
  final int? id;
  final String? name;
  final String? coaCode;
  final String? address;
  final String? phone;
  final int? dealerId;
  final int? salespersonId;
  final double? debt;
  final String? dealerName;
  final String? salespersonName;

  Shop({
    this.id,
    this.name,
    this.coaCode,
    this.address,
    this.phone,
    this.dealerId,
    this.salespersonId,
    this.debt,
    this.dealerName,
    this.salespersonName,
  });

  factory Shop.fromJson(Map<String, dynamic> json) {
    return Shop(
      id: json['id'],
      name: json['name'],
      coaCode: json['coa_code'],
      address: json['address'],
      phone: json['phone'],
      dealerId: json['dealer'],
      salespersonId: json['salesperson'],
      debt: json['debt']?.toDouble(),
      dealerName: json['dealer_name'],
      salespersonName: json['salesperson_name'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'coa_code': coaCode,
      'address': address,
      'phone': phone,
      'dealer': dealerId,
      'salesperson': salespersonId,
      'debt': debt,
      'dealer_name': dealerName,
      'salesperson_name': salespersonName,
    };
  }
}

class Category {
  final int? id;
  final String? name;

  Category({
    this.id,
    this.name,
  });

  factory Category.fromJson(Map<String, dynamic> json) {
    return Category(
      id: json['id'],
      name: json['name'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
    };
  }
}

class Product {
  final int? id;
  final String? name;
  final int? categoryId;
  final String? categoryName;
  final double? pricePerUnit;
  final double? pricePerKg;
  
  // Packaging fields from CalculationMixin
  final int? unitsInBlock;
  final double? weightPerBlockKg;
  final int? blocksInBox;
  final double? weightBlocksInBox;
  final int? manualUnitsPerBox;
  final double? manualWeightPerBox;
  
  // Calculated packaging fields
  final int? unitsPerBox;
  final double? weightPerBox;
  
  // Calculated prices
  final double? blockPrice;
  final double? blockPriceByWeight;
  final double? boxPrice;
  final double? boxPriceByWeight;
  final double? boxPriceKgBlocks;

  Product({
    this.id,
    this.name,
    this.categoryId,
    this.categoryName,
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
    this.blockPrice,
    this.blockPriceByWeight,
    this.boxPrice,
    this.boxPriceByWeight,
    this.boxPriceKgBlocks,
  });

  factory Product.fromJson(Map<String, dynamic> json) {
    return Product(
      id: json['id'],
      name: json['name'],
      categoryId: json['category'],
      categoryName: json['category_name'],
      pricePerUnit: json['price_per_unit']?.toDouble(),
      pricePerKg: json['price_per_kg']?.toDouble(),
      unitsInBlock: json['units_in_block'],
      weightPerBlockKg: json['weight_per_block_kg']?.toDouble(),
      blocksInBox: json['blocks_in_box'],
      weightBlocksInBox: json['weight_blocks_in_box']?.toDouble(),
      manualUnitsPerBox: json['manual_units_per_box'],
      manualWeightPerBox: json['manual_weight_per_box']?.toDouble(),
      unitsPerBox: json['units_per_box'],
      weightPerBox: json['weight_per_box']?.toDouble(),
      blockPrice: json['block_price']?.toDouble(),
      blockPriceByWeight: json['block_price_by_weight']?.toDouble(),
      boxPrice: json['box_price']?.toDouble(),
      boxPriceByWeight: json['box_price_by_weight']?.toDouble(),
      boxPriceKgBlocks: json['box_price_kg_blocks']?.toDouble(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'category': categoryId,
      'category_name': categoryName,
      'price_per_unit': pricePerUnit,
      'price_per_kg': pricePerKg,
      'units_in_block': unitsInBlock,
      'weight_per_block_kg': weightPerBlockKg,
      'blocks_in_box': blocksInBox,
      'weight_blocks_in_box': weightBlocksInBox,
      'manual_units_per_box': manualUnitsPerBox,
      'manual_weight_per_box': manualWeightPerBox,
      'units_per_box': unitsPerBox,
      'weight_per_box': weightPerBox,
      'block_price': blockPrice,
      'block_price_by_weight': blockPriceByWeight,
      'box_price': boxPrice,
      'box_price_by_weight': boxPriceByWeight,
      'box_price_kg_blocks': boxPriceKgBlocks,
    };
  }
}

class Warehouse {
  final int? id;
  final String? location;
  final String? name;

  Warehouse({
    this.id,
    this.location,
    this.name,
  });

  factory Warehouse.fromJson(Map<String, dynamic> json) {
    return Warehouse(
      id: json['id'],
      location: json['location'],
      name: json['name'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'location': location,
      'name': name,
    };
  }
}

class Vehicle {
  final int? id;
  final String? licensePlate;
  final String? name;
  final int? dealerId;
  final String? dealerName;

  Vehicle({
    this.id,
    this.licensePlate,
    this.name,
    this.dealerId,
    this.dealerName,
  });

  factory Vehicle.fromJson(Map<String, dynamic> json) {
    return Vehicle(
      id: json['id'],
      licensePlate: json['license_plate'],
      name: json['name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'license_plate': licensePlate,
      'name': name,
      'dealer': dealerId,
      'dealer_name': dealerName,
    };
  }
}

// Base class for CalculationMixin models
class CalculationMixinModel {
  // Prices
  final double? pricePerUnit;
  final double? pricePerKg;
  
  // Packaging
  final int? unitsInBlock;
  final double? weightPerBlockKg;
  final int? blocksInBox;
  final double? weightBlocksInBox;
  final int? manualUnitsPerBox;
  final double? manualWeightPerBox;
  
  // Calculated packaging
  final int? unitsPerBox;
  final double? weightPerBox;
  
  // Calculated prices
  final double? blockPrice;
  final double? blockPriceByWeight;
  final double? boxPrice;
  final double? boxPriceByWeight;
  final double? boxPriceKgBlocks;
  
  // Delivery quantities
  final int? unitsCount;
  final double? kgCount;
  final int? blockCount;
  final double? blockWeightCount;
  final int? boxCount;
  final double? boxWeightCount;
  
  // Results
  final int? units;
  final double? kg;
  final double? totalPrice;
  final double? kgTotal;
  final int? totalUnits;
  
  // Additional
  final double? dealerPercentage;

  CalculationMixinModel({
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
    this.blockPrice,
    this.blockPriceByWeight,
    this.boxPrice,
    this.boxPriceByWeight,
    this.boxPriceKgBlocks,
    this.unitsCount,
    this.kgCount,
    this.blockCount,
    this.blockWeightCount,
    this.boxCount,
    this.boxWeightCount,
    this.units,
    this.kg,
    this.totalPrice,
    this.kgTotal,
    this.totalUnits,
    this.dealerPercentage,
  });

  Map<String, dynamic> toJson() {
    return {
      'price_per_unit': pricePerUnit,
      'price_per_kg': pricePerKg,
      'units_in_block': unitsInBlock,
      'weight_per_block_kg': weightPerBlockKg,
      'blocks_in_box': blocksInBox,
      'weight_blocks_in_box': weightBlocksInBox,
      'manual_units_per_box': manualUnitsPerBox,
      'manual_weight_per_box': manualWeightPerBox,
      'units_per_box': unitsPerBox,
      'weight_per_box': weightPerBox,
      'block_price': blockPrice,
      'block_price_by_weight': blockPriceByWeight,
      'box_price': boxPrice,
      'box_price_by_weight': boxPriceByWeight,
      'box_price_kg_blocks': boxPriceKgBlocks,
      'units_count': unitsCount,
      'kg_count': kgCount,
      'block_count': blockCount,
      'block_weight_count': blockWeightCount,
      'box_count': boxCount,
      'box_weight_count': boxWeightCount,
      'units': units,
      'kg': kg,
      'total_price': totalPrice,
      'kg_total': kgTotal,
      'total_units': totalUnits,
      'dealer_percentage': dealerPercentage,
    };
  }

  static CalculationMixinModel fromJson(Map<String, dynamic> json) {
    return CalculationMixinModel(
      pricePerUnit: json['price_per_unit']?.toDouble(),
      pricePerKg: json['price_per_kg']?.toDouble(),
      unitsInBlock: json['units_in_block'],
      weightPerBlockKg: json['weight_per_block_kg']?.toDouble(),
      blocksInBox: json['blocks_in_box'],
      weightBlocksInBox: json['weight_blocks_in_box']?.toDouble(),
      manualUnitsPerBox: json['manual_units_per_box'],
      manualWeightPerBox: json['manual_weight_per_box']?.toDouble(),
      unitsPerBox: json['units_per_box'],
      weightPerBox: json['weight_per_box']?.toDouble(),
      blockPrice: json['block_price']?.toDouble(),
      blockPriceByWeight: json['block_price_by_weight']?.toDouble(),
      boxPrice: json['box_price']?.toDouble(),
      boxPriceByWeight: json['box_price_by_weight']?.toDouble(),
      boxPriceKgBlocks: json['box_price_kg_blocks']?.toDouble(),
      unitsCount: json['units_count'],
      kgCount: json['kg_count']?.toDouble(),
      blockCount: json['block_count'],
      blockWeightCount: json['block_weight_count']?.toDouble(),
      boxCount: json['box_count'],
      boxWeightCount: json['box_weight_count']?.toDouble(),
      units: json['units'],
      kg: json['kg']?.toDouble(),
      totalPrice: json['total_price']?.toDouble(),
      kgTotal: json['kg_total']?.toDouble(),
      totalUnits: json['total_units'],
      dealerPercentage: json['dealer_percentage']?.toDouble(),
    );
  }
}

class WarehouseProduct extends CalculationMixinModel {
  final int? id;
  final int? productId;
  final String? productName;
  final int? warehouseId;
  final String? warehouseName;
  final int? dealerId;
  final String? dealerName;

  WarehouseProduct({
    this.id,
    this.productId,
    this.productName,
    this.warehouseId,
    this.warehouseName,
    this.dealerId,
    this.dealerName,
    super.pricePerUnit,
    super.pricePerKg,
    super.unitsInBlock,
    super.weightPerBlockKg,
    super.blocksInBox,
    super.weightBlocksInBox,
    super.manualUnitsPerBox,
    super.manualWeightPerBox,
    super.unitsPerBox,
    super.weightPerBox,
    super.blockPrice,
    super.blockPriceByWeight,
    super.boxPrice,
    super.boxPriceByWeight,
    super.boxPriceKgBlocks,
    super.unitsCount,
    super.kgCount,
    super.blockCount,
    super.blockWeightCount,
    super.boxCount,
    super.boxWeightCount,
    super.units,
    super.kg,
    super.totalPrice,
    super.kgTotal,
    super.totalUnits,
    super.dealerPercentage,
  });

  factory WarehouseProduct.fromJson(Map<String, dynamic> json) {
    return WarehouseProduct(
      id: json['id'],
      productId: json['product'],
      productName: json['product_name'],
      warehouseId: json['warehouse'],
      warehouseName: json['warehouse_name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      ...CalculationMixinModel.fromJson(json).toJson(),
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'product': productId,
      'product_name': productName,
      'warehouse': warehouseId,
      'warehouse_name': warehouseName,
      'dealer': dealerId,
      'dealer_name': dealerName,
      ...super.toJson(),
    };
  }
}

class VehicleProduct extends CalculationMixinModel {
  final int? id;
  final int? productId;
  final String? productName;
  final int? vehicleId;
  final String? vehicleName;
  final int? driverId;
  final String? driverName;
  final int? salespersonId;
  final String? salespersonName;
  final int? dealerId;
  final String? dealerName;

  VehicleProduct({
    this.id,
    this.productId,
    this.productName,
    this.vehicleId,
    this.vehicleName,
    this.driverId,
    this.driverName,
    this.salespersonId,
    this.salespersonName,
    this.dealerId,
    this.dealerName,
    super.pricePerUnit,
    super.pricePerKg,
    super.unitsInBlock,
    super.weightPerBlockKg,
    super.blocksInBox,
    super.weightBlocksInBox,
    super.manualUnitsPerBox,
    super.manualWeightPerBox,
    super.unitsPerBox,
    super.weightPerBox,
    super.blockPrice,
    super.blockPriceByWeight,
    super.boxPrice,
    super.boxPriceByWeight,
    super.boxPriceKgBlocks,
    super.unitsCount,
    super.kgCount,
    super.blockCount,
    super.blockWeightCount,
    super.boxCount,
    super.boxWeightCount,
    super.units,
    super.kg,
    super.totalPrice,
    super.kgTotal,
    super.totalUnits,
    super.dealerPercentage,
  });

  factory VehicleProduct.fromJson(Map<String, dynamic> json) {
    return VehicleProduct(
      id: json['id'],
      productId: json['product'],
      productName: json['product_name'],
      vehicleId: json['vehicle'],
      vehicleName: json['vehicle_name'],
      driverId: json['driver'],
      driverName: json['driver_name'],
      salespersonId: json['salesperson'],
      salespersonName: json['salesperson_name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      ...CalculationMixinModel.fromJson(json).toJson(),
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'product': productId,
      'product_name': productName,
      'vehicle': vehicleId,
      'vehicle_name': vehicleName,
      'driver': driverId,
      'driver_name': driverName,
      'salesperson': salespersonId,
      'salesperson_name': salespersonName,
      'dealer': dealerId,
      'dealer_name': dealerName,
      ...super.toJson(),
    };
  }
}

class ShopDelivery extends CalculationMixinModel {
  final int? id;
  final int? shopId;
  final String? shopName;
  final int? productId;
  final String? productName;
  final int? categoryId;
  final String? categoryName;
  final int? driverId;
  final String? driverName;
  final int? salespersonId;
  final String? salespersonName;
  final int? dealerId;
  final String? dealerName;
  final String? sentAt;
  final String? coaCode;

  ShopDelivery({
    this.id,
    this.shopId,
    this.shopName,
    this.productId,
    this.productName,
    this.categoryId,
    this.categoryName,
    this.driverId,
    this.driverName,
    this.salespersonId,
    this.salespersonName,
    this.dealerId,
    this.dealerName,
    this.sentAt,
    this.coaCode,
    super.pricePerUnit,
    super.pricePerKg,
    super.unitsInBlock,
    super.weightPerBlockKg,
    super.blocksInBox,
    super.weightBlocksInBox,
    super.manualUnitsPerBox,
    super.manualWeightPerBox,
    super.unitsPerBox,
    super.weightPerBox,
    super.blockPrice,
    super.blockPriceByWeight,
    super.boxPrice,
    super.boxPriceByWeight,
    super.boxPriceKgBlocks,
    super.unitsCount,
    super.kgCount,
    super.blockCount,
    super.blockWeightCount,
    super.boxCount,
    super.boxWeightCount,
    super.units,
    super.kg,
    super.totalPrice,
    super.kgTotal,
    super.totalUnits,
    super.dealerPercentage,
  });

  factory ShopDelivery.fromJson(Map<String, dynamic> json) {
    return ShopDelivery(
      id: json['id'],
      shopId: json['shop'],
      shopName: json['shop_name'],
      productId: json['product'],
      productName: json['product_name'],
      categoryId: json['category'],
      categoryName: json['category_name'],
      driverId: json['driver'],
      driverName: json['driver_name'],
      salespersonId: json['salesperson'],
      salespersonName: json['salesperson_name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      sentAt: json['sent_at'],
      coaCode: json['coa_code'],
      ...CalculationMixinModel.fromJson(json).toJson(),
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'shop': shopId,
      'shop_name': shopName,
      'product': productId,
      'product_name': productName,
      'category': categoryId,
      'category_name': categoryName,
      'driver': driverId,
      'driver_name': driverName,
      'salesperson': salespersonId,
      'salesperson_name': salespersonName,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'sent_at': sentAt,
      'coa_code': coaCode,
      ...super.toJson(),
    };
  }
}

class ShopReturn extends CalculationMixinModel {
  final int? id;
  final int? shopId;
  final String? shopName;
  final int? productId;
  final String? productName;
  final int? categoryId;
  final String? categoryName;
  final int? driverId;
  final String? driverName;
  final int? salespersonId;
  final String? salespersonName;
  final int? dealerId;
  final String? dealerName;
  final String? returnedAt;
  final String? coaCode;

  ShopReturn({
    this.id,
    this.shopId,
    this.shopName,
    this.productId,
    this.productName,
    this.categoryId,
    this.categoryName,
    this.driverId,
    this.driverName,
    this.salespersonId,
    this.salespersonName,
    this.dealerId,
    this.dealerName,
    this.returnedAt,
    this.coaCode,
    super.pricePerUnit,
    super.pricePerKg,
    super.unitsInBlock,
    super.weightPerBlockKg,
    super.blocksInBox,
    super.weightBlocksInBox,
    super.manualUnitsPerBox,
    super.manualWeightPerBox,
    super.unitsPerBox,
    super.weightPerBox,
    super.blockPrice,
    super.blockPriceByWeight,
    super.boxPrice,
    super.boxPriceByWeight,
    super.boxPriceKgBlocks,
    super.unitsCount,
    super.kgCount,
    super.blockCount,
    super.blockWeightCount,
    super.boxCount,
    super.boxWeightCount,
    super.units,
    super.kg,
    super.totalPrice,
    super.kgTotal,
    super.totalUnits,
    super.dealerPercentage,
  });

  factory ShopReturn.fromJson(Map<String, dynamic> json) {
    return ShopReturn(
      id: json['id'],
      shopId: json['shop'],
      shopName: json['shop_name'],
      productId: json['product'],
      productName: json['product_name'],
      categoryId: json['category'],
      categoryName: json['category_name'],
      driverId: json['driver'],
      driverName: json['driver_name'],
      salespersonId: json['salesperson'],
      salespersonName: json['salesperson_name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      returnedAt: json['returned_at'],
      coaCode: json['coa_code'],
      ...CalculationMixinModel.fromJson(json).toJson(),
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'shop': shopId,
      'shop_name': shopName,
      'product': productId,
      'product_name': productName,
      'category': categoryId,
      'category_name': categoryName,
      'driver': driverId,
      'driver_name': driverName,
      'salesperson': salespersonId,
      'salesperson_name': salespersonName,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'returned_at': returnedAt,
      'coa_code': coaCode,
      ...super.toJson(),
    };
  }
}

class ShopPayment {
  final int? id;
  final int? shopId;
  final String? shopName;
  final double? amount;
  final String? paymentType;
  final String? date;
  final int? salespersonId;
  final String? salespersonName;
  final int? dealerId;
  final String? dealerName;
  final String? coaCode;

  ShopPayment({
    this.id,
    this.shopId,
    this.shopName,
    this.amount,
    this.paymentType,
    this.date,
    this.salespersonId,
    this.salespersonName,
    this.dealerId,
    this.dealerName,
    this.coaCode,
  });

  factory ShopPayment.fromJson(Map<String, dynamic> json) {
    return ShopPayment(
      id: json['id'],
      shopId: json['shop'],
      shopName: json['shop_name'],
      amount: json['amount']?.toDouble(),
      paymentType: json['payment_type'],
      date: json['date'],
      salespersonId: json['salesperson'],
      salespersonName: json['salesperson_name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      coaCode: json['coa_code'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'shop': shopId,
      'shop_name': shopName,
      'amount': amount,
      'payment_type': paymentType,
      'date': date,
      'salesperson': salespersonId,
      'salesperson_name': salespersonName,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'coa_code': coaCode,
    };
  }
}

class VehicleReturn extends CalculationMixinModel {
  final int? id;
  final int? vehicleId;
  final String? vehicleName;
  final int? productId;
  final String? productName;
  final int? categoryId;
  final String? categoryName;
  final int? driverId;
  final String? driverName;
  final int? salespersonId;
  final String? salespersonName;
  final int? dealerId;
  final String? dealerName;
  final String? returnedAt;

  VehicleReturn({
    this.id,
    this.vehicleId,
    this.vehicleName,
    this.productId,
    this.productName,
    this.categoryId,
    this.categoryName,
    this.driverId,
    this.driverName,
    this.salespersonId,
    this.salespersonName,
    this.dealerId,
    this.dealerName,
    this.returnedAt,
    super.pricePerUnit,
    super.pricePerKg,
    super.unitsInBlock,
    super.weightPerBlockKg,
    super.blocksInBox,
    super.weightBlocksInBox,
    super.manualUnitsPerBox,
    super.manualWeightPerBox,
    super.unitsPerBox,
    super.weightPerBox,
    super.blockPrice,
    super.blockPriceByWeight,
    super.boxPrice,
    super.boxPriceByWeight,
    super.boxPriceKgBlocks,
    super.unitsCount,
    super.kgCount,
    super.blockCount,
    super.blockWeightCount,
    super.boxCount,
    super.boxWeightCount,
    super.units,
    super.kg,
    super.totalPrice,
    super.kgTotal,
    super.totalUnits,
    super.dealerPercentage,
  });

  factory VehicleReturn.fromJson(Map<String, dynamic> json) {
    return VehicleReturn(
      id: json['id'],
      vehicleId: json['vehicle'],
      vehicleName: json['vehicle_name'],
      productId: json['product'],
      productName: json['product_name'],
      categoryId: json['category'],
      categoryName: json['category_name'],
      driverId: json['driver'],
      driverName: json['driver_name'],
      salespersonId: json['salesperson'],
      salespersonName: json['salesperson_name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      returnedAt: json['returned_at'],
      ...CalculationMixinModel.fromJson(json).toJson(),
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'vehicle': vehicleId,
      'vehicle_name': vehicleName,
      'product': productId,
      'product_name': productName,
      'category': categoryId,
      'category_name': categoryName,
      'driver': driverId,
      'driver_name': driverName,
      'salesperson': salespersonId,
      'salesperson_name': salespersonName,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'returned_at': returnedAt,
      ...super.toJson(),
    };
  }
}

class VehicleDelivery extends CalculationMixinModel {
  final int? id;
  final int? vehicleId;
  final String? vehicleName;
  final int? productId;
  final String? productName;
  final int? categoryId;
  final String? categoryName;
  final int? warehouseId;
  final String? warehouseName;
  final int? driverId;
  final String? driverName;
  final int? salespersonId;
  final String? salespersonName;
  final int? dealerId;
  final String? dealerName;
  final String? dateSent;

  VehicleDelivery({
    this.id,
    this.vehicleId,
    this.vehicleName,
    this.productId,
    this.productName,
    this.categoryId,
    this.categoryName,
    this.warehouseId,
    this.warehouseName,
    this.driverId,
    this.driverName,
    this.salespersonId,
    this.salespersonName,
    this.dealerId,
    this.dealerName,
    this.dateSent,
    super.pricePerUnit,
    super.pricePerKg,
    super.unitsInBlock,
    super.weightPerBlockKg,
    super.blocksInBox,
    super.weightBlocksInBox,
    super.manualUnitsPerBox,
    super.manualWeightPerBox,
    super.unitsPerBox,
    super.weightPerBox,
    super.blockPrice,
    super.blockPriceByWeight,
    super.boxPrice,
    super.boxPriceByWeight,
    super.boxPriceKgBlocks,
    super.unitsCount,
    super.kgCount,
    super.blockCount,
    super.blockWeightCount,
    super.boxCount,
    super.boxWeightCount,
    super.units,
    super.kg,
    super.totalPrice,
    super.kgTotal,
    super.totalUnits,
    super.dealerPercentage,
  });

  factory VehicleDelivery.fromJson(Map<String, dynamic> json) {
    return VehicleDelivery(
      id: json['id'],
      vehicleId: json['vehicle'],
      vehicleName: json['vehicle_name'],
      productId: json['product'],
      productName: json['product_name'],
      categoryId: json['category'],
      categoryName: json['category_name'],
      warehouseId: json['warehouse'],
      warehouseName: json['warehouse_name'],
      driverId: json['driver'],
      driverName: json['driver_name'],
      salespersonId: json['salesperson'],
      salespersonName: json['salesperson_name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      dateSent: json['date_sent'],
      ...CalculationMixinModel.fromJson(json).toJson(),
    );
  }

  @override
  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'vehicle': vehicleId,
      'vehicle_name': vehicleName,
      'product': productId,
      'product_name': productName,
      'category': categoryId,
      'category_name': categoryName,
      'warehouse': warehouseId,
      'warehouse_name': warehouseName,
      'driver': driverId,
      'driver_name': driverName,
      'salesperson': salespersonId,
      'salesperson_name': salespersonName,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'date_sent': dateSent,
      ...super.toJson(),
    };
  }
}

class SalespersonDealerPayment {
  final int? id;
  final int? salespersonId;
  final String? salespersonName;
  final int? dealerId;
  final String? dealerName;
  final double? amount;
  final String? paymentType;
  final String? date;

  SalespersonDealerPayment({
    this.id,
    this.salespersonId,
    this.salespersonName,
    this.dealerId,
    this.dealerName,
    this.amount,
    this.paymentType,
    this.date,
  });

  factory SalespersonDealerPayment.fromJson(Map<String, dynamic> json) {
    return SalespersonDealerPayment(
      id: json['id'],
      salespersonId: json['salesperson'],
      salespersonName: json['salesperson_name'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      amount: json['amount']?.toDouble(),
      paymentType: json['payment_type'],
      date: json['date'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'salesperson': salespersonId,
      'salesperson_name': salespersonName,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'amount': amount,
      'payment_type': paymentType,
      'date': date,
    };
  }
}

class DealerMoney {
  final int? id;
  final int? dealerId;
  final String? dealerName;
  final double? cashAmount;
  final double? bankAmount;
  final double? cardAmount;
  final double? tradingPool;

  DealerMoney({
    this.id,
    this.dealerId,
    this.dealerName,
    this.cashAmount,
    this.bankAmount,
    this.cardAmount,
    this.tradingPool,
  });

  factory DealerMoney.fromJson(Map<String, dynamic> json) {
    return DealerMoney(
      id: json['id'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      cashAmount: json['cash_amount']?.toDouble(),
      bankAmount: json['bank_amount']?.toDouble(),
      cardAmount: json['card_amount']?.toDouble(),
      tradingPool: json['trading_pool']?.toDouble(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'cash_amount': cashAmount,
      'bank_amount': bankAmount,
      'card_amount': cardAmount,
      'trading_pool': tradingPool,
    };
  }
}

class DealerExpense {
  final int? id;
  final int? dealerId;
  final String? dealerName;
  final int? expenseTypeId;
  final String? expenseTypeName;
  final double? amount;
  final String? description;
  final String? date;

  DealerExpense({
    this.id,
    this.dealerId,
    this.dealerName,
    this.expenseTypeId,
    this.expenseTypeName,
    this.amount,
    this.description,
    this.date,
  });

  factory DealerExpense.fromJson(Map<String, dynamic> json) {
    return DealerExpense(
      id: json['id'],
      dealerId: json['dealer'],
      dealerName: json['dealer_name'],
      expenseTypeId: json['expense_type'],
      expenseTypeName: json['expense_type_name'],
      amount: json['amount']?.toDouble(),
      description: json['description'],
      date: json['date'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'dealer': dealerId,
      'dealer_name': dealerName,
      'expense_type': expenseTypeId,
      'expense_type_name': expenseTypeName,
      'amount': amount,
      'description': description,
      'date': date,
    };
  }
}

class ExpenseType {
  final int? id;
  final String? name;

  ExpenseType({
    this.id,
    this.name,
  });

  factory ExpenseType.fromJson(Map<String, dynamic> json) {
    return ExpenseType(
      id: json['id'],
      name: json['name'],
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
    };
  }
}
