import 'package:decimal/decimal.dart';

import 'models.dart';

/// Точная копия расчётов Django (glawnoe/models.py: CalculationMixin,
/// ShopDelivery/ShopReturn.calculate_total_price, VehicleDelivery.calculate_fields)
/// и валидаций (serializers.py, clean()).
///
/// Сервер остаётся главным: после синхронизации сумма берётся с сервера,
/// а на телефоне считается та же сумма заранее — чтобы работать оффлайн.
class Calc {
  Calc._();

  static final Decimal _zero = Decimal.zero;
  static final Decimal _hundred = Decimal.fromInt(100);

  static bool _pos(Decimal? v) => v != null && v > _zero; // Python: `if value` для положительных
  static bool _truthy(Decimal? v) => v != null && v != _zero;
  static bool _truthyInt(int? v) => v != null && v != 0;

  static Decimal _div(Decimal a, Decimal b) => (a / b).toDecimal(scaleOnInfinitePrecision: 12);

  /// Округление как Decimal.quantize(0.01, ROUND_HALF_UP) для сумм ≥ 0.
  static Decimal round2(Decimal v) => v.round(scale: 2);

  // ---------------------------------------------------------------- тип товара

  /// Остатки считаются в кг, если у товара задан вес блока (_is_weight_based_product).
  static bool isWeightBased(Product p) => _pos(p.weightPerBlockKg);

  /// Правило сериализатора: только цена за штуку → кг запрещены.
  static bool isUnitOnly(Product p) => _truthy(p.pricePerUnit) && !_truthy(p.pricePerKg);

  /// Правило сериализатора: только цена за кг → штуки запрещены.
  static bool isWeightOnly(Product p) => _truthy(p.pricePerKg) && !_truthy(p.pricePerUnit);

  static bool hasBlockSettings(Product p) => p.unitsInBlock != null || p.weightPerBlockKg != null;

  static bool hasBoxSettings(Product p) =>
      p.manualUnitsPerBox != null ||
      p.manualWeightPerBox != null ||
      ((p.unitsInBlock != null || p.weightPerBlockKg != null) && p.blocksInBox != null) ||
      (p.unitsPerBox ?? 0) > 0 ||
      (p.weightPerBox ?? _zero) > _zero;

  static String productKind(Product p) {
    if (isUnitOnly(p)) return 'Штучный';
    if (isWeightOnly(p)) return 'Весовой';
    if (_truthy(p.pricePerUnit) && _truthy(p.pricePerKg)) return 'Штучный и весовой';
    return 'Без цены';
  }

  // ---------------------------------------------------------------- упаковка

  /// Вес коробки для остатков: weight_blocks_in_box (или вес блока × блоков) или ручной вес.
  static Decimal? _stockBoxWeight(Product p) {
    var wbib = p.weightBlocksInBox;
    if (wbib == null && _truthy(p.weightPerBlockKg) && _truthyInt(p.blocksInBox)) {
      wbib = p.weightPerBlockKg! * Decimal.fromInt(p.blocksInBox!);
    }
    if (_truthy(wbib)) return wbib;
    return p.manualWeightPerBox;
  }

  /// Штук в коробке для остатков (_convert_to_units): расчётное, потом ручное.
  static int? _stockBoxUnits(Product p) {
    var upb = p.unitsPerBox;
    if (upb == null && _truthyInt(p.unitsInBlock) && _truthyInt(p.blocksInBox)) {
      upb = p.unitsInBlock! * p.blocksInBox!;
    }
    if (_truthyInt(upb)) return upb;
    return p.manualUnitsPerBox;
  }

  // ---------------------------------------------------------------- конвертация (_convert_*)

  static Decimal toKg(Product p, Qty q) {
    var total = _zero;
    total += q.kg;
    final wpb = p.weightPerBlockKg;
    if (q.blocks != 0 && _truthy(wpb)) total += Decimal.fromInt(q.blocks) * wpb!;
    if (q.boxes != 0) {
      final bw = _stockBoxWeight(p);
      if (_truthy(bw)) total += Decimal.fromInt(q.boxes) * bw!;
    }
    final uib = p.unitsInBlock;
    if (q.units != 0 && _truthyInt(uib) && _pos(wpb)) {
      final blocksFromUnits = q.units ~/ uib!;
      final rest = q.units % uib;
      if (blocksFromUnits > 0) total += Decimal.fromInt(blocksFromUnits) * wpb!;
      if (rest > 0) total += Decimal.fromInt(rest) * _div(wpb!, Decimal.fromInt(uib));
    }
    return total;
  }

  static int toUnits(Product p, Qty q) {
    var total = q.units;
    if (q.blocks != 0 && _truthyInt(p.unitsInBlock)) total += q.blocks * p.unitsInBlock!;
    final bu = _stockBoxUnits(p);
    if (q.boxes != 0 && _truthyInt(bu)) total += q.boxes * bu!;
    return total;
  }

  /// Кг → коробки, блоки, остаток в кг (исправленная версия Django: остаток не дублируется в штуках).
  static Qty fromKg(Product p, Decimal totalKg) {
    var rest = totalKg;
    var boxes = 0;
    var blocks = 0;
    final bw = _stockBoxWeight(p);
    if (bw != null && bw > _zero) {
      boxes = _div(rest, bw).floor().toBigInt().toInt();
      rest -= Decimal.fromInt(boxes) * bw;
    }
    final wpb = p.weightPerBlockKg;
    if (wpb != null && wpb > _zero) {
      blocks = _div(rest, wpb).floor().toBigInt().toInt();
      rest -= Decimal.fromInt(blocks) * wpb;
    }
    return Qty(kg: rest.round(scale: 3), blocks: blocks, boxes: boxes);
  }

  static Qty fromUnits(Product p, int total) {
    var rest = total;
    var boxes = 0;
    var blocks = 0;
    final bu = _stockBoxUnits(p);
    if (bu != null && bu > 0) {
      boxes = rest ~/ bu;
      rest -= boxes * bu;
    }
    final uib = p.unitsInBlock;
    if (uib != null && uib > 0) {
      blocks = rest ~/ uib;
      rest -= blocks * uib;
    }
    return Qty(units: rest, blocks: blocks, boxes: boxes);
  }

  /// adjust_stock: остаток ± изменение с распаковкой, не ниже нуля.
  static Qty adjust(Product p, Qty stock, Qty change, {required bool decrease}) {
    if (isWeightBased(p)) {
      final cur = toKg(p, stock);
      final ch = toKg(p, change);
      var next = decrease ? cur - ch : cur + ch;
      if (next < _zero) next = _zero;
      return fromKg(p, next);
    }
    final cur = toUnits(p, stock);
    final ch = toUnits(p, change);
    var next = decrease ? cur - ch : cur + ch;
    if (next < 0) next = 0;
    return fromUnits(p, next);
  }

  /// Сколько есть и сколько нужно — в «главной» единице товара (кг или шт).
  static ({Decimal available, Decimal required, bool enough, String unit}) compareStock(
      Product p, Qty stock, Qty need) {
    if (isWeightBased(p)) {
      final a = toKg(p, stock);
      final r = toKg(p, need);
      return (available: a, required: r, enough: a >= r, unit: 'кг');
    }
    final a = toUnits(p, stock);
    final r = toUnits(p, need);
    return (available: Decimal.fromInt(a), required: Decimal.fromInt(r), enough: a >= r, unit: 'шт');
  }

  // ---------------------------------------------------------------- суммы

  /// ShopDelivery / ShopReturn.calculate_total_price: вес и штуки складываются, затем скидка.
  static Decimal shopTotal(Product p, Qty q, Decimal discountPercent) {
    final wpb = p.weightPerBlockKg;
    var wbib = p.weightBlocksInBox;
    if (wbib == null && _truthy(wpb) && _truthyInt(p.blocksInBox)) {
      wbib = wpb! * Decimal.fromInt(p.blocksInBox!);
    }
    var upb = p.unitsPerBox;
    if (upb == null && _truthyInt(p.unitsInBlock) && _truthyInt(p.blocksInBox)) {
      upb = p.unitsInBlock! * p.blocksInBox!;
    }

    var base = _zero;
    final ppk = p.pricePerKg;
    if (_truthy(ppk)) {
      if (q.kg != _zero) base += q.kg * ppk!;
      if (q.blocks != 0 && _truthy(wpb)) base += Decimal.fromInt(q.blocks) * wpb! * ppk!;
      if (q.boxes != 0) {
        final bw = _truthy(wbib) ? wbib : p.manualWeightPerBox;
        if (_truthy(bw)) base += Decimal.fromInt(q.boxes) * bw! * ppk!;
      }
    }
    final ppu = p.pricePerUnit;
    if (_truthy(ppu)) {
      if (q.units != 0) base += Decimal.fromInt(q.units) * ppu!;
      if (q.blocks != 0 && _truthyInt(p.unitsInBlock)) base += Decimal.fromInt(q.blocks * p.unitsInBlock!) * ppu!;
      if (q.boxes != 0 && _truthyInt(upb)) base += Decimal.fromInt(q.boxes * upb!) * ppu!;
    }
    if (base > _zero && discountPercent > _zero) {
      base -= _div(base * discountPercent, _hundred);
    }
    return round2(base);
  }

  /// Значения упаковки после CalculationMixin.calculate_fields (вес блока округляется до 0.01).
  static ({Decimal? wpb, Decimal? wbib, int? upb, Decimal? weightPerBox}) _mixinPacking(Product p) {
    final wpb = p.weightPerBlockKg == null ? null : round2(p.weightPerBlockKg!);
    var wbib = p.weightBlocksInBox;
    Decimal? wpbox;
    if (_truthy(wpb) && _truthyInt(p.blocksInBox)) {
      wbib = round2(wpb! * Decimal.fromInt(p.blocksInBox!));
      wpbox = wbib;
    } else if (p.manualWeightPerBox != null) {
      wpbox = round2(p.manualWeightPerBox!);
    }
    int? upb;
    if (p.manualUnitsPerBox != null) {
      upb = p.manualUnitsPerBox;
    } else {
      final v = (p.unitsInBlock ?? 0) * (p.blocksInBox ?? 0);
      upb = v > 0 ? v : null;
    }
    return (wpb: wpb, wbib: wbib, upb: upb, weightPerBox: wpbox);
  }

  /// CalculationMixin.calculate_fields — используется для «Возврата на склад»:
  /// либо по весу, либо по штукам (не складываются).
  static Decimal mixinTotal(Product p, Qty q) {
    final pk = _mixinPacking(p);
    final units = q.units + q.blocks * (p.unitsInBlock ?? 0) + q.boxes * (pk.upb ?? 0);

    var kg = q.kg;
    if (_truthy(pk.wpb)) {
      kg += Decimal.fromInt(q.blocks) * pk.wpb! + Decimal.fromInt(q.boxes) * (pk.wbib ?? _zero);
    } else if (_truthy(p.manualWeightPerBox)) {
      kg += Decimal.fromInt(q.boxes) * p.manualWeightPerBox!;
    }
    kg = round2(kg);

    final ppk = p.pricePerKg;
    final ppu = p.pricePerUnit;
    var total = _zero;
    if (_truthy(ppk) && _truthy(kg)) {
      total = q.kg * ppk!;
      if (_truthy(pk.wpb)) {
        total += Decimal.fromInt(q.blocks) * pk.wpb! * ppk;
        total += Decimal.fromInt(q.boxes) * (pk.wbib ?? _zero) * ppk;
      } else if (_truthy(p.manualWeightPerBox)) {
        total += Decimal.fromInt(q.boxes) * p.manualWeightPerBox! * ppk;
      }
    } else if (_truthy(ppu) && units > 0) {
      total = Decimal.fromInt(units) * ppu!;
    }
    return total > _zero ? round2(total) : _zero;
  }

  /// VehicleDelivery.calculate_fields — «Товар в машину»: штуки × цена + кг × цена.
  static Decimal vehicleDeliveryTotal(Product p, Qty q) {
    final pk = _mixinPacking(p);
    final units = q.units + q.blocks * (p.unitsInBlock ?? 0) + q.boxes * (pk.upb ?? 0);
    final kg = round2(
        q.kg + Decimal.fromInt(q.blocks) * (pk.wpb ?? _zero) + Decimal.fromInt(q.boxes) * (pk.weightPerBox ?? _zero));
    final byUnits = Decimal.fromInt(units) * (p.pricePerUnit ?? _zero);
    final byKg = kg * (p.pricePerKg ?? _zero);
    if (_truthy(p.pricePerUnit) && _truthy(p.pricePerKg)) return round2(byUnits + byKg);
    if (_truthy(p.pricePerUnit)) return round2(byUnits);
    if (_truthy(p.pricePerKg)) return round2(byKg);
    return _zero;
  }

  static Decimal totalFor(OpType type, Product p, Qty q, {Decimal? discount}) {
    switch (type) {
      case OpType.shopDelivery:
      case OpType.shopReturn:
        return shopTotal(p, q, discount ?? _zero);
      case OpType.vehicleDelivery:
        return vehicleDeliveryTotal(p, q);
      case OpType.vehicleReturn:
        return mixinTotal(p, q);
      default:
        return _zero;
    }
  }

  // ---------------------------------------------------------------- валидация

  /// Те же проверки и тексты, что в Django (serializers.py + clean()).
  static String? validateQty(Product p, Qty q, {required int kgScale}) {
    if (q.units < 0 || q.blocks < 0 || q.boxes < 0 || q.kg < _zero) {
      return 'Количество не может быть отрицательным';
    }
    if (q.isEmpty) return 'Укажите количество товара (штуки, кг, блоки или коробки)';
    if (q.kg.scale > kgScale) return 'Кг: не больше $kgScale знаков после запятой';
    if (isUnitOnly(p) && q.kg != _zero) {
      return 'Продукт «${p.name}» является штучным (цена за штуку: ${p.pricePerUnit}). '
          'Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.';
    }
    if (isWeightOnly(p) && q.units != 0) {
      return 'Продукт «${p.name}» продаётся по весу (цена за кг: ${p.pricePerKg}). '
          'Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.';
    }
    if (q.blocks > 0 && !hasBlockSettings(p)) {
      return 'Продукт «${p.name}» не имеет настроек блоков (units_in_block, weight_per_block_kg). '
          'Нельзя указывать количество блоков.';
    }
    if (q.boxes > 0 && !hasBoxSettings(p)) {
      return 'Продукт «${p.name}» не имеет настроек коробок (manual_units_per_box, manual_weight_per_box, blocks_in_box). '
          'Нельзя указывать количество коробок.';
    }
    return null;
  }

  /// Текст нехватки как в Django: «Не хватает: 2 коробок, 1 блоков, 0.500 кг».
  static String shortageText(Product p, Qty stock, Qty need) {
    final c = compareStock(p, stock, need);
    final diff = c.required - c.available;
    final parts = <String>[];
    if (isWeightBased(p)) {
      final s = fromKg(p, diff);
      if (s.boxes > 0) parts.add('${s.boxes} коробок');
      if (s.blocks > 0) parts.add('${s.blocks} блоков');
      if (s.kg > _zero) parts.add('${s.kg.toStringAsFixed(3)} кг');
      return 'Доступно: ${c.available.toStringAsFixed(3)} кг, требуется: ${c.required.toStringAsFixed(3)} кг. '
          'Не хватает: ${parts.isEmpty ? '${diff.toStringAsFixed(3)} кг' : parts.join(', ')}';
    }
    final s = fromUnits(p, diff.toBigInt().toInt());
    if (s.boxes > 0) parts.add('${s.boxes} коробок');
    if (s.blocks > 0) parts.add('${s.blocks} блоков');
    if (s.units > 0) parts.add('${s.units} штук');
    return 'Доступно: ${c.available} шт, требуется: ${c.required} шт. '
        'Не хватает: ${parts.isEmpty ? '$diff штук' : parts.join(', ')}';
  }
}
