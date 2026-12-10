import 'package:flutter/material.dart';

import '../../core/models.dart';
import '../format.dart';
import '../theme.dart';

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key, this.trailing});
  final String text;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(4, 20, 4, 10),
      child: Row(
        children: [
          Expanded(
            child: Text(text,
                style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700, color: AppColors.text)),
          ),
          if (trailing != null) trailing!,
        ],
      ),
    );
  }
}

/// Круглая «иконка в плашке» цвета операции.
class TypeBadge extends StatelessWidget {
  const TypeBadge({super.key, required this.color, required this.icon, this.size = 40});
  final Color color;
  final IconData icon;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(color: color.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(size / 3.2)),
      child: Icon(icon, color: color, size: size * 0.52),
    );
  }
}

class StatusChip extends StatelessWidget {
  const StatusChip(this.status, {super.key});
  final OpStatus status;

  @override
  Widget build(BuildContext context) {
    final (color, text, icon) = switch (status) {
      OpStatus.synced => (AppColors.success, 'Отправлено', Icons.cloud_done_outlined),
      OpStatus.pending => (AppColors.warning, 'Ожидает', Icons.schedule),
      OpStatus.error => (AppColors.warning, 'Повтор', Icons.sync_problem),
      OpStatus.rejected => (AppColors.danger, 'Ошибка', Icons.error_outline),
    };
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 13, color: color),
        const SizedBox(width: 3),
        Text(text, style: TextStyle(fontSize: 11.5, color: color, fontWeight: FontWeight.w600)),
      ],
    );
  }
}

String operationTitle(Operation o) {
  final i = o.info;
  return switch (o.type) {
    OpType.shopDelivery || OpType.shopReturn => '${i['shop_name'] ?? 'Магазин'} · ${i['product_name'] ?? ''}',
    OpType.shopPayment => '${i['shop_name'] ?? 'Магазин'}',
    OpType.vehicleDelivery || OpType.vehicleReturn => '${i['product_name'] ?? ''}',
    OpType.dealerPayment => 'Дилеру ${i['dealer_name'] ?? ''}'.trim(),
    OpType.shopSave => '${i['is_new'] == true ? 'Новый магазин' : 'Магазин'}: ${i['shop_name'] ?? ''}',
    OpType.shelfSave || OpType.shelfDelete => '${i['item_name'] ?? (o.type == OpType.shelfSave ? 'Полка' : 'Удаление полки')} · ${i['shop_name'] ?? ''}',
    OpType.fridgeSave || OpType.fridgeDelete => 'Холодильник${i['quantity'] != null ? ' · ${i['quantity']}' : ''} · ${i['shop_name'] ?? ''}',
  };
}

String operationSubtitle(Operation o) {
  final i = o.info;
  return switch (o.type) {
    OpType.shopDelivery || OpType.shopReturn => qtyText(o.qty),
    OpType.shopPayment || OpType.dealerPayment => '${i['method'] ?? o.method.label}',
    OpType.vehicleDelivery || OpType.vehicleReturn => '${qtyText(o.qty)} · ${i['warehouse_name'] ?? 'Склад'}',
    OpType.shopSave => 'Справочник',
    OpType.shelfSave || OpType.shelfDelete || OpType.fridgeSave || OpType.fridgeDelete => 'Оборудование магазина',
  };
}

class OperationTile extends StatelessWidget {
  const OperationTile(this.op, {super.key, this.onTap, this.showDate = false});
  final Operation op;
  final VoidCallback? onTap;
  final bool showDate;

  @override
  Widget build(BuildContext context) {
    final color = AppColors.of(op.type);
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Row(
          children: [
            TypeBadge(color: color, icon: AppColors.icon(op.type)),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(operationTitle(op),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14.5)),
                  const SizedBox(height: 3),
                  Text(
                    '${op.type.label} · ${showDate ? dateTimeText(op.createdAt) : timeText(op.createdAt)} · ${operationSubtitle(op)}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(color: AppColors.muted, fontSize: 12.5),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                if (!op.type.isEntity)
                  Text(money(op.total), style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14)),
                const SizedBox(height: 3),
                StatusChip(op.status),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class EmptyState extends StatelessWidget {
  const EmptyState({super.key, required this.icon, required this.text});
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 36, horizontal: 24),
      child: Column(
        children: [
          Icon(icon, size: 40, color: AppColors.muted.withValues(alpha: 0.5)),
          const SizedBox(height: 10),
          Text(text, textAlign: TextAlign.center, style: const TextStyle(color: AppColors.muted)),
        ],
      ),
    );
  }
}

/// Карточка-панель с белым фоном и тонкой рамкой.
class Panel extends StatelessWidget {
  const Panel({super.key, required this.child, this.padding = const EdgeInsets.all(16)});
  final Widget child;
  final EdgeInsets padding;

  @override
  Widget build(BuildContext context) => Card(child: Padding(padding: padding, child: child));
}

class InfoLine extends StatelessWidget {
  const InfoLine(this.label, this.value, {super.key, this.valueColor, this.bold = false});
  final String label;
  final String value;
  final Color? valueColor;
  final bool bold;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(child: Text(label, style: const TextStyle(color: AppColors.muted))),
          const SizedBox(width: 12),
          Flexible(
            child: Text(value,
                textAlign: TextAlign.right,
                style: TextStyle(
                    color: valueColor ?? AppColors.text, fontWeight: bold ? FontWeight.w700 : FontWeight.w500)),
          ),
        ],
      ),
    );
  }
}

void showMessage(BuildContext context, String text, {bool error = false}) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Text(text),
      backgroundColor: error ? AppColors.danger : AppColors.text,
      duration: Duration(seconds: error ? 5 : 3),
    ));
}
