import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../../core/theme/app_theme.dart';
import '../../../services/offline_api_service.dart';

/// Vehicle Stock Screen - shows products in the vehicle
class SalespersonVehicleStockScreen extends StatefulWidget {
  const SalespersonVehicleStockScreen({Key? key}) : super(key: key);

  @override
  State<SalespersonVehicleStockScreen> createState() => _SalespersonVehicleStockScreenState();
}

class _SalespersonVehicleStockScreenState extends State<SalespersonVehicleStockScreen> {
  String _searchQuery = '';
  String _filterType = 'all';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final apiService = Provider.of<OfflineApiService>(context, listen: false);
      apiService.fetchDataFromServer();
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Остаток в машине')),
      body: Column(children: [
        _buildSearchAndFilter(),
        Expanded(
          child: Consumer<OfflineApiService>(
            builder: (context, apiService, child) {
              final products = apiService.vehicleProducts.where((p) {
                if (_searchQuery.isNotEmpty) {
                  final name = (p['product_name'] ?? p['name'] ?? '').toString().toLowerCase();
                  if (!name.contains(_searchQuery.toLowerCase())) return false;
                }
                return true;
              }).toList();

              if (products.isEmpty) {
                return const Center(child: Text('Нет данных', style: TextStyle(color: AppTheme.lightTextSecondary)));
              }

              return ListView.builder(
                padding: const EdgeInsets.all(16),
                itemCount: products.length,
                itemBuilder: (context, index) => _buildStockItem(products[index]),
              );
            },
          ),
        ),
      ]),
    );
  }

  Widget _buildSearchAndFilter() {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: AppTheme.lightSurface, border: Border(bottom: BorderSide(color: AppTheme.lightDivider))),
      child: Column(children: [
        TextField(
          decoration: InputDecoration(hintText: 'Поиск товара...', prefixIcon: const Icon(Icons.search_rounded), border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)), contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12)),
          onChanged: (value) => setState(() => _searchQuery = value),
        ),
        const SizedBox(height: 12),
        Row(children: [
          _buildFilterChip('Все', 'all'),
          const SizedBox(width: 8),
          _buildFilterChip('Мало', 'low'),
          const SizedBox(width: 8),
          _buildFilterChip('Нет', 'out'),
        ]),
      ]),
    );
  }

  Widget _buildFilterChip(String label, String value) {
    return FilterChip(label: Text(label), selected: _filterType == value, onSelected: (selected) => setState(() => _filterType = value), selectedColor: AppTheme.primaryColor.withOpacity(0.2), checkmarkColor: AppTheme.primaryColor);
  }

  Widget _buildStockItem(Map<String, dynamic> product) {
    final name = product['product_name'] ?? product['name'] ?? 'Товар';
    final units = product['units'] ?? product['units_count'] ?? 0;
    final kg = product['kg'] ?? product['kg_count'] ?? 0.0;
    final boxes = product['box_count'] ?? 0;

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: Container(width: 48, height: 48, decoration: BoxDecoration(color: AppTheme.primaryColor.withOpacity(0.1), borderRadius: BorderRadius.circular(12)), child: const Icon(Icons.inventory_2_rounded, color: AppTheme.primaryColor)),
        title: Text(name, style: const TextStyle(fontWeight: FontWeight.w600)),
        subtitle: Text('$units шт | ${kg}кг | $boxes кор'),
        trailing: const Icon(Icons.chevron_right),
      ),
    );
  }
}
