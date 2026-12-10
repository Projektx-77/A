import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/server_config.dart';
import '../services/auth_service.dart';
import '../services/sync_service.dart';
import 'widgets/common.dart';

/// Повторный вход, когда токен истёк. Данные на телефоне не удаляются.
Future<void> showReloginDialog(BuildContext context) async {
  final auth = context.read<AuthService>();
  final sync = context.read<SyncService>();
  final ctrl = TextEditingController();
  final password = await showDialog<String>(
    context: context,
    builder: (c) => AlertDialog(
      title: const Text('Войти снова'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Пользователь: ${auth.username}'),
          const SizedBox(height: 12),
          TextField(
            controller: ctrl,
            obscureText: true,
            autofocus: true,
            decoration: const InputDecoration(labelText: 'Пароль'),
          ),
        ],
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(c), child: const Text('Отмена')),
        FilledButton(
          style: FilledButton.styleFrom(minimumSize: const Size(100, 44)),
          onPressed: () => Navigator.pop(c, ctrl.text),
          child: const Text('Войти'),
        ),
      ],
    ),
  );
  if (password == null || password.isEmpty) return;

  final url = await ServerConfig.instance.findReachable(fresh: true);
  if (!context.mounted) return;
  if (url == null) {
    showMessage(context, 'Сервер недоступен. Попробуйте, когда будет связь', error: true);
    return;
  }
  final err = await auth.relogin(url, password);
  if (!context.mounted) return;
  if (err != null) {
    showMessage(context, err, error: true);
    return;
  }
  showMessage(context, 'Вход выполнен, отправляем данные');
  sync.syncNow(fresh: true);
}
