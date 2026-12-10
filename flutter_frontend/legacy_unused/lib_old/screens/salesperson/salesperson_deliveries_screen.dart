import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../services/offline_api_service.dart';
import '../../services/bluetooth_printer_service.dart';
import '../../services/receipt_service.dart';

class SalespersonDeliveriesScreen extends StatefulWidget {
  const SalespersonDeliveriesScreen({Key? key}) : super(key: key);

  @override
  State<SalespersonDeliveriesScreen> createState() => _SalespersonDeliveriesScreenState();
}

class _SalespersonDeliveriesScreenState extends State<SalespersonDeliveriesScreen> {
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
        title: const Text('Доставки'),
      ),
      body: Consumer<OfflineApiService>(
        builder: (context, apiService, child) {
          final deliveries = apiService.localDeliveries;
          
          if (deliveries.isEmpty) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(32),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Container(
                      width: 80,
                      height: 80,
                      decoration: BoxDecoration(
                        color: AppTheme.accentColor.withOpacity(0.1),
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Icon(
                        Icons.local_shipping_rounded,
                        size: 40,
                        color: AppTheme.accentColor.withOpacity(0.5),
                      ),
                    ),
                    const SizedBox(height: 24),
                    Text(
                      'Нет доставок',
                      style: Theme.of(context).textTheme.titleLarge?.copyWith(
                            color: AppTheme.textPrimary,
                            fontWeight: FontWeight.w600,
                          ),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Создайте новую доставку или синхронизируйтесь с дилером',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                            color: AppTheme.textSecondary,
                          ),
                      textAlign: TextAlign.center,
                    ),
                  ],
                ),
              ),
            );
          }

          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: deliveries.length,
            itemBuilder: (context, index) {
              final delivery = deliveries[index];
              return Container(
                margin: const EdgeInsets.only(bottom: 12),
                decoration: BoxDecoration(
                  color: AppTheme.surfaceColor,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(
                    color: AppTheme.dividerColor,
                    width: 1,
                  ),
                ),
                child: ListTile(
                  contentPadding: const EdgeInsets.all(16),
                  leading: Container(
                    width: 48,
                    height: 48,
                    decoration: BoxDecoration(
                      color: AppTheme.accentColor.withOpacity(0.1),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Icon(
                      Icons.local_shipping_rounded,
                      color: AppTheme.accentColor,
                      size: 24,
                    ),
                  ),
                  title: Text(
                    delivery['shop_name'] ?? 'Магазин',
                    style: const TextStyle(
                      fontWeight: FontWeight.w600,
                      fontSize: 15,
                    ),
                  ),
                  subtitle: Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Товаров: ${delivery['items_count'] ?? 0}',
                          style: const TextStyle(fontSize: 13),
                        ),
                        if (delivery['driver_name'] != null)
                          Text(
                            'Водитель: ${delivery['driver_name']}',
                            style: const TextStyle(fontSize: 13),
                          ),
                      ],
                    ),
                  ),
                  trailing: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (delivery['sync_status'] == 'pending')
                        Container(
                          padding: const EdgeInsets.all(4),
                          decoration: BoxDecoration(
                            color: AppTheme.warningColor.withOpacity(0.1),
                            borderRadius: BorderRadius.circular(8),
                          ),
                          child: Icon(
                            Icons.pending_rounded,
                            color: AppTheme.warningColor,
                            size: 16,
                          ),
                        ),
                      const SizedBox(width: 8),
                      IconButton(
                        icon: const Icon(Icons.print_rounded),
                        onPressed: () => _printReceipt(context, delivery),
                        style: IconButton.styleFrom(
                          foregroundColor: AppTheme.textSecondary,
                          tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          );
        },
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () {
          // TODO: Create new delivery
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Создание доставки - в разработке')),
          );
        },
        child: const Icon(Icons.add_rounded),
      ),
    );
  }

  Future<void> _printReceipt(BuildContext context, Map<String, dynamic> delivery) async {
    final printerService = Provider.of<BluetoothPrinterService>(context, listen: false);
    
    if (!printerService.isConnected) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Принтер не подключен. Подключите принтер в настройках.'),
          backgroundColor: AppTheme.warningColor,
          behavior: SnackBarBehavior.floating,
        ),
      );
      return;
    }

    try {
      final receiptService = ReceiptService(printerService);
      await receiptService.printDeliveryReceipt(delivery);
      
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Чек напечатан'),
            backgroundColor: AppTheme.successColor,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ошибка печати: $e'),
            backgroundColor: AppTheme.errorColor,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    }
  }
}
