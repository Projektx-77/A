import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/models.dart';
import '../services/data_store.dart';
import '../services/sync_service.dart';
import 'forms/payment_form_screen.dart';
import 'forms/trade_form_screen.dart';
import 'format.dart';
import 'operation_details.dart';
import 'operations_screen.dart';
import 'settings_screen.dart';
import 'shops_screen.dart';
import 'stock_screen.dart';
import 'theme.dart';
import 'widgets/common.dart';
import 'widgets/sync_button.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  static Future<void> open(BuildContext context, Widget screen) =>
      Navigator.of(context).push(MaterialPageRoute(builder: (_) => screen));

  static Future<void> openOperation(BuildContext context, OpType type, {Shop? shop}) {
    final Widget screen = switch (type) {
      OpType.shopPayment => PaymentFormScreen(shop: shop),
      OpType.dealerPayment => const DealerPaymentScreen(),
      _ => TradeFormScreen(type: type, shop: shop),
    };
    return open(context, screen);
  }

  void _showAddSheet(BuildContext context) {
    showModalBottomSheet(
      context: context,
      builder: (sheetCtx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Padding(
                padding: EdgeInsets.only(left: 4, bottom: 12),
                child: Text('Новая операция', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
              ),
              for (final (type, hint) in [
                (OpType.shopDelivery, 'Товар из машины в магазин'),
                (OpType.shopPayment, 'Деньги от магазина'),
                (OpType.shopReturn, 'Товар из магазина в машину'),
              ])
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: _BigAction(
                    type: type,
                    hint: hint,
                    onTap: () {
                      Navigator.pop(sheetCtx);
                      openOperation(context, type);
                    },
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final store = context.watch<DataStore>();
    final sync = context.read<SyncService>();
    final now = DateTime.now();
    final me = store.me;
    final todayOps = store.operationsOn(now);

    return Scaffold(
      appBar: AppBar(
        toolbarHeight: 68,
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(me?.name.isNotEmpty == true ? me!.name : 'Торговый',
                style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
            Text(dateText(now), style: const TextStyle(fontSize: 13, color: AppColors.muted)),
          ],
        ),
        actions: [
          const SyncButton(),
          IconButton(
            tooltip: 'Настройки',
            icon: const Icon(Icons.more_vert),
            onPressed: () => open(context, const SettingsScreen()),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.large(
        onPressed: () => _showAddSheet(context),
        tooltip: 'Новая операция',
        child: const Icon(Icons.add, size: 36),
      ),
      body: RefreshIndicator(
        onRefresh: () => sync.syncNow(fresh: true),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 120),
          children: [
            if (!store.hasData) const _FirstSyncHint(),
            const SectionTitle('Сегодня'),
            Row(
              children: [
                for (final t in [OpType.shopDelivery, OpType.shopPayment, OpType.shopReturn]) ...[
                  Expanded(
                    child: _StatCard(
                      type: t,
                      total: store.totalOn(now, t),
                      onTap: () => open(context, OperationsScreen(initialType: t)),
                    ),
                  ),
                  if (t != OpType.shopReturn) const SizedBox(width: 10),
                ],
              ],
            ),
            const SizedBox(height: 10),
            _MoneyStrip(store: store, onTap: () => openOperation(context, OpType.dealerPayment)),
            const SectionTitle('Торговля'),
            GridView.count(
              crossAxisCount: 2,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 10,
              crossAxisSpacing: 10,
              childAspectRatio: 1.55,
              children: [
                _Tile(
                  color: AppColors.vehicle,
                  icon: Icons.move_to_inbox_outlined,
                  title: 'Получить товар',
                  subtitle: 'Со склада в машину',
                  onTap: () => openOperation(context, OpType.vehicleDelivery),
                ),
                _Tile(
                  color: AppColors.primary,
                  icon: Icons.local_shipping_outlined,
                  title: 'Товар в машине',
                  subtitle: '${store.vehicleProducts().length} позиций',
                  onTap: () => open(context, const StockScreen()),
                ),
                _Tile(
                  color: AppColors.warehouse,
                  icon: Icons.warehouse_outlined,
                  title: 'Возврат на склад',
                  subtitle: 'Из машины на склад',
                  onTap: () => openOperation(context, OpType.vehicleReturn),
                ),
                _Tile(
                  color: AppColors.dealer,
                  icon: Icons.account_balance_wallet_outlined,
                  title: 'Деньги дилеру',
                  subtitle: money(store.moneyTotal),
                  onTap: () => openOperation(context, OpType.dealerPayment),
                ),
                _Tile(
                  color: AppColors.payment,
                  icon: Icons.storefront_outlined,
                  title: 'Магазины',
                  subtitle: '${store.shops.length} · долги и оплаты',
                  onTap: () => open(context, const ShopsScreen()),
                ),
                _Tile(
                  color: AppColors.muted,
                  icon: Icons.history,
                  title: 'История',
                  subtitle: 'Все операции',
                  onTap: () => open(context, const OperationsScreen()),
                ),
              ],
            ),
            SectionTitle(
              'Операции за сегодня',
              trailing: todayOps.isEmpty
                  ? null
                  : TextButton(
                      onPressed: () => open(context, const OperationsScreen()), child: const Text('Все')),
            ),
            Card(
              child: todayOps.isEmpty
                  ? const EmptyState(icon: Icons.receipt_long_outlined, text: 'Сегодня операций ещё нет.\nНажмите «+»')
                  : Column(
                      children: [
                        for (final op in todayOps.take(8))
                          OperationTile(op, onTap: () => showOperationDetails(context, op)),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}

class _FirstSyncHint extends StatelessWidget {
  const _FirstSyncHint();

  @override
  Widget build(BuildContext context) {
    final sync = context.watch<SyncService>();
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Panel(
        child: Row(
          children: [
            const Icon(Icons.cloud_download_outlined, color: AppColors.primary),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                sync.isBusy
                    ? 'Загружаем товары, магазины и остатки…'
                    : 'Нужна первая синхронизация: подключитесь к серверу, чтобы загрузить товары и магазины.',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _StatCard extends StatelessWidget {
  const _StatCard({required this.type, required this.total, required this.onTap});
  final OpType type;
  final DayTotal total;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = AppColors.of(type);
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(12, 12, 12, 14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              TypeBadge(color: color, icon: AppColors.icon(type), size: 34),
              const SizedBox(height: 10),
              Text(type.label, style: const TextStyle(color: AppColors.muted, fontSize: 12.5)),
              const SizedBox(height: 2),
              FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: Text(money(total.sum, withCurrency: false),
                    style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
              ),
              Text('${total.count} шт. · $currency', style: const TextStyle(color: AppColors.muted, fontSize: 11.5)),
            ],
          ),
        ),
      ),
    );
  }
}

class _MoneyStrip extends StatelessWidget {
  const _MoneyStrip({required this.store, required this.onTap});
  final DataStore store;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          child: Row(
            children: [
              const Icon(Icons.wallet_outlined, color: AppColors.muted, size: 20),
              const SizedBox(width: 10),
              const Text('У меня', style: TextStyle(color: AppColors.muted)),
              const SizedBox(width: 12),
              Expanded(
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  alignment: Alignment.centerRight,
                  child: Row(
                    children: [
                      for (final m in PayMethod.values) ...[
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.end,
                          children: [
                            Text(m.label, style: const TextStyle(color: AppColors.muted, fontSize: 11)),
                            Text(money(store.money(m), withCurrency: false),
                                style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                          ],
                        ),
                        if (m != PayMethod.bank) const SizedBox(width: 14),
                      ],
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Tile extends StatelessWidget {
  const _Tile({
    required this.color,
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });
  final Color color;
  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              TypeBadge(color: color, icon: icon, size: 36),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14.5)),
                  Text(subtitle,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(color: AppColors.muted, fontSize: 12)),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _BigAction extends StatelessWidget {
  const _BigAction({required this.type, required this.hint, required this.onTap});
  final OpType type;
  final String hint;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final color = AppColors.of(type);
    return Material(
      color: color.withValues(alpha: 0.07),
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              TypeBadge(color: color, icon: AppColors.icon(type), size: 46),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(type.label, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
                    Text(hint, style: const TextStyle(color: AppColors.muted)),
                  ],
                ),
              ),
              Icon(Icons.chevron_right, color: color),
            ],
          ),
        ),
      ),
    );
  }
}
