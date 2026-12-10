import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/services/network_service.dart';
import '../../core/services/sync_service.dart';
import '../../core/config/api_config.dart';
import '../../services/offline_api_service.dart';
import '../../services/offline_auth_service.dart';

class SalespersonSyncScreen extends StatefulWidget {
  const SalespersonSyncScreen({Key? key}) : super(key: key);

  @override
  State<SalespersonSyncScreen> createState() => _SalespersonSyncScreenState();
}

class _SalespersonSyncScreenState extends State<SalespersonSyncScreen> {
  final TextEditingController _serverUrlController = TextEditingController();
  bool _autoSyncEnabled = true;
  bool _isUsingCustomUrl = false;

  @override
  void initState() {
    super.initState();
    _loadSettings();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final apiService = Provider.of<OfflineApiService>(context, listen: false);
      apiService.loadLocalData();
      
      // Set up network monitoring for auto-sync
      final networkService = Provider.of<NetworkService>(context, listen: false);
      final syncService = Provider.of<SyncService>(context, listen: false);
      final authService = Provider.of<OfflineAuthService>(context, listen: false);
      
      networkService.onNetworkStatusChanged = (isConnected) async {
        if (isConnected && _autoSyncEnabled && syncService.autoSyncEnabled) {
          // Auto-sync when internet becomes available
          await syncService.autoSync(authService.getAuthHeader());
        }
      };
    });
  }
  
  Future<void> _loadSettings() async {
    final customUrl = await ApiConfig.getEffectiveBaseUrl();
    final defaultUrl = ApiConfig.baseUrl;
    
    setState(() {
      _isUsingCustomUrl = customUrl != defaultUrl;
      _serverUrlController.text = customUrl;
      _autoSyncEnabled = Provider.of<SyncService>(context, listen: false).autoSyncEnabled;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Синхронизация'),
      ),
      body: Consumer2<NetworkService, OfflineApiService>(
        builder: (context, networkService, apiService, child) {
          return SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Network info
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(
                              networkService.isConnectedSync
                                  ? Icons.wifi_rounded
                                  : Icons.wifi_off_rounded,
                              color: networkService.isConnectedSync
                                  ? AppTheme.successColor
                                  : AppTheme.warningColor,
                            ),
                            const SizedBox(width: 12),
                            Text(
                              'Сеть',
                              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                                    fontWeight: FontWeight.w600,
                                  ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        _buildInfoRow('Статус', networkService.isConnectedSync ? 'Подключено' : 'Нет подключения'),
                        if (networkService.isConnectedSync) ...[
                          const SizedBox(height: 8),
                          _buildInfoRow('WiFi IP', networkService.wifiIPSyn ?? 'Не определен'),
                        ],
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),

                // Server URL configuration
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            const Icon(Icons.settings_rounded),
                            const SizedBox(width: 12),
                            Text(
                              'Настройки сервера',
                              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                                    fontWeight: FontWeight.w600,
                                  ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        TextField(
                          controller: _serverUrlController,
                          decoration: InputDecoration(
                            labelText: 'URL сервера',
                            hintText: 'http://192.168.1.100:8000',
                            suffixIcon: IconButton(
                              icon: const Icon(Icons.clear),
                              onPressed: () {
                                _serverUrlController.clear();
                              },
                            ),
                          ),
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Switch(
                              value: _autoSyncEnabled,
                              onChanged: (value) {
                                setState(() {
                                  _autoSyncEnabled = value;
                                  Provider.of<SyncService>(context, listen: false)
                                      .setAutoSync(value);
                                });
                              },
                            ),
                            const SizedBox(width: 8),
                            const Text('Автосинхронизация'),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Автосинхронизация отправляет данные автоматически при появлении интернета',
                          style: TextStyle(
                            color: AppTheme.textSecondary,
                            fontSize: 12,
                          ),
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              child: ElevatedButton(
                                onPressed: () async {
                                  final url = _serverUrlController.text.trim();
                                  if (ApiConfig.isValidUrl(url)) {
                                    await ApiConfig.setCustomUrl(url);
                                    setState(() {
                                      _isUsingCustomUrl = true;
                                    });
                                    ScaffoldMessenger.of(context).showSnackBar(
                                      const SnackBar(
                                        content: Text('URL сервера сохранен'),
                                        backgroundColor: AppTheme.successColor,
                                      ),
                                    );
                                  } else {
                                    ScaffoldMessenger.of(context).showSnackBar(
                                      const SnackBar(
                                        content: Text('Некорректный URL'),
                                        backgroundColor: AppTheme.errorColor,
                                      ),
                                    );
                                  }
                                },
                                child: const Text('Сохранить URL'),
                              ),
                            ),
                            const SizedBox(width: 8),
                            if (_isUsingCustomUrl)
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: () async {
                                    await ApiConfig.clearCustomUrl();
                                    setState(() {
                                      _isUsingCustomUrl = false;
                                      _serverUrlController.text = ApiConfig.baseUrl;
                                    });
                                    ScaffoldMessenger.of(context).showSnackBar(
                                      const SnackBar(
                                        content: Text('Восстановлен URL по умолчанию'),
                                        backgroundColor: AppTheme.successColor,
                                      ),
                                    );
                                  },
                                  child: const Text('Сбросить'),
                                ),
                              ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),

                // Pending operations
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            const Icon(Icons.pending_rounded),
                            const SizedBox(width: 12),
                            Text(
                              'Ожидающие операции',
                              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                                    fontWeight: FontWeight.w600,
                                  ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        _buildInfoRow('Всего', '${apiService.pendingOperationsCount}'),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 24),

                // Sync buttons
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: networkService.isConnectedSync
                        ? () => _syncToDealer(context)
                        : null,
                    icon: const Icon(Icons.upload_rounded),
                    label: const Text('Отправить данные на сервер'),
                    style: ElevatedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 16),
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    onPressed: networkService.isConnectedSync
                        ? () => _pullFromDealer(context)
                        : null,
                    icon: const Icon(Icons.download_rounded),
                    label: const Text('Получить данные с сервера'),
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 16),
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    onPressed: networkService.isConnectedSync
                        ? () => _fullSync(context)
                        : null,
                    icon: const Icon(Icons.sync_rounded),
                    label: const Text('Полная синхронизация'),
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 16),
                    ),
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  Widget _buildInfoRow(String label, String value) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          label,
          style: TextStyle(
            color: AppTheme.textSecondary,
            fontSize: 14,
          ),
        ),
        Text(
          value,
          style: const TextStyle(
            fontWeight: FontWeight.w500,
            fontSize: 14,
          ),
        ),
      ],
    );
  }

  Future<void> _syncToDealer(BuildContext context) async {
    final syncService = Provider.of<SyncService>(context, listen: false);
    final authService = Provider.of<OfflineAuthService>(context, listen: false);

    // Set the server URL from the configuration
    final serverUrl = _serverUrlController.text.trim();
    if (ApiConfig.isValidUrl(serverUrl)) {
      syncService.setDealerServerUrl(serverUrl);
    }

    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => const Center(
        child: Card(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                CircularProgressIndicator(),
                SizedBox(height: 16),
                Text('Отправка данных...'),
              ],
            ),
          ),
        ),
      ),
    );

    try {
      final result = await syncService.syncToDealer(authService.getAuthHeader());
      
      if (mounted) {
        Navigator.pop(context);
        
        if (result.success) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Отправлено: ${result.syncedCount} записей'),
              backgroundColor: AppTheme.successColor,
            ),
          );
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Ошибка: ${result.message}'),
              backgroundColor: AppTheme.errorColor,
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        Navigator.pop(context);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ошибка: $e'),
            backgroundColor: AppTheme.errorColor,
          ),
        );
      }
    }
  }

  Future<void> _pullFromDealer(BuildContext context) async {
    final syncService = Provider.of<SyncService>(context, listen: false);
    final authService = Provider.of<OfflineAuthService>(context, listen: false);

    // Set the server URL from the configuration
    final serverUrl = _serverUrlController.text.trim();
    if (ApiConfig.isValidUrl(serverUrl)) {
      syncService.setDealerServerUrl(serverUrl);
    }

    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => const Center(
        child: Card(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                CircularProgressIndicator(),
                SizedBox(height: 16),
                Text('Получение данных...'),
              ],
            ),
          ),
        ),
      ),
    );

    try {
      final result = await syncService.pullFromDealer(authService.getAuthHeader());
      
      if (mounted) {
        Navigator.pop(context);
        
        if (result.success) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Получено: ${result.syncedCount} записей'),
              backgroundColor: AppTheme.successColor,
            ),
          );
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Ошибка: ${result.message}'),
              backgroundColor: AppTheme.errorColor,
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        Navigator.pop(context);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ошибка: $e'),
            backgroundColor: AppTheme.errorColor,
          ),
        );
      }
    }
  }
  
  Future<void> _fullSync(BuildContext context) async {
    final syncService = Provider.of<SyncService>(context, listen: false);
    final authService = Provider.of<OfflineAuthService>(context, listen: false);

    // Set the server URL from the configuration
    final serverUrl = _serverUrlController.text.trim();
    if (ApiConfig.isValidUrl(serverUrl)) {
      syncService.setDealerServerUrl(serverUrl);
    }

    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => const Center(
        child: Card(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                CircularProgressIndicator(),
                SizedBox(height: 16),
                Text('Полная синхронизация...'),
              ],
            ),
          ),
        ),
      ),
    );

    try {
      final result = await syncService.autoSync(authService.getAuthHeader());
      
      if (mounted) {
        Navigator.pop(context);
        
        if (result.success) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(result.message),
              backgroundColor: AppTheme.successColor,
            ),
          );
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Ошибка: ${result.message}'),
              backgroundColor: AppTheme.errorColor,
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        Navigator.pop(context);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ошибка: $e'),
            backgroundColor: AppTheme.errorColor,
          ),
        );
      }
    }
  }

  Future<void> _scanNetwork(BuildContext context) async {
    final networkService = Provider.of<NetworkService>(context, listen: false);
    
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (context) => const Center(
        child: Card(
          child: Padding(
            padding: EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                CircularProgressIndicator(),
                SizedBox(height: 16),
                Text('Сканирование сети...'),
              ],
            ),
          ),
        ),
      ),
    );

    try {
      final devices = await networkService.scanForDealerDevices();
      networkService.updateNetworkStatus(
        networkService.isConnectedSync,
        networkService.wifiIPSyn,
        devices,
      );

      if (mounted) {
        Navigator.pop(context);

        if (networkService.dealerDevicesSyn.isEmpty) {
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(
              content: Text('Устройства дилера не найдены'),
              backgroundColor: AppTheme.warningColor,
            ),
          );
        } else {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text('Найдено устройств: ${networkService.dealerDevicesSyn.length}'),
              backgroundColor: AppTheme.successColor,
            ),
          );
        }
      }
    } catch (e) {
      if (mounted) {
        Navigator.pop(context);
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Ошибка сканирования: $e'),
            backgroundColor: AppTheme.errorColor,
          ),
        );
      }
    }
  }
}
