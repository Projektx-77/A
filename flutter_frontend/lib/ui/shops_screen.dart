import 'package:decimal/decimal.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/models.dart';
import '../services/data_store.dart';
import 'forms/shop_form_screen.dart';
import 'format.dart';
import 'home_screen.dart';
import 'shop_equipment_screen.dart';
import 'shop_history_screen.dart';
import 'theme.dart';
import 'widgets/common.dart';

/// Магазины торгового: долг / переплата и быстрые действия.
/// Создание и редактирование — оффлайн; удаление только у дилера.
class ShopsScreen extends StatefulWidget {
  const ShopsScreen({super.key});

  @override
  State<ShopsScreen> createState() => _ShopsScreenState();
}

class _ShopsScreenState extends State<ShopsScreen> {
  String _q = '';
  bool _onlyDebt = false;

  @override
  Widget build(BuildContext context) {
    final store = context.watch<DataStore>();
    final q = _q.toLowerCase();
    final shops = store.shops.where((s) {
      if (_onlyDebt && store.balanceOf(s) <= Decimal.zero) return false;
      if (q.isEmpty) return true;
      return s.name.toLowerCase().contains(q) ||
          s.code.toLowerCase().contains(q) ||
          s.phone.contains(q);
    }).toList();
    final totalDebt = store.shops
        .map((s) => store.balanceOf(s))
        .where((b) => b > Decimal.zero)
        .fold(Decimal.zero, (a, b) => a + b);

    return Scaffold(
      appBar: AppBar(title: const Text('Магазины')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => Navigator.push(
          context,
          MaterialPageRoute(builder: (_) => const ShopFormScreen()),
        ),
        icon: const Icon(Icons.add),
        label: const Text('Магазин'),
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 88),
        children: [
          Panel(
            child: Row(
              children: [
                const Text('Долг всех магазинов', style: TextStyle(color: AppColors.muted)),
                const Spacer(),
                Text(money(totalDebt),
                    style: const TextStyle(
                        fontWeight: FontWeight.w800, fontSize: 16, color: AppColors.danger)),
              ],
            ),
          ),
          const SizedBox(height: 12),
          TextField(
            decoration: const InputDecoration(
                hintText: 'Название, код или телефон', prefixIcon: Icon(Icons.search)),
            onChanged: (v) => setState(() => _q = v),
          ),
          const SizedBox(height: 8),
          Row(children: [
            FilterChip(
              label: const Text('Только с долгом'),
              selected: _onlyDebt,
              onSelected: (v) => setState(() => _onlyDebt = v),
            ),
          ]),
          const SizedBox(height: 8),
          if (shops.isEmpty) const EmptyState(icon: Icons.storefront_outlined, text: 'Магазинов нет'),
          for (final s in shops)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: _ShopCard(shop: s, balance: store.balanceOf(s)),
            ),
        ],
      ),
    );
  }
}

class _ShopCard extends StatelessWidget {
  const _ShopCard({required this.shop, required this.balance});
  final Shop shop;
  final Decimal balance;

  @override
  Widget build(BuildContext context) {
    final debt = balance > Decimal.zero;
    final over = balance < Decimal.zero;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => _actions(context),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              const TypeBadge(color: AppColors.payment, icon: Icons.storefront_outlined, size: 40),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(children: [
                      Flexible(
                        child: Text(shop.name,
                            style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
                            overflow: TextOverflow.ellipsis),
                      ),
                      if (shop.isLocal) ...[
                        const SizedBox(width: 6),
                        const Icon(Icons.cloud_off_outlined, size: 14, color: AppColors.muted),
                      ],
                    ]),
                    Text(
                        [
                          if (shop.code.isNotEmpty) shop.code,
                          if (shop.phone.isNotEmpty) shop.phone,
                          if (shop.isLocal) 'на телефоне',
                        ].join(' · '),
                        style: const TextStyle(color: AppColors.muted, fontSize: 12.5)),
                  ],
                ),
              ),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Text(money(balance.abs()),
                      style: TextStyle(
                          fontWeight: FontWeight.w700,
                          color: debt
                              ? AppColors.danger
                              : (over ? AppColors.success : AppColors.text))),
                  Text(debt ? 'долг' : (over ? 'переплата' : 'нет долга'),
                      style: const TextStyle(color: AppColors.muted, fontSize: 11.5)),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  void _actions(BuildContext context) {
    showModalBottomSheet(
      context: context,
      builder: (c) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(8, 0, 8, 12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Text(shop.name,
                    style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
              ),
              for (final t in [OpType.shopDelivery, OpType.shopPayment, OpType.shopReturn])
                ListTile(
                  leading: TypeBadge(color: AppColors.of(t), icon: AppColors.icon(t)),
                  title: Text(t.label, style: const TextStyle(fontWeight: FontWeight.w600)),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () {
                    Navigator.pop(c);
                    HomeScreen.openOperation(context, t, shop: shop);
                  },
                ),
              const Divider(),
              ListTile(
                leading: const TypeBadge(color: AppColors.entity, icon: Icons.inventory_2_outlined),
                title: const Text('Оборудование', style: TextStyle(fontWeight: FontWeight.w600)),
                subtitle: const Text('Полки и холодильники'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () {
                  Navigator.pop(c);
                  Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => ShopEquipmentScreen(shop: shop)),
                  );
                },
              ),
              ListTile(
                leading: const TypeBadge(color: AppColors.entity, icon: Icons.history),
                title: const Text('История баланса', style: TextStyle(fontWeight: FontWeight.w600)),
                trailing: const Icon(Icons.chevron_right),
                onTap: () {
                  Navigator.pop(c);
                  Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => ShopHistoryScreen(shop: shop)),
                  );
                },
              ),
              ListTile(
                leading: const TypeBadge(color: AppColors.entity, icon: Icons.edit_outlined),
                title: const Text('Редактировать', style: TextStyle(fontWeight: FontWeight.w600)),
                trailing: const Icon(Icons.chevron_right),
                onTap: () {
                  Navigator.pop(c);
                  Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => ShopFormScreen(shop: shop)),
                  );
                },
              ),
            ],
          ),
        ),
      ),
    );
  }
}
