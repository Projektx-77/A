import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../../core/theme/app_theme.dart';
import '../../../services/offline_api_service.dart';

/// Shop Balances Screen - shows debt/overpayment for each shop
class SalespersonShopBalancesScreen extends StatefulWidget {
  const SalespersonShopBalancesScreen({Key? key}) : super(key: key);

  @override
  State<SalespersonShopBalancesScreen> createState() => _SalespersonShopBalancesScreenState();
}

class _SalespersonShopBalancesScreenState extends State<SalespersonShopBalancesScreen> {
  String _searchQuery = '';
  String _filterType = 'all'; // all, debt, overpayment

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
      appBar: AppBar(title: const Text('Остатки магазинов')),
      body: Column(children: [
        _buildSearchAndFilter(),
        Expanded(
          child: Consumer<OfflineApiService>(
            builder: (context, apiService, child) {
              var balances = apiService.shopBalances.where((b) {
                if (_searchQuery.isNotEmpty) {
                  final name = (b['shop_name'] ?? b['name'] ?? '').toString().toLowerCase();
                  if (!name.contains(_searchQuery.toLowerCase())) return false;
                }
                if (_filterType == 'debt') {
                  final balance = (b['balance'] ?? 0).toDouble();
                  return balance < 0;
                }
                if (_filterType == 'overpayment') {
                  final balance = (b['balance'] ?? 0).toDouble();
                  return balance > 0;
                }
                return true;
              }).toList();

              if (balances.isEmpty) {
                return const Center(child: Text('Нет данных', style: TextStyle(color: AppTheme.lightTextSecondary)));
              }

              return ListView.builder(
                padding: const EdgeInsets.all(16),
                itemCount: balances.length,
                itemBuilder: (context, index) => _buildShopBalanceItem(balances[index]),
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
          decoration: InputDecoration(hintText: 'Поиск магазина...', prefixIcon: const Icon(Icons.search_rounded), border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)), contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12)),
          onChanged: (value) => setState(() => _searchQuery = value),
        ),
        const SizedBox(height: 12),
        Row(children: [
          _buildFilterChip('Все', 'all'),
          const SizedBox(width: 8),
          _buildFilterChip('Долг', 'debt'),
          const SizedBox(width: 8),
          _buildFilterChip('Переплата', 'overpayment'),
        ]),
      ]),
    );
  }

  Widget _buildFilterChip(String label, String value) {
    return FilterChip(label: Text(label), selected: _filterType == value, onSelected: (selected) => setState(() => _filterType = value), selectedColor: AppTheme.primaryColor.withOpacity(0.2), checkmarkColor: AppTheme.primaryColor);
  }

  Widget _buildShopBalanceItem(Map<String, dynamic> balance) {
    final name = balance['shop_name'] ?? balance['name'] ?? 'Магазин';
    final address = balance['address'] ?? '';
    final balanceValue = (balance['balance'] ?? 0).toDouble();
    final isDebt = balanceValue < 0;

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: Container(width: 48, height: 48, decoration: BoxDecoration(color: (isDebt ? AppTheme.errorColor : AppTheme.successColor).withOpacity(0.1), borderRadius: BorderRadius.circular(12)), child: Icon(isDebt ? Icons.arrow_downward_rounded : Icons.arrow_upward_rounded, color: isDebt ? AppTheme.errorColor : AppTheme.successColor)),
        title: Text(name, style: const TextStyle(fontWeight: FontWeight.w600)),
        subtitle: Text(address),
        trailing: Column(mainAxisAlignment: MainAxisAlignment.center, crossAxisAlignment: CrossAxisAlignment.end, children: [
          Text('${balanceValue.abs().toStringAsFixed(0)} сум', style: TextStyle(fontWeight: FontWeight.bold, color: isDebt ? AppTheme.errorColor : AppTheme.successColor)),
          Text(isDebt ? 'Долг' : 'Переплата', style: TextStyle(fontSize: 10, color: AppTheme.lightTextSecondary)),
        ]),
      ),
    );
  }
}
