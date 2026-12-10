import 'package:decimal/decimal.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/models.dart';
import '../services/data_store.dart';
import 'format.dart';
import 'operation_details.dart';
import 'theme.dart';
import 'widgets/common.dart';

/// История операций по дням с фильтром по типу.
class OperationsScreen extends StatefulWidget {
  const OperationsScreen({super.key, this.initialType});
  final OpType? initialType;

  @override
  State<OperationsScreen> createState() => _OperationsScreenState();
}

class _OperationsScreenState extends State<OperationsScreen> {
  OpType? _type;
  DateTime _day = DateTime.now();

  @override
  void initState() {
    super.initState();
    _type = widget.initialType;
  }

  bool get _isToday {
    final n = DateTime.now();
    return n.year == _day.year && n.month == _day.month && n.day == _day.day;
  }

  Future<void> _pickDay() async {
    final d = await showDatePicker(
      context: context,
      initialDate: _day,
      firstDate: DateTime.now().subtract(const Duration(days: 60)),
      lastDate: DateTime.now(),
      locale: const Locale('ru'),
    );
    if (d != null) setState(() => _day = d);
  }

  @override
  Widget build(BuildContext context) {
    final store = context.watch<DataStore>();
    final ops = store.operationsOn(_day, type: _type);
    final sum = ops.fold(Decimal.zero, (s, o) => s + o.total);

    return Scaffold(
      appBar: AppBar(title: Text(_type?.label ?? 'История')),
      body: Column(
        children: [
          SizedBox(
            height: 46,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: [
                _chip('Все', _type == null, () => setState(() => _type = null)),
                for (final t in OpType.values) _chip(t.label, _type == t, () => setState(() => _type = t)),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(8, 4, 8, 4),
            child: Row(
              children: [
                IconButton(
                  icon: const Icon(Icons.chevron_left),
                  onPressed: () => setState(() => _day = _day.subtract(const Duration(days: 1))),
                ),
                Expanded(
                  child: InkWell(
                    onTap: _pickDay,
                    borderRadius: BorderRadius.circular(10),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      child: Text(_isToday ? 'Сегодня' : dateText(_day),
                          textAlign: TextAlign.center, style: const TextStyle(fontWeight: FontWeight.w600)),
                    ),
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.chevron_right),
                  onPressed: _isToday ? null : () => setState(() => _day = _day.add(const Duration(days: 1))),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Panel(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              child: Row(
                children: [
                  Text('${ops.length} операций', style: const TextStyle(color: AppColors.muted)),
                  const Spacer(),
                  if (_type != null) Text(money(sum), style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),
          Expanded(
            child: ops.isEmpty
                ? const EmptyState(icon: Icons.receipt_long_outlined, text: 'Операций нет')
                : ListView(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 24),
                    children: [
                      Card(
                        clipBehavior: Clip.antiAlias,
                        child: Column(
                          children: [
                            for (final op in ops) OperationTile(op, onTap: () => showOperationDetails(context, op)),
                          ],
                        ),
                      ),
                    ],
                  ),
          ),
        ],
      ),
    );
  }

  Widget _chip(String text, bool selected, VoidCallback onTap) => Padding(
        padding: const EdgeInsets.only(right: 8, top: 4),
        child: ChoiceChip(label: Text(text), selected: selected, onSelected: (_) => onTap()),
      );
}
