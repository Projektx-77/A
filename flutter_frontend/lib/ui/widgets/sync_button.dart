import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../services/data_store.dart';
import '../../services/sync_service.dart';
import '../format.dart';
import '../operation_details.dart';
import '../relogin_dialog.dart';
import '../theme.dart';
import 'common.dart';

/// Кнопка в правом верхнем углу: показывает состояние синхронизации с сервером.
/// Зелёное облако — всё отправлено; число — ждёт отправки; крутится — идёт обмен.
class SyncButton extends StatelessWidget {
  const SyncButton({super.key});

  @override
  Widget build(BuildContext context) {
    final sync = context.watch<SyncService>();
    final store = context.watch<DataStore>();
    final pending = store.pendingCount;
    final rejected = store.rejected.length;

    final Color color;
    final IconData icon;
    if (rejected > 0 || sync.needsRelogin) {
      color = AppColors.danger;
      icon = Icons.cloud_off_outlined;
    } else if (pending > 0) {
      color = AppColors.warning;
      icon = Icons.cloud_upload_outlined;
    } else if (sync.serverReachable) {
      color = AppColors.success;
      icon = Icons.cloud_done_outlined;
    } else {
      color = AppColors.muted;
      icon = Icons.cloud_queue;
    }

    return Padding(
      padding: const EdgeInsets.only(right: 4),
      child: InkWell(
        borderRadius: BorderRadius.circular(22),
        onTap: () => showSyncSheet(context),
        child: Container(
          height: 40,
          padding: const EdgeInsets.symmetric(horizontal: 12),
          decoration: BoxDecoration(
            color: color.withValues(alpha: 0.1),
            borderRadius: BorderRadius.circular(22),
          ),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (sync.isBusy)
                SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: color))
              else
                Icon(icon, color: color, size: 20),
              if (pending + rejected > 0) ...[
                const SizedBox(width: 6),
                Text('${pending + rejected}', style: TextStyle(color: color, fontWeight: FontWeight.w700)),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

void showSyncSheet(BuildContext context) {
  showModalBottomSheet(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    builder: (_) => const _SyncSheet(),
  );
}

class _SyncSheet extends StatelessWidget {
  const _SyncSheet();

  @override
  Widget build(BuildContext context) {
    final sync = context.watch<SyncService>();
    final store = context.watch<DataStore>();
    final rejected = store.rejected;

    final phaseText = switch (sync.phase) {
      SyncPhase.checking => 'Поиск сервера…',
      SyncPhase.sending => 'Отправка операций…',
      SyncPhase.receiving => 'Получение данных…',
      SyncPhase.idle => null,
    };

    return ConstrainedBox(
      constraints: BoxConstraints(maxHeight: MediaQuery.of(context).size.height * 0.85),
      child: ListView(
        shrinkWrap: true,
        padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
        children: [
          const Text('Синхронизация', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
          const SizedBox(height: 4),
          const Text(
            'Операции сохраняются на телефоне и автоматически отправляются на сервер, '
            'когда есть интернет и сервер доступен.',
            style: TextStyle(color: AppColors.muted),
          ),
          const SizedBox(height: 16),
          Panel(
            child: Column(
              children: [
                InfoLine('Сеть телефона', sync.hasNetwork ? 'Есть' : 'Нет',
                    valueColor: sync.hasNetwork ? AppColors.success : AppColors.danger),
                InfoLine('Сервер', sync.serverReachable ? 'Доступен' : 'Недоступен',
                    valueColor: sync.serverReachable ? AppColors.success : AppColors.danger),
                if (sync.activeUrl != null) InfoLine('Адрес', sync.activeUrl!),
                InfoLine('Ждут отправки', '${store.pendingCount}',
                    valueColor: store.pendingCount > 0 ? AppColors.warning : null, bold: true),
                InfoLine('Последний обмен', sync.lastSuccess == null ? '—' : timeText(sync.lastSuccess!.toUtc())),
                if (phaseText != null) InfoLine('Сейчас', phaseText, valueColor: AppColors.primary),
              ],
            ),
          ),
          if (sync.lastError != null && !sync.isBusy) ...[
            const SizedBox(height: 12),
            _Notice(text: sync.lastError!, color: sync.needsRelogin ? AppColors.danger : AppColors.warning),
          ],
          if (sync.needsRelogin) ...[
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: () => showReloginDialog(context),
              icon: const Icon(Icons.login),
              label: const Text('Войти снова'),
            ),
          ],
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: sync.isBusy ? null : () => sync.syncNow(fresh: true),
            icon: sync.isBusy
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.sync),
            label: Text(sync.isBusy ? 'Синхронизация…' : 'Синхронизировать сейчас'),
          ),
          if (rejected.isNotEmpty) ...[
            const SectionTitle('Отклонено сервером'),
            const Text(
              'Эти операции сервер не принял. Откройте, чтобы увидеть причину, и удалите или создайте заново.',
              style: TextStyle(color: AppColors.muted, fontSize: 13),
            ),
            const SizedBox(height: 8),
            Card(
              child: Column(
                children: [
                  for (final op in rejected)
                    OperationTile(op, showDate: true, onTap: () => showOperationDetails(context, op)),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _Notice extends StatelessWidget {
  const _Notice({required this.text, required this.color});
  final String text;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: color.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(12)),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline, color: color, size: 20),
          const SizedBox(width: 10),
          Expanded(child: Text(text, style: TextStyle(color: color))),
        ],
      ),
    );
  }
}
