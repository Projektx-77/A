import 'package:flutter/material.dart';
import '../../../core/theme/app_theme.dart';

/// Trading section with warehouse operations
class SalespersonTradingScreen extends StatelessWidget {
  const SalespersonTradingScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Торговля'),
        automaticallyImplyLeading: false,
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _buildSectionTitle('Складские операции'),
          const SizedBox(height: 12),
          _buildTradingCard(
            context,
            icon: Icons.warehouse_rounded,
            title: 'Получить товар на машину',
            subtitle: 'Загрузка товара со склада в автомобиль',
            color: AppTheme.warehouseColor,
            onTap: () {},
          ),
          const SizedBox(height: 12),
          _buildTradingCard(
            context,
            icon: Icons.local_shipping_rounded,
            title: 'Доставка в машину',
            subtitle: 'Распределение товара по магазинам',
            color: AppTheme.deliveryColor,
            onTap: () {},
          ),
          const SizedBox(height: 12),
          _buildTradingCard(
            context,
            icon: Icons.assignment_return_rounded,
            title: 'Возврат на склад',
            subtitle: 'Возврат непроданного товара',
            color: AppTheme.returnColor,
            onTap: () {},
          ),
          const SizedBox(height: 12),
          _buildTradingCard(
            context,
            icon: Icons.account_balance_wallet_rounded,
            title: 'Передать деньги дилеру',
            subtitle: 'Финансовые операции',
            color: AppTheme.paymentColor,
            onTap: () {},
          ),
        ],
      ),
    );
  }

  Widget _buildSectionTitle(String title) {
    return Text(
      title,
      style: const TextStyle(
        fontSize: 18,
        fontWeight: FontWeight.bold,
      ),
    );
  }

  Widget _buildTradingCard(
    BuildContext context, {
    required IconData icon,
    required String title,
    required String subtitle,
    required Color color,
    required VoidCallback onTap,
  }) {
    return Card(
      child: ListTile(
        leading: Container(
          width: 48,
          height: 48,
          decoration: BoxDecoration(
            color: color.withOpacity(0.1),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Icon(icon, color: color),
        ),
        title: Text(
          title,
          style: const TextStyle(fontWeight: FontWeight.w600),
        ),
        subtitle: Text(subtitle),
        trailing: const Icon(Icons.chevron_right),
        onTap: onTap,
      ),
    );
  }
}
