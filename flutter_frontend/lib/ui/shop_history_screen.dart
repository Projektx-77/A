import 'package:decimal/decimal.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/models.dart';
import '../services/data_store.dart';
import 'format.dart';
import 'theme.dart';
import 'widgets/common.dart';

/// История баланса магазина с фильтрами — считается локально из операций
/// (доставки +, возвраты и оплаты −), начало — начальный долг магазина.
class ShopHistoryScreen extends StatefulWidget {
  const ShopHistoryScreen({super.key, required this.shop});
  final Shop shop;

  @override
  State<ShopHistoryScreen> createState() => _ShopHistoryScreenState();
}

class _HistoryEvent {
  final Operation op;
  final Decimal delta; // + долг вырос, − долг уменьшился
  const _HistoryEvent(this.op, this.delta);
}

class _ShopHistoryScreenState extends State<ShopHistoryScreen> {
  DateTime? _from;
  DateTime? _to;
  final _types = <OpType>{OpType.shopDelivery, OpType.shopReturn, OpType.shopPayment};
  String _q = '';

  List<_HistoryEvent> _events(DataStore store) {
    final ops = store
        .opsOfShop(widget.shop)
        .where((o) => _types.contains(o.type))
        .where((o) {
          final d = o.createdAt.toLocal();
          if (_from != null && d.isBefore(DateTime(_from!.year, _from!.month, _from!.day))) return false;
          if (_to != null &&
              d.isAfter(DateTime(_to!.year, _to!.month, _to!.day, 23, 59, 59))) {
            return false;
          }
          if (_q.isNotEmpty) {
            final t = '${o.info['product_name'] ?? ''} ${o.info['description'] ?? ''}'
                .toLowerCase();
            if (!t.contains(_q.toLowerCase())) return false;
          }
          return true;
        })
        .toList()
      ..sort((a, b) => a.createdAt.compareTo(b.createdAt));

    return [
      for (final o in ops)
        _HistoryEvent(o, switch (o.type) {
          OpType.shopDelivery => o.total,
          _ => -o.total,
        }),
    ];
  }

  @override
  Widget build(BuildContext context) {
    final store = context.watch<DataStore>();
    final events = _events(store);

    // Текущий баланс с учётом всех операций (не только отфильтрованных)
    final balance = store.balanceOf(widget.shop);

    // Бегущий баланс по отфильтрованной истории: идём от «текущего» назад
    // по дельтам, чтобы верхняя строка сходилась с актуальным балансом.
    var running = balance;
    final backwards = <(_HistoryEvent, Decimal)>[];
    for (var i = events.length - 1; i >= 0; i--) {
      backwards.add((events[i], running));
      running -= events[i].delta;
    }
    final rows = backwards.reversed.toList();

    return Scaffold(
      appBar: AppBar(title: Text('Баланс: ${widget.shop.name}')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
            child: Panel(
              child: Row(children: [
                const Text('Текущий баланс', style: TextStyle(color: AppColors.muted)),
                const Spacer(),
                Text(money(balance.abs()),
                    style: TextStyle(
                        fontWeight: FontWeight.w800,
                        fontSize: 16,
                        color: balance > Decimal.zero
                            ? AppColors.danger
                            : (balance < Decimal.zero ? AppColors.success : AppColors.text))),
                const SizedBox(width: 6),
                Text(balance > Decimal.zero ? 'долг' : (balance < Decimal.zero ? 'переплата' : ''),
                    style: const TextStyle(color: AppColors.muted, fontSize: 12)),
              ]),
            ),
          ),
          SizedBox(
            height: 48,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: [
                _chip('Все', _types.length == 3, () => setState(() {
                      _types
                        ..clear()
                        ..addAll([OpType.shopDelivery, OpType.shopReturn, OpType.shopPayment]);
                    })),
                _chip('Доставка', _types.length == 1 && _types.contains(OpType.shopDelivery),
                    () => setState(() {
                          _types
                            ..clear()
                            ..add(OpType.shopDelivery);
                        })),
                _chip('Возврат', _types.length == 1 && _types.contains(OpType.shopReturn),
                    () => setState(() {
                          _types
                            ..clear()
                            ..add(OpType.shopReturn);
                        })),
                _chip('Оплата', _types.length == 1 && _types.contains(OpType.shopPayment),
                    () => setState(() {
                          _types
                            ..clear()
                            ..add(OpType.shopPayment);
                        })),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(children: [
              Expanded(
                child: OutlinedButton.icon(
                  icon: const Icon(Icons.date_range, size: 18),
                  label: Text(_from == null && _to == null
                      ? 'Период'
                      : '${_from == null ? '…' : dateText(_from!)} — ${_to == null ? '…' : dateText(_to!)}'),
                  onPressed: _pickRange,
                ),
              ),
              if (_from != null || _to != null || _q.isNotEmpty)
                IconButton(
                  icon: const Icon(Icons.filter_alt_off_outlined),
                  onPressed: () => setState(() {
                    _from = _to = null;
                    _q = '';
                  }),
                ),
            ]),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 4),
            child: TextField(
              decoration: const InputDecoration(
                hintText: 'Товар или описание',
                prefixIcon: Icon(Icons.search),
              ),
              onChanged: (v) => setState(() => _q = v),
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child: rows.isEmpty
                ? const EmptyState(icon: Icons.history, text: 'Операций за выбранный период нет')
                : ListView.separated(
                    padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
                    itemCount: rows.length,
                    separatorBuilder: (_, __) => const Divider(height: 1),
                    itemBuilder: (_, i) {
                      final (ev, bal) = rows[i];
                      final o = ev.op;
                      final positive = ev.delta >= Decimal.zero;
                      return ListTile(
                        contentPadding: EdgeInsets.zero,
                        leading: TypeBadge(
                            color: AppColors.of(o.type), icon: AppColors.icon(o.type), size: 36),
                        title: Text(
                          '${o.info['product_name'] ?? o.info['shop_name'] ?? o.type.label}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
                        ),
                        subtitle: Text(
                          '${dateTimeText(o.createdAt)} · ${o.type.label}'
                          '${o.type == OpType.shopPayment ? ' · ${o.method.label}' : ''}',
                          style: const TextStyle(color: AppColors.muted, fontSize: 12),
                        ),
                        trailing: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          crossAxisAlignment: CrossAxisAlignment.end,
                          children: [
                            Text(
                              '${positive ? '+' : '−'}${money(ev.delta.abs(), withCurrency: false)}',
                              style: TextStyle(
                                fontWeight: FontWeight.w700,
                                color: positive ? AppColors.danger : AppColors.success,
                              ),
                            ),
                            Text('баланс ${money(bal.abs(), withCurrency: false)}',
                                style: const TextStyle(color: AppColors.muted, fontSize: 11)),
                          ],
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }

  Widget _chip(String text, bool selected, VoidCallback onTap) => Padding(
        padding: const EdgeInsets.only(right: 8),
        child: ChoiceChip(label: Text(text), selected: selected, onSelected: (_) => onTap()),
      );

  Future<void> _pickRange() async {
    final now = DateTime.now();
    final picked = await showDateRangePicker(
      context: context,
      firstDate: DateTime(now.year - 3),
      lastDate: now,
      initialDateRange: _from == null && _to == null
          ? null
          : DateTimeRange(start: _from ?? now, end: _to ?? now),
    );
    if (picked != null) {
      setState(() {
        _from = picked.start;
        _to = picked.end;
      });
    }
  }
}
