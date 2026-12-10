import 'package:intl/intl.dart';
import 'bluetooth_printer_service.dart';

class ReceiptService {
  final BluetoothPrinterService _printerService;

  ReceiptService(this._printerService);

  String _formatDate(DateTime date) {
    return DateFormat('dd.MM.yyyy HH:mm').format(date);
  }

  String _formatAmount(num amount) {
    return amount.toStringAsFixed(2);
  }

  Future<void> printDeliveryReceipt(Map<String, dynamic> delivery) async {
    final lines = <String>[];
    
    // Header
    final header = 'ЧЕК ДОСТАВКИ';
    
    // Date and time
    final date = delivery['created_at'] != null 
        ? _formatDate(DateTime.parse(delivery['created_at']))
        : _formatDate(DateTime.now());
    lines.add('Дата: $date');
    
    // Shop info
    if (delivery['shop_name'] != null) {
      lines.add('Магазин: ${delivery['shop_name']}');
    }
    
    // Driver info
    if (delivery['driver_name'] != null) {
      lines.add('Водитель: ${delivery['driver_name']}');
    }
    
    // Items count
    final itemsCount = delivery['items_count'] ?? 0;
    lines.add('Товаров: $itemsCount');
    
    // Total amount if available
    if (delivery['total_amount'] != null) {
      lines.add('Сумма: ${_formatAmount(delivery['total_amount'])} руб.');
    }
    
    // Footer
    final footer = 'Спасибо за покупку!';
    
    await _printerService.printFormattedReceipt(
      header: header,
      lines: lines,
      footer: footer,
    );
  }

  Future<void> printReturnReceipt(Map<String, dynamic> returnItem) async {
    final lines = <String>[];
    
    // Header
    final header = 'ЧЕК ВОЗВРАТА';
    
    // Date and time
    final date = returnItem['created_at'] != null 
        ? _formatDate(DateTime.parse(returnItem['created_at']))
        : _formatDate(DateTime.now());
    lines.add('Дата: $date');
    
    // Shop info
    if (returnItem['shop_name'] != null) {
      lines.add('Магазин: ${returnItem['shop_name']}');
    }
    
    // Items count
    final itemsCount = returnItem['items_count'] ?? 0;
    lines.add('Товаров: $itemsCount');
    
    // Reason if available
    if (returnItem['reason'] != null) {
      lines.add('Причина: ${returnItem['reason']}');
    }
    
    // Total amount if available
    if (returnItem['total_amount'] != null) {
      lines.add('Сумма: ${_formatAmount(returnItem['total_amount'])} руб.');
    }
    
    // Footer
    final footer = 'Возврат принят';
    
    await _printerService.printFormattedReceipt(
      header: header,
      lines: lines,
      footer: footer,
    );
  }

  Future<void> printPaymentReceipt(Map<String, dynamic> payment) async {
    final lines = <String>[];
    
    // Header
    final header = 'ЧЕК ПЛАТЕЖА';
    
    // Date and time
    final date = payment['created_at'] != null 
        ? _formatDate(DateTime.parse(payment['created_at']))
        : _formatDate(DateTime.now());
    lines.add('Дата: $date');
    
    // Shop info
    if (payment['shop_name'] != null) {
      lines.add('Магазин: ${payment['shop_name']}');
    }
    
    // Payment type
    if (payment['payment_type'] != null) {
      lines.add('Тип платежа: ${payment['payment_type']}');
    }
    
    // Amount
    final amount = payment['amount'] ?? 0;
    lines.add('Сумма: ${_formatAmount(amount)} руб.');
    
    // Footer
    final footer = 'Платеж принят';
    
    await _printerService.printFormattedReceipt(
      header: header,
      lines: lines,
      footer: footer,
    );
  }

  Future<void> printDealerPaymentReceipt(Map<String, dynamic> payment) async {
    final lines = <String>[];
    
    // Header
    final header = 'ЧЕК ПЛАТЕЖА ДИЛЕРА';
    
    // Date and time
    final date = payment['created_at'] != null 
        ? _formatDate(DateTime.parse(payment['created_at']))
        : _formatDate(DateTime.now());
    lines.add('Дата: $date');
    
    // Salesperson info
    if (payment['salesperson_name'] != null) {
      lines.add('Торговый: ${payment['salesperson_name']}');
    }
    
    // Payment type
    if (payment['payment_type'] != null) {
      lines.add('Тип платежа: ${payment['payment_type']}');
    }
    
    // Amount
    final amount = payment['amount'] ?? 0;
    lines.add('Сумма: ${_formatAmount(amount)} руб.');
    
    // Footer
    final footer = 'Платеж принят';
    
    await _printerService.printFormattedReceipt(
      header: header,
      lines: lines,
      footer: footer,
    );
  }
}