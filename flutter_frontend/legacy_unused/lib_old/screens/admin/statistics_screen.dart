import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class StatisticsScreen extends StatefulWidget {
  const StatisticsScreen({Key? key}) : super(key: key);

  @override
  State<StatisticsScreen> createState() => _StatisticsScreenState();
}

class _StatisticsScreenState extends State<StatisticsScreen> {
  Map<String, dynamic>? _stats;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadStats();
  }

  Future<void> _loadStats() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final stats = await apiService.getAdminStats();
      setState(() {
        _stats = stats;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Ошибка загрузки статистики: $e')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _stats == null
              ? const Center(child: Text('Нет данных'))
              : RefreshIndicator(
                  onRefresh: _loadStats,
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'Общая статистика',
                          style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 16),
                        _buildStatCard('Дилеры', _stats!['total_dealers']?.toString() ?? '0', Icons.business),
                        _buildStatCard('Реализаторы', _stats!['total_salespeople']?.toString() ?? '0', Icons.people),
                        _buildStatCard('Магазины', _stats!['total_shops']?.toString() ?? '0', Icons.store),
                        _buildStatCard('Склады', _stats!['total_warehouses']?.toString() ?? '0', Icons.warehouse),
                        _buildStatCard('Машины', _stats!['total_vehicles']?.toString() ?? '0', Icons.local_shipping),
                        _buildStatCard('Продукты', _stats!['total_products']?.toString() ?? '0', Icons.inventory_2),
                        _buildStatCard('Поставки', _stats!['total_deliveries']?.toString() ?? '0', Icons.delivery_dining),
                        _buildStatCard('Платежи', _stats!['total_payments']?.toString() ?? '0', Icons.payments),
                      ],
                    ),
                  ),
                ),
    );
  }

  Widget _buildStatCard(String title, String value, IconData icon) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: Icon(icon, size: 40, color: Colors.blue),
        title: Text(title, style: const TextStyle(fontSize: 16)),
        trailing: Text(
          value,
          style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
        ),
      ),
    );
  }
}
