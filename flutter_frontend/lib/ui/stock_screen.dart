import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/calc.dart';
import '../core/models.dart';
import '../services/data_store.dart';
import 'format.dart';
import 'theme.dart';
import 'widgets/common.dart';

/// Остатки: в машине и на складе дилера (с учётом ещё не отправленных операций).
class StockScreen extends StatefulWidget {
  const StockScreen({super.key});

  @override
  State<StockScreen> createState() => _StockScreenState();
}

class _StockScreenState extends State<StockScreen> {
  String _q = '';

  @override
  Widget build(BuildContext context) {
    final store = context.watch<DataStore>();
    final plate = store.me?.vehiclePlate ?? '';
    return DefaultTabController(
      length: 1 + store.warehouses.length,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Остатки'),
          bottom: TabBar(
            isScrollable: true,
            tabAlignment: TabAlignment.start,
            tabs: [
              Tab(text: plate.isEmpty ? 'Машина' : 'Машина · $plate'),
              for (final w in store.warehouses) Tab(text: w.name),
            ],
          ),
        ),
        body: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
              child: TextField(
                decoration: const InputDecoration(hintText: 'Поиск товара', prefixIcon: Icon(Icons.search)),
                onChanged: (v) => setState(() => _q = v.toLowerCase()),
              ),
            ),
            Expanded(
              child: TabBarView(
                children: [
                  _list(store.vehicleProducts(), 'В машине пусто'),
                  for (final w in store.warehouses) _list(store.warehouseProducts(w.id), 'На складе пусто'),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _list(List<(Product, Qty)> rows, String empty) {
    final filtered = rows.where((r) => _q.isEmpty || r.$1.name.toLowerCase().contains(_q)).toList();
    if (filtered.isEmpty) return EmptyState(icon: Icons.inventory_2_outlined, text: empty);
    return ListView.separated(
      padding: const EdgeInsets.fromLTRB(16, 4, 16, 24),
      itemCount: filtered.length,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (_, i) {
        final (p, q) = filtered[i];
        final main = Calc.compareStock(p, q, Qty.zero).available;
        final unit = Calc.isWeightBased(p) ? 'кг' : 'шт';
        return Panel(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              const TypeBadge(color: AppColors.primary, icon: Icons.inventory_2_outlined, size: 38),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(p.name, style: const TextStyle(fontWeight: FontWeight.w600)),
                    const SizedBox(height: 2),
                    Text(qtyText(q), style: const TextStyle(color: AppColors.muted, fontSize: 12.5)),
                  ],
                ),
              ),
              Text('${unit == 'кг' ? kgText(main) : main} $unit', style: const TextStyle(fontWeight: FontWeight.w700)),
            ],
          ),
        );
      },
    );
  }
}
