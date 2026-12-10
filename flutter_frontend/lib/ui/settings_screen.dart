import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/server_config.dart';
import '../services/auth_service.dart';
import '../services/data_store.dart';
import '../services/sync_service.dart';
import 'server_fields.dart';
import 'theme.dart';
import 'widgets/common.dart';

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  final _internet = TextEditingController(text: ServerConfig.instance.internetUrl ?? '');
  final _local = TextEditingController(text: ServerConfig.instance.localUrl ?? '');
  final _internetKey = GlobalKey<ServerUrlFieldState>();
  final _localKey = GlobalKey<ServerUrlFieldState>();
  bool _saving = false;

  @override
  void dispose() {
    _internet.dispose();
    _local.dispose();
    super.dispose();
  }

  Future<void> _saveServers() async {
    if (_internet.text.trim().isEmpty && _local.text.trim().isEmpty) {
      showMessage(context, 'Укажите хотя бы один адрес', error: true);
      return;
    }
    setState(() => _saving = true);
    final errors = <String>[];

    // Пустое поле — адрес удаляется. Непустое сохраняется, только если сервер
    // ответил; иначе остаётся прежний (keepCurrent) — недоступный сейчас
    // центральный сервер не должен стирать уже сохранённый адрес.
    Future<String?> value(GlobalKey<ServerUrlFieldState> key, TextEditingController c, String title) async {
      if (c.text.trim().isEmpty) return null;
      final r = await key.currentState!.check();
      if (r != null && r.ok) return r.url;
      errors.add('$title: ${r?.message}');
      return ServerConfig.keepCurrent;
    }

    final internet = await value(_internetKey, _internet, 'Центральный сервер');
    final local = await value(_localKey, _local, 'Компьютер дилера');
    if (!mounted) return;
    setState(() => _saving = false);

    if (internet == ServerConfig.keepCurrent && local == ServerConfig.keepCurrent) {
      showMessage(context, errors.join('\n'), error: true);
      return;
    }
    await ServerConfig.instance.save(internet: internet, local: local);
    if (!mounted) return;
    showMessage(
      context,
      errors.isEmpty
          ? 'Адреса сохранены'
          : 'Сохранены только проверенные адреса, остальные остались прежними.\n${errors.join('\n')}',
      error: errors.isNotEmpty,
    );
    context.read<SyncService>().syncNow(fresh: true);
  }

  Future<void> _logout() async {
    final store = context.read<DataStore>();
    final unsent = store.unsentCount;
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Выйти из аккаунта?'),
        content: Text(unsent > 0
            ? 'На телефоне $unsent неотправленных операций. После выхода они будут УДАЛЕНЫ. '
                'Сначала синхронизируйте данные.'
            : 'Данные на телефоне будут удалены. На сервере всё сохранено.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Отмена')),
          TextButton(
            onPressed: () => Navigator.pop(c, true),
            child: Text(unsent > 0 ? 'Всё равно выйти' : 'Выйти',
                style: TextStyle(color: unsent > 0 ? AppColors.danger : null)),
          ),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    context.read<SyncService>().stop();
    await store.clear();
    if (!mounted) return;
    await context.read<AuthService>().logout();
    if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthService>();
    final store = context.watch<DataStore>();
    final me = store.me;

    return Scaffold(
      appBar: AppBar(title: const Text('Настройки')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
        children: [
          Panel(
            child: Column(children: [
              InfoLine('Пользователь', auth.username, bold: true),
              if (me != null) ...[
                InfoLine('Торговый', me.name),
                if (me.dealerName.isNotEmpty) InfoLine('Дилер', me.dealerName),
                InfoLine('Водитель', me.driverName.isEmpty ? 'не назначен' : me.driverName,
                    valueColor: me.driverName.isEmpty ? AppColors.danger : null),
                if (me.vehiclePlate.isNotEmpty) InfoLine('Машина', me.vehiclePlate),
              ],
            ]),
          ),
          const SectionTitle('Сервер'),
          const Text(
            'Компьютер дилера — в одной Wi-Fi сети: данные сразу попадают в панель дилера, '
            'даже без интернета. Центральный сервер — через мобильный интернет, когда вы не у дилера. '
            'Приложение само выберет доступный.',
            style: TextStyle(color: AppColors.muted, fontSize: 13),
          ),
          const SizedBox(height: 12),
          ServerUrlField(
            key: _localKey,
            controller: _local,
            label: 'Компьютер дилера (Wi-Fi)',
            hint: '192.168.1.10:8000',
          ),
          const SizedBox(height: 12),
          ServerUrlField(
            key: _internetKey,
            controller: _internet,
            label: 'Центральный сервер (интернет)',
            hint: 'https://example.com',
          ),
          const SizedBox(height: 12),
          FilledButton(
            onPressed: _saving ? null : _saveServers,
            child: Text(_saving ? 'Проверка…' : 'Проверить и сохранить'),
          ),
          const SizedBox(height: 12),
          const Panel(
            child: Text(
              'Адрес компьютера дилера показан в панели дилера: Синхронизация → «Подключение телефонов» '
              '(и в окне run_dealer_node.bat). Телефон и компьютер должны быть в одной Wi-Fi сети. '
              'Если Windows спросит про брандмауэр — разрешите доступ.',
              style: TextStyle(color: AppColors.muted, fontSize: 13),
            ),
          ),
          const SizedBox(height: 28),
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(foregroundColor: AppColors.danger),
            onPressed: _logout,
            icon: const Icon(Icons.logout),
            label: const Text('Выйти'),
          ),
        ],
      ),
    );
  }
}
