import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/models.dart';
import '../services/data_store.dart';
import 'format.dart';
import 'theme.dart';
import 'widgets/common.dart';

void showOperationDetails(BuildContext context, Operation op) {
  showModalBottomSheet(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    builder: (_) => _OperationDetails(op),
  );
}

class _OperationDetails extends StatelessWidget {
  const _OperationDetails(this.op);
  final Operation op;

  @override
  Widget build(BuildContext context) {
    final color = AppColors.of(op.type);
    final i = op.info;
    final hasQty = op.type.isGoods;
    final discount = op.data['discount_percentage'];

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              TypeBadge(color: color, icon: AppColors.icon(op.type), size: 44),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(op.type.label, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                    Text(dateTimeText(op.createdAt), style: const TextStyle(color: AppColors.muted)),
                  ],
                ),
              ),
              if (!op.type.isEntity)
                Text(money(op.total), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800)),
            ],
          ),
          const SizedBox(height: 16),
          Panel(
            child: Column(
              children: [
                if (i['shop_name'] != null) InfoLine('Магазин', '${i['shop_name']}'),
                if (i['product_name'] != null) InfoLine('Товар', '${i['product_name']}'),
                if (i['warehouse_name'] != null) InfoLine('Склад', '${i['warehouse_name']}'),
                if (hasQty) InfoLine('Количество', qtyText(op.qty)),
                if (discount != null && discount.toString() != '0' && discount.toString() != '0.00')
                  InfoLine('Скидка', '$discount %'),
                if (op.type == OpType.shopPayment || op.type == OpType.dealerPayment)
                  InfoLine('Способ', '${i['method'] ?? op.method.label}'),
                if ((op.data['description'] ?? '').toString().isNotEmpty)
                  InfoLine('Описание', '${op.data['description']}'),
                InfoLine('Статус', op.status.label),
                if (op.serverId != null) InfoLine('Номер на сервере', '#${op.serverId}'),
                if (op.origin == 'server') const InfoLine('Создано', 'на компьютере'),
              ],
            ),
          ),
          if (op.error != null && op.status != OpStatus.synced) ...[
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppColors.danger.withValues(alpha: 0.08),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Text(op.error!, style: const TextStyle(color: AppColors.danger)),
            ),
          ],
          if (!op.isSent) ...[
            const SizedBox(height: 16),
            OutlinedButton.icon(
              style: OutlinedButton.styleFrom(foregroundColor: AppColors.danger),
              icon: const Icon(Icons.delete_outline),
              label: const Text('Удалить операцию'),
              onPressed: () async {
                final ok = await showDialog<bool>(
                  context: context,
                  builder: (c) => AlertDialog(
                    title: const Text('Удалить операцию?'),
                    content: const Text('Она ещё не отправлена на сервер и будет удалена только с телефона.'),
                    actions: [
                      TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Отмена')),
                      TextButton(onPressed: () => Navigator.pop(c, true), child: const Text('Удалить')),
                    ],
                  ),
                );
                if (ok == true && context.mounted) {
                  await context.read<DataStore>().deleteOperation(op);
                  if (context.mounted) Navigator.pop(context);
                }
              },
            ),
          ],
        ],
      ),
    );
  }
}
