import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class DealerStatisticsScreen extends StatefulWidget {
  const DealerStatisticsScreen({Key? key}) : super(key: key);

  @override
  State<DealerStatisticsScreen> createState() => _DealerStatisticsScreenState();
}

class _DealerStatisticsScreenState extends State<DealerStatisticsScreen> {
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
      final stats = await apiService.getDealerStats();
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
                          'Статистика дилера',
                          style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 16),
                        _buildStatCard('Реализаторы', _stats!['salespeople_count']?.toString() ?? '0', Icons.people),
                        _buildStatCard('Магазины', _stats!['shops_count']?.toString() ?? '0', Icons.store),
                        _buildStatCard('Склады', _stats!['warehouses_count']?.toString() ?? '0', Icons.warehouse),
                        _buildStatCard('Машины', _stats!['vehicles_count']?.toString() ?? '0', Icons.local_shipping),
                        _buildStatCard('Наличные', '${_stats!['cash_amount'] ?? 0} руб', Icons.money),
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
        leading: Icon(icon, size: 40, color: Colors.green),
        title: Text(title, style: const TextStyle(fontSize: 16)),
        trailing: Text(
          value,
          style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
        ),
      ),
    );
  }
}
