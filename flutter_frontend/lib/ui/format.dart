import 'package:decimal/decimal.dart';
import 'package:intl/intl.dart';

import '../core/models.dart';

const currency = 'TMT';

final _money = NumberFormat('#,##0.00', 'ru');
final _kg = NumberFormat('#,##0.###', 'ru');

String money(Decimal v, {bool withCurrency = true}) {
  final s = _money.format(v.toDouble());
  return withCurrency ? '$s $currency' : s;
}

String kgText(Decimal v) => _kg.format(v.toDouble());

/// «2 кор · 3 бл · 5 шт · 1,5 кг» — только ненулевые части.
String qtyText(Qty q) {
  final parts = <String>[
    if (q.boxes != 0) '${q.boxes} кор',
    if (q.blocks != 0) '${q.blocks} бл',
    if (q.units != 0) '${q.units} шт',
    if (q.kg != Decimal.zero) '${kgText(q.kg)} кг',
  ];
  return parts.isEmpty ? '0' : parts.join(' · ');
}

String timeText(DateTime utc) => DateFormat('HH:mm').format(utc.toLocal());
String dateText(DateTime d) => DateFormat('d MMMM, EEEE', 'ru').format(d);
String dateTimeText(DateTime utc) => DateFormat('d MMM, HH:mm', 'ru').format(utc.toLocal());

/// Ввод числа: «1,5» и «1.5» одинаково.
Decimal? parseDecimal(String s) {
  final t = s.trim().replaceAll(' ', '').replaceAll(',', '.');
  if (t.isEmpty) return null;
  return Decimal.tryParse(t);
}
