import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../services/bluetooth_printer_service.dart';
import 'package:flutter_bluetooth_serial/flutter_bluetooth_serial.dart';
class PrinterSettingsScreen extends StatefulWidget {
  const PrinterSettingsScreen({Key? key}) : super(key: key);

  @override
  State<PrinterSettingsScreen> createState() => _PrinterSettingsScreenState();
}

class _PrinterSettingsScreenState extends State<PrinterSettingsScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final printerService = Provider.of<BluetoothPrinterService>(context, listen: false);
      printerService.startScan();
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Настройки принтера'),
      ),
      body: Consumer<BluetoothPrinterService>(
        builder: (context, printerService, child) {
          if (printerService.isScanning) {
            return const Center(
              child: CircularProgressIndicator(),
            );
          }

          return Column(
            children: [
              // Connection status - modern design
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: printerService.isConnected
                      ? AppTheme.successColor.withOpacity(0.08)
                      : AppTheme.errorColor.withOpacity(0.08),
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(
                    color: printerService.isConnected
                        ? AppTheme.successColor.withOpacity(0.2)
                        : AppTheme.errorColor.withOpacity(0.2),
                    width: 1,
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(
                        color: printerService.isConnected
                            ? AppTheme.successColor.withOpacity(0.15)
                            : AppTheme.errorColor.withOpacity(0.15),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: Icon(
                        printerService.isConnected
                            ? Icons.bluetooth_connected
                            : Icons.bluetooth_disabled,
                        color: printerService.isConnected
                            ? AppTheme.successColor
                            : AppTheme.errorColor,
                        size: 20,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            printerService.isConnected
                                ? 'Подключено'
                                : 'Принтер не подключен',
                            style: TextStyle(
                              color: printerService.isConnected
                                  ? AppTheme.successColor
                                  : AppTheme.errorColor,
                              fontWeight: FontWeight.w600,
                              fontSize: 15,
                            ),
                          ),
                          if (printerService.isConnected)
                            Text(
                              printerService.connectedDevice?.name ?? 'Принтер',
                              style: TextStyle(
                                color: printerService.isConnected
                                    ? AppTheme.successColor
                                    : AppTheme.errorColor,
                                fontSize: 13,
                              ),
                            ),
                        ],
                      ),
                    ),
                    if (printerService.isConnected)
                      TextButton(
                        onPressed: () => _disconnect(printerService),
                        style: TextButton.styleFrom(
                          foregroundColor: AppTheme.errorColor,
                        ),
                        child: const Text('Отключить'),
                      ),
                  ],
                ),
              ),

              const SizedBox(height: 16),

              // Available devices
              Expanded(
                child: printerService.availableDevices.isEmpty
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(32),
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              Container(
                                width: 80,
                                height: 80,
                                decoration: BoxDecoration(
                                  color: AppTheme.infoColor.withOpacity(0.1),
                                  borderRadius: BorderRadius.circular(20),
                                ),
                                child: Icon(
                                  Icons.bluetooth_searching,
                                  size: 40,
                                  color: AppTheme.infoColor.withOpacity(0.5),
                                ),
                              ),
                              const SizedBox(height: 24),
                              Text(
                                'Нет доступных устройств',
                                style: Theme.of(context).textTheme.titleLarge?.copyWith(
                                      color: AppTheme.textPrimary,
                                      fontWeight: FontWeight.w600,
                                    ),
                              ),
                              const SizedBox(height: 8),
                              Text(
                                'Убедитесь, что Bluetooth включен',
                                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                                      color: AppTheme.textSecondary,
                                    ),
                              ),
                              const SizedBox(height: 24),
                              ElevatedButton.icon(
                                onPressed: () => printerService.startScan(),
                                icon: const Icon(Icons.refresh),
                                label: const Text('Обновить список'),
                              ),
                            ],
                          ),
                        ),
                      )
                    : ListView.builder(
                        padding: const EdgeInsets.all(16),
                        itemCount: printerService.availableDevices.length,
                        itemBuilder: (context, index) {
                          final device = printerService.availableDevices[index];
                          final isConnected = printerService.connectedDevice?.address == device.address;

                          return Container(
                            margin: const EdgeInsets.only(bottom: 12),
                            decoration: BoxDecoration(
                              color: AppTheme.surfaceColor,
                              borderRadius: BorderRadius.circular(16),
                              border: Border.all(
                                color: isConnected
                                    ? AppTheme.successColor.withOpacity(0.3)
                                    : AppTheme.dividerColor,
                                width: isConnected ? 2 : 1,
                              ),
                            ),
                            child: ListTile(
                              contentPadding: const EdgeInsets.all(16),
                              leading: Container(
                                width: 48,
                                height: 48,
                                decoration: BoxDecoration(
                                  color: isConnected
                                      ? AppTheme.successColor.withOpacity(0.1)
                                      : AppTheme.infoColor.withOpacity(0.1),
                                  borderRadius: BorderRadius.circular(12),
                                ),
                                child: Icon(
                                  Icons.bluetooth,
                                  color: isConnected
                                      ? AppTheme.successColor
                                      : AppTheme.infoColor,
                                  size: 24,
                                ),
                              ),
                              title: Text(
                                device.name ?? 'Неизвестное устройство',
                                style: const TextStyle(
                                  fontWeight: FontWeight.w600,
                                  fontSize: 15,
                                ),
                              ),
                              subtitle: Text(
                                device.address,
                                style: const TextStyle(fontSize: 13),
                              ),
                              trailing: isConnected
                                  ? Icon(Icons.check_circle, color: AppTheme.successColor)
                                  : const Icon(Icons.arrow_forward_ios, size: 16),
                              onTap: isConnected
                                  ? null
                                  : () => _connectToDevice(printerService, device),
                            ),
                          );
                        },
                      ),
              ),
            ],
          );
        },
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () {
          final printerService = Provider.of<BluetoothPrinterService>(context, listen: false);
          printerService.startScan();
        },
        child: const Icon(Icons.refresh),
      ),
    );
  }

  Future<void> _connectToDevice(BluetoothPrinterService printerService, BluetoothDevice device) async {
    try {
      await printerService.connectToDevice(device);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Подключено к ${device.name}'),
            backgroundColor: AppTheme.successColor,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ошибка подключения: $e'),
            backgroundColor: AppTheme.errorColor,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    }
  }

  Future<void> _disconnect(BluetoothPrinterService printerService) async {
    try {
      await printerService.disconnect();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Принтер отключен'),
            backgroundColor: AppTheme.successColor,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ошибка отключения: $e'),
            backgroundColor: AppTheme.errorColor,
            behavior: SnackBarBehavior.floating,
          ),
        );
      }
    }
  }
}