import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../services/offline_api_service.dart';
import '../../services/bluetooth_printer_service.dart';
import '../../services/receipt_service.dart';

class SalespersonDealerPaymentsScreen extends StatefulWidget {
  const SalespersonDealerPaymentsScreen({Key? key}) : super(key: key);

  @override
  State<SalespersonDealerPaymentsScreen> createState() => _SalespersonDealerPaymentsScreenState();
}

class _SalespersonDealerPaymentsScreenState extends State<SalespersonDealerPaymentsScreen> {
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
        title: const Text('Платежи дилеру'),
      ),
      body: Consumer<OfflineApiService>(
        builder: (context, apiService, child) {
          final dealerPayments = apiService.localDealerPayments;
          
          if (dealerPayments.isEmpty) {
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
                        color: AppTheme.primaryColor.withOpacity(0.1),
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: Icon(
                        Icons.account_balance_wallet_rounded,
                        size: 40,
                        color: AppTheme.primaryColor.withOpacity(0.5),
                      ),
                    ),
                    const SizedBox(height: 24),
                    Text(
                      'Нет платежей дилеру',
                      style: Theme.of(context).textTheme.titleLarge?.copyWith(
                            color: AppTheme.textPrimary,
                            fontWeight: FontWeight.w600,
                          ),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      'Создайте новый платеж или синхронизируйтесь с дилером',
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
            itemCount: dealerPayments.length,
            itemBuilder: (context, index) {
              final payment = dealerPayments[index];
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
                      color: AppTheme.primaryColor.withOpacity(0.1),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Icon(
                      Icons.account_balance_wallet_rounded,
                      color: AppTheme.primaryColor,
                      size: 24,
                    ),
                  ),
                  title: Text(
                    payment['dealer_name'] ?? 'Дилер',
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
                          'Сумма: ${(payment['amount'] as num?)?.toStringAsFixed(2) ?? '0.00'}',
                          style: const TextStyle(fontSize: 13),
                        ),
                        if (payment['payment_type'] != null)
                          Text(
                            'Тип: ${payment['payment_type']}',
                            style: const TextStyle(fontSize: 13),
                          ),
                      ],
                    ),
                  ),
                  trailing: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (payment['sync_status'] == 'pending')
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
                        onPressed: () => _printReceipt(context, payment),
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
          // TODO: Create new dealer payment
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Создание платежа дилеру - в разработке')),
          );
        },
        child: const Icon(Icons.add_rounded),
      ),
    );
  }

  Future<void> _printReceipt(BuildContext context, Map<String, dynamic> payment) async {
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
      await receiptService.printDealerPaymentReceipt(payment);
      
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
