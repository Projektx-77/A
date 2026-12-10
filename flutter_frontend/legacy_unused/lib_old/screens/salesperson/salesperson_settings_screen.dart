import 'package:flutter/material.dart';
import '../../../core/theme/app_theme.dart';

/// Settings screen
class SalespersonSettingsScreen extends StatelessWidget {
  const SalespersonSettingsScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Настройки'),
        automaticallyImplyLeading: false,
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _buildSettingsSection('Общие', [
            _buildSettingsTile(
              icon: Icons.dark_mode_rounded,
              title: 'Тёмная тема',
              subtitle: 'Автоматически по системным настройкам',
              trailing: Switch(
                value: false,
                onChanged: (value) {},
              ),
            ),
            _buildSettingsTile(
              icon: Icons.language_rounded,
              title: 'Язык',
              subtitle: 'Русский',
              onTap: () {},
            ),
          ]),
          const SizedBox(height: 16),
          _buildSettingsSection('Синхронизация', [
            _buildSettingsTile(
              icon: Icons.sync_rounded,
              title: 'Синхронизировать сейчас',
              subtitle: 'Отправить все ожидающие данные',
              onTap: () {},
            ),
            _buildSettingsTile(
              icon: Icons.cloud_off_rounded,
              title: 'Очистить локальные данные',
              subtitle: 'Удалить все сохранённые данные',
              onTap: () {},
            ),
          ]),
          const SizedBox(height: 16),
          _buildSettingsSection('О приложении', [
            _buildSettingsTile(
              icon: Icons.info_rounded,
              title: 'Версия',
              subtitle: '1.0.0',
            ),
          ]),
        ],
      ),
    );
  }

  Widget _buildSettingsSection(String title, List<Widget> children) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.only(left: 16, bottom: 8),
          child: Text(
            title,
            style: const TextStyle(
              fontSize: 14,
              fontWeight: FontWeight.w600,
              color: AppTheme.lightTextSecondary,
            ),
          ),
        ),
        Card(
          child: Column(children: children),
        ),
      ],
    );
  }

  Widget _buildSettingsTile({
    required IconData icon,
    required String title,
    String? subtitle,
    Widget? trailing,
    VoidCallback? onTap,
  }) {
    return ListTile(
      leading: Icon(icon, color: AppTheme.primaryColor),
      title: Text(title),
      subtitle: subtitle != null ? Text(subtitle) : null,
      trailing: trailing ?? const Icon(Icons.chevron_right),
      onTap: onTap,
    );
  }
}
