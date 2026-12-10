import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../services/offline_api_service.dart';

class SalespersonWarehouseScreen extends StatefulWidget {
  const SalespersonWarehouseScreen({Key? key}) : super(key: key);

  @override
  State<SalespersonWarehouseScreen> createState() => _SalespersonWarehouseScreenState();
}

class _SalespersonWarehouseScreenState extends State<SalespersonWarehouseScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final apiService = Provider.of<OfflineApiService>(context, listen: false);
      apiService.loadLocalData();
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Склад'),
      ),
      body: Consumer<OfflineApiService>(
        builder: (context, apiService, child) {
          final warehouseItems = apiService.localWarehouseItems;
          
          if (warehouseItems.isEmpty) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    Icons.warehouse_rounded,
                    size: 64,
                    color: AppTheme.textSecondary.withOpacity(0.5),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Склад пуст',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          color: AppTheme.textSecondary,
                        ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Синхронизируйтесь с дилером для получения данных о складе',
                    style: Theme.of(context).textTheme.bodySmall,
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            );
          }

          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: warehouseItems.length,
            itemBuilder: (context, index) {
              final item = warehouseItems[index];
              return Card(
                margin: const EdgeInsets.only(bottom: 12),
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: AppTheme.textSecondary.withOpacity(0.1),
                    child: Icon(
                      Icons.inventory_2_rounded,
                      color: AppTheme.textSecondary,
                    ),
                  ),
                  title: Text(
                    item['product_name'] ?? 'Товар',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  subtitle: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('Остаток: ${(item['quantity'] as num?)?.toStringAsFixed(2) ?? '0.00'} ${item['unit'] ?? ''}'),
                      if (item['warehouse_name'] != null) Text('Склад: ${item['warehouse_name']}'),
                    ],
                  ),
                  trailing: item['sync_status'] == 'pending'
                      ? Icon(Icons.pending_rounded, color: AppTheme.warningColor, size: 20)
                      : null,
                ),
              );
            },
          );
        },
      ),
    );
  }
}
