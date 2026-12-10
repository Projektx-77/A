import 'dart:math';

/// Calculation engine that mirrors Django's CalculationMixin logic
/// Handles unit conversions, price calculations, and stock adjustments
class CalculationEngine {
  // Product characteristics
  final double? pricePerUnit;
  final double? pricePerKg;
  final int? unitsInBlock;
  final double? weightPerBlockKg;
  final int? blocksInBox;
  final double? weightBlocksInBox;
  final int? manualUnitsPerBox;
  final double? manualWeightPerBox;

  CalculationEngine({
    this.pricePerUnit,
    this.pricePerKg,
    this.unitsInBlock,
    this.weightPerBlockKg,
    this.blocksInBox,
    this.weightBlocksInBox,
    this.manualUnitsPerBox,
    this.manualWeightPerBox,
  });

  /// Check if product is weight-based
  bool get isWeightBased => weightPerBlockKg != null && weightPerBlockKg! > 0;

  /// Calculate weight per box
  double? get weightPerBox {
    if (weightBlocksInBox != null) return weightBlocksInBox;
    if (manualWeightPerBox != null) return manualWeightPerBox;
    if (weightPerBlockKg != null && blocksInBox != null) {
      return weightPerBlockKg! * blocksInBox!;
    }
    return null;
  }

  /// Calculate units per box
  int? get unitsPerBox {
    if (manualUnitsPerBox != null) return manualUnitsPerBox;
    if (unitsInBlock != null && blocksInBox != null) {
      return unitsInBlock! * blocksInBox!;
    }
    return null;
  }

  /// Convert all units to kg
  double convertToKg({
    double? kgCount,
    int? blockCount,
    int? boxCount,
    int? unitsCount,
  }) {
    double totalKg = 0.0;

    if (kgCount != null) {
      totalKg += kgCount;
    }

    if (blockCount != null && weightPerBlockKg != null) {
      totalKg += blockCount * weightPerBlockKg!;
    }

    if (boxCount != null) {
      double? boxWeight = weightPerBox;
      if (boxWeight != null) {
        totalKg += boxCount * boxWeight;
      }
    }

    if (unitsCount != null && unitsInBlock != null && weightPerBlockKg != null && weightPerBlockKg! > 0) {
      int blocksFromUnits = unitsCount ~/ unitsInBlock!;
      int remainingUnits = unitsCount % unitsInBlock!;

      if (blocksFromUnits > 0) {
        totalKg += blocksFromUnits * weightPerBlockKg!;
      }

      if (remainingUnits > 0) {
        double kgPerUnit = weightPerBlockKg! / unitsInBlock!;
        totalKg += remainingUnits * kgPerUnit;
      }
    }

    return double.parse(totalKg.toStringAsFixed(3));
  }

  /// Convert kg back to boxes, blocks, kg, units
  Map<String, dynamic> convertFromKg(double totalKg) {
    double remainingKg = totalKg;
    double? boxWeight = weightPerBox;

    int boxCount = 0;
    if (boxWeight != null && boxWeight > 0) {
      boxCount = (remainingKg / boxWeight).floor();
      remainingKg -= boxCount * boxWeight;
    }

    int blockCount = 0;
    if (weightPerBlockKg != null && weightPerBlockKg! > 0) {
      blockCount = (remainingKg / weightPerBlockKg!).floor();
      remainingKg -= blockCount * weightPerBlockKg!;
    }

    remainingKg = double.parse(remainingKg.toStringAsFixed(3));

    int unitsCount = 0;
    if (unitsInBlock != null && unitsInBlock! > 0 && weightPerBlockKg != null && weightPerBlockKg! > 0) {
      if (remainingKg > 0) {
        unitsCount = ((remainingKg / weightPerBlockKg!) * unitsInBlock!).floor();
      }
    }

    return {
      'kgCount': remainingKg,
      'blockCount': blockCount,
      'boxCount': boxCount,
      'unitsCount': unitsCount,
    };
  }

  /// Convert all units to pieces (units)
  int convertToUnits({
    int? unitsCount,
    int? blockCount,
    int? boxCount,
  }) {
    int totalUnits = 0;

    if (unitsCount != null) {
      totalUnits += unitsCount;
    }

    if (blockCount != null && unitsInBlock != null) {
      totalUnits += blockCount * unitsInBlock!;
    }

    if (boxCount != null) {
      int? boxUnits = unitsPerBox;
      if (boxUnits != null) {
        totalUnits += boxCount * boxUnits;
      }
    }

    return totalUnits;
  }

  /// Convert units back to boxes, blocks, units
  Map<String, dynamic> convertFromUnitsToStock(int totalUnits) {
    int remainingUnits = totalUnits;
    int? boxUnits = unitsPerBox;

    int boxCount = 0;
    if (boxUnits != null && boxUnits > 0) {
      boxCount = remainingUnits ~/ boxUnits;
      remainingUnits -= boxCount * boxUnits;
    }

    int blockCount = 0;
    if (unitsInBlock != null && unitsInBlock! > 0) {
      blockCount = remainingUnits ~/ unitsInBlock!;
      remainingUnits -= blockCount * unitsInBlock!;
    }

    return {
      'boxCount': boxCount,
      'blockCount': blockCount,
      'unitsCount': remainingUnits,
    };
  }

  /// Calculate block price by units
  double? calculateBlockPrice() {
    if (pricePerUnit != null && unitsInBlock != null) {
      return pricePerUnit! * unitsInBlock!;
    }
    return null;
  }

  /// Calculate block price by weight
  double? calculateBlockPriceByWeight() {
    if (pricePerKg != null && weightPerBlockKg != null) {
      return pricePerKg! * weightPerBlockKg!;
    }
    return null;
  }

  /// Calculate box price by units
  double? calculateBoxPrice() {
    if (pricePerUnit != null && unitsPerBox != null) {
      return pricePerUnit! * unitsPerBox!;
    }
    return null;
  }

  /// Calculate box price by weight
  double? calculateBoxPriceByWeight() {
    if (pricePerKg != null && weightPerBox != null) {
      return pricePerKg! * weightPerBox!;
    }
    return null;
  }

  /// Calculate box price from block weight
  double? calculateBoxPriceKgBlocks() {
    if (pricePerKg != null && weightBlocksInBox != null) {
      return pricePerKg! * weightBlocksInBox!;
    }
    return null;
  }

  /// Calculate total price based on delivery quantities
  double calculateTotalPrice({
    int? unitsCount,
    double? kgCount,
    int? blockCount,
    int? boxCount,
  }) {
    if (isWeightBased) {
      return _calculateWeightBasedPrice(
        unitsCount: unitsCount,
        kgCount: kgCount,
        blockCount: blockCount,
        boxCount: boxCount,
      );
    } else {
      return _calculateUnitBasedPrice(
        unitsCount: unitsCount,
        blockCount: blockCount,
        boxCount: boxCount,
      );
    }
  }

  /// Calculate price for weight-based products
  double _calculateWeightBasedPrice({
    int? unitsCount,
    double? kgCount,
    int? blockCount,
    int? boxCount,
  }) {
    double totalKg = convertToKg(
      kgCount: kgCount,
      blockCount: blockCount,
      boxCount: boxCount,
      unitsCount: unitsCount,
    );

    if (pricePerKg != null) {
      return double.parse((totalKg * pricePerKg!).toStringAsFixed(2));
    }

    // Fallback: calculate by blocks
    if (pricePerUnit != null && unitsInBlock != null && weightPerBlockKg != null) {
      int totalUnits = convertToUnits(
        unitsCount: unitsCount,
        blockCount: blockCount,
        boxCount: boxCount,
      );
      double totalFromUnits = totalUnits * pricePerUnit!;
      return double.parse(totalFromUnits.toStringAsFixed(2));
    }

    return 0.0;
  }

  /// Calculate price for unit-based products
  double _calculateUnitBasedPrice({
    int? unitsCount,
    int? blockCount,
    int? boxCount,
  }) {
    int totalUnits = convertToUnits(
      unitsCount: unitsCount,
      blockCount: blockCount,
      boxCount: boxCount,
    );

    if (pricePerUnit != null) {
      return double.parse((totalUnits * pricePerUnit!).toStringAsFixed(2));
    }

    return 0.0;
  }

  /// Adjust stock (increase or decrease)
  Map<String, dynamic> adjustStock({
    required int currentUnits,
    required double currentKg,
    required int currentBlocks,
    required int currentBoxes,
    required int changeUnits,
    required double changeKg,
    required int changeBlocks,
    required int changeBoxes,
    bool decrease = true,
  }) {
    if (isWeightBased) {
      double currentTotalKg = convertToKg(
        kgCount: currentKg,
        blockCount: currentBlocks,
        boxCount: currentBoxes,
        unitsCount: currentUnits,
      );
      double changeTotalKg = convertToKg(
        kgCount: changeKg,
        blockCount: changeBlocks,
        boxCount: changeBoxes,
        unitsCount: changeUnits,
      );

      double newTotalKg = decrease
          ? max(0.0, currentTotalKg - changeTotalKg)
          : currentTotalKg + changeTotalKg;

      return convertFromKg(newTotalKg);
    } else {
      int currentTotalUnits = convertToUnits(
        unitsCount: currentUnits,
        blockCount: currentBlocks,
        boxCount: currentBoxes,
      );
      int changeTotalUnits = convertToUnits(
        unitsCount: changeUnits,
        blockCount: changeBlocks,
        boxCount: changeBoxes,
      );

      int newTotalUnits = decrease
          ? max(0, currentTotalUnits - changeTotalUnits)
          : currentTotalUnits + changeTotalUnits;

      return convertFromUnitsToStock(newTotalUnits);
    }
  }

  /// Validate input data
  ValidationResult validate({
    int? unitsCount,
    double? kgCount,
    int? blockCount,
    int? boxCount,
    int? availableUnits,
    double? availableKg,
    int? availableBlocks,
    int? availableBoxes,
  }) {
    List<String> errors = [];

    // Check for negative values
    if (unitsCount != null && unitsCount < 0) {
      errors.add('Количество штук не может быть отрицательным');
    }
    if (kgCount != null && kgCount < 0) {
      errors.add('Количество кг не может быть отрицательным');
    }
    if (blockCount != null && blockCount < 0) {
      errors.add('Количество блоков не может быть отрицательным');
    }
    if (boxCount != null && boxCount < 0) {
      errors.add('Количество коробок не может быть отрицательным');
    }

    // Check if any value is provided
    if ((unitsCount == null || unitsCount == 0) &&
        (kgCount == null || kgCount == 0) &&
        (blockCount == null || blockCount == 0) &&
        (boxCount == null || boxCount == 0)) {
      errors.add('Укажите хотя бы одно количество');
    }

    // Check available stock
    if (availableUnits != null && unitsCount != null && unitsCount > availableUnits) {
      errors.add('Превышено доступное количество штук (доступно: $availableUnits)');
    }
    if (availableKg != null && kgCount != null && kgCount > availableKg) {
      errors.add('Превышено доступное количество кг (доступно: ${availableKg.toStringAsFixed(3)})');
    }
    if (availableBlocks != null && blockCount != null && blockCount > availableBlocks) {
      errors.add('Превышено доступное количество блоков (доступно: $availableBlocks)');
    }
    if (availableBoxes != null && boxCount != null && boxCount > availableBoxes) {
      errors.add('Превышено доступное количество коробок (доступно: $availableBoxes)');
    }

    return ValidationResult(
      isValid: errors.isEmpty,
      errors: errors,
    );
  }
}

class ValidationResult {
  final bool isValid;
  final List<String> errors;

  ValidationResult({
    required this.isValid,
    required this.errors,
  });

  String get errorMessage => errors.join('\n');
}
