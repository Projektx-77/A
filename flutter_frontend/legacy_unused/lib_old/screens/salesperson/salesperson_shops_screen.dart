import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../services/offline_api_service.dart';

class SalespersonShopsScreen extends StatefulWidget {
  const SalespersonShopsScreen({Key? key}) : super(key: key);

  @override
  State<SalespersonShopsScreen> createState() => _SalespersonShopsScreenState();
}

class _SalespersonShopsScreenState extends State<SalespersonShopsScreen> {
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
        title: const Text('Магазины'),
      ),
      body: Consumer<OfflineApiService>(
        builder: (context, apiService, child) {
          final shops = apiService.localShops;
          
          if (shops.isEmpty) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    Icons.store_rounded,
                    size: 64,
                    color: AppTheme.textSecondary.withOpacity(0.5),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Нет магазинов',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          color: AppTheme.textSecondary,
                        ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Синхронизируйтесь с дилером для получения списка магазинов',
                    style: Theme.of(context).textTheme.bodySmall,
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            );
          }

          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: shops.length,
            itemBuilder: (context, index) {
              final shop = shops[index];
              return Card(
                margin: const EdgeInsets.only(bottom: 12),
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: AppTheme.primaryColor.withOpacity(0.1),
                    child: Icon(
                      Icons.store_rounded,
                      color: AppTheme.primaryColor,
                    ),
                  ),
                  title: Text(
                    shop['name'] ?? 'Без названия',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  subtitle: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (shop['address'] != null) Text(shop['address']!),
                      if (shop['phone'] != null) Text(shop['phone']!),
                    ],
                  ),
                  trailing: shop['sync_status'] == 'pending'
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
