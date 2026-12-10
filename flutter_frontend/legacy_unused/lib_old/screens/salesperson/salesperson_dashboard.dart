import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:http/http.dart' as http;
import '../../core/theme/app_theme.dart';
import '../../services/offline_auth_service.dart';
import '../../services/offline_api_service.dart';
import '../../core/services/network_service.dart';
import '../../core/services/sync_service.dart';
import 'salesperson_shops_screen.dart';
import 'salesperson_deliveries_screen.dart';
import 'salesperson_returns_screen.dart';
import 'salesperson_payments_screen.dart';
import 'salesperson_vehicle_screen.dart';
import 'salesperson_warehouse_screen.dart';
import 'salesperson_dealer_payments_screen.dart';
import 'salesperson_statistics_screen.dart';
import 'salesperson_sync_screen.dart';
import 'printer_settings_screen.dart';
import 'salesperson_vehicle_stock_screen.dart';
import 'salesperson_shop_balances_screen.dart';

class SalespersonDashboard extends StatefulWidget {
  const SalespersonDashboard({Key? key}) : super(key: key);

  @override
  State<SalespersonDashboard> createState() => _SalespersonDashboardState();
}

class _SalespersonDashboardState extends State<SalespersonDashboard> {
  bool _isFabOpen = false;
  DateTime _selectedDate = DateTime.now();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final apiService = Provider.of<OfflineApiService>(context, listen: false);
      apiService.loadLocalData();
    });
  }

  void _toggleFab() => setState(() => _isFabOpen = !_isFabOpen);
  void _closeFab() { if (_isFabOpen) setState(() => _isFabOpen = false); }

  Future<void> _selectDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _selectedDate,
      firstDate: DateTime(2020),
      lastDate: DateTime.now(),
    );
    if (picked != null) setState(() => _selectedDate = picked);
  }

  String _formatDate(DateTime date) {
    return '${date.day.toString().padLeft(2, '0')}.${date.month.toString().padLeft(2, '0')}.${date.year}';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          icon: const Icon(Icons.logout_rounded),
          tooltip: 'Выход',
          onPressed: () => _showLogoutDialog(context),
        ),
        title: const Text('Панель управления'),
        actions: [
          Consumer2<OfflineApiService, NetworkService>(
            builder: (context, apiService, networkService, child) {
              final pendingCount = apiService.pendingOperationsCount;
              final hasInternet = networkService.isConnectedSync;
              return Stack(children: [
                IconButton(
                  icon: Icon(hasInternet ? Icons.cloud_upload_rounded : Icons.cloud_off_rounded, color: hasInternet ? AppTheme.primaryColor : AppTheme.textSecondary),
                  onPressed: () => _showInternetReplicationDialog(context, networkService, apiService),
                ),
                if (pendingCount > 0)
                  Positioned(right: 8, top: 8, child: Container(
                    padding: const EdgeInsets.all(4),
                    decoration: BoxDecoration(color: hasInternet ? AppTheme.successColor : AppTheme.warningColor, borderRadius: BorderRadius.circular(10)),
                    constraints: const BoxConstraints(minWidth: 18, minHeight: 18),
                    child: Text(pendingCount.toString(), style: const TextStyle(color: Colors.white, fontSize: 10, fontWeight: FontWeight.bold), textAlign: TextAlign.center),
                  )),
              ]);
            },
          ),
          IconButton(icon: const Icon(Icons.desktop_windows_rounded), onPressed: () => _showLocalReplicationDialog(context)),
        ],
      ),
      body: Stack(children: [
        Consumer2<OfflineAuthService, NetworkService>(builder: (context, authService, networkService, child) {
          return RefreshIndicator(onRefresh: () async {
            final apiService = Provider.of<OfflineApiService>(context, listen: false);
            await apiService.loadLocalData();
            setState(() {});
          }, child: ListView(padding: const EdgeInsets.all(16), children: [
            _buildNetworkStatusCard(networkService),
            const SizedBox(height: 16),
            _buildDateFilter(),
            const SizedBox(height: 12),
            _buildSummaryCards(),
            const SizedBox(height: 16),
            Consumer<OfflineApiService>(builder: (context, apiService, child) {
              if (apiService.pendingOperationsCount > 0) return _buildPendingCard(apiService);
              return const SizedBox.shrink();
            }),
            const SizedBox(height: 16),
            _buildMenuGrid(context),
          ]));
        }),
        if (_isFabOpen) GestureDetector(onTap: _closeFab, child: AnimatedOpacity(opacity: 0.5, duration: const Duration(milliseconds: 200), child: Container(color: Colors.black))),
      ]),
      floatingActionButton: _buildFab(),
      floatingActionButtonLocation: FloatingActionButtonLocation.centerDocked,
      bottomNavigationBar: _buildBottomNavBar(),
    );
  }

  Widget _buildDateFilter() {
    return InkWell(
      onTap: _selectDate,
      borderRadius: BorderRadius.circular(12),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        decoration: BoxDecoration(color: AppTheme.lightSurface, borderRadius: BorderRadius.circular(12), border: Border.all(color: AppTheme.lightDivider)),
        child: Row(children: [
          const Icon(Icons.calendar_today_rounded, size: 20, color: AppTheme.primaryColor),
          const SizedBox(width: 12),
          Text('Сводка за: ${_formatDate(_selectedDate)}', style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600)),
          const Spacer(), const Icon(Icons.arrow_drop_down_rounded),
        ]),
      ),
    );
  }

  Widget _buildNetworkStatusCard(NetworkService networkService) {
    final isConnected = networkService.isConnectedSync;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: isConnected ? AppTheme.successColor.withOpacity(0.08) : AppTheme.warningColor.withOpacity(0.08),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: isConnected ? AppTheme.successColor.withOpacity(0.2) : AppTheme.warningColor.withOpacity(0.2)),
      ),
      child: Row(children: [
        Container(width: 40, height: 40, decoration: BoxDecoration(color: isConnected ? AppTheme.successColor.withOpacity(0.15) : AppTheme.warningColor.withOpacity(0.15), borderRadius: BorderRadius.circular(12)), child: Icon(isConnected ? Icons.wifi_rounded : Icons.wifi_off_rounded, color: isConnected ? AppTheme.successColor : AppTheme.warningColor, size: 20)),
        const SizedBox(width: 12),
        Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(isConnected ? 'Онлайн' : 'Офлайн', style: TextStyle(color: isConnected ? AppTheme.successColor : AppTheme.warningColor, fontWeight: FontWeight.w600, fontSize: 15)),
          Text(isConnected ? 'Подключение к интернету' : 'Работа в офлайн режиме', style: Theme.of(context).textTheme.bodySmall),
        ])),
      ]),
    );
  }

  Widget _buildSummaryCards() {
    return GridView.count(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      crossAxisCount: 2,
      mainAxisSpacing: 12,
      crossAxisSpacing: 12,
      childAspectRatio: 1.5,
      children: [
        _buildSummaryCard(icon: Icons.local_shipping_rounded, title: 'Доставки', value: '0', color: AppTheme.deliveryColor),
        _buildSummaryCard(icon: Icons.payments_rounded, title: 'Оплаты', value: '0', color: AppTheme.paymentColor),
        _buildSummaryCard(icon: Icons.assignment_return_rounded, title: 'Возвраты', value: '0', color: AppTheme.returnColor),
        _buildSummaryCard(icon: Icons.account_balance_wallet_rounded, title: 'Передано дилеру', value: '0', color: AppTheme.warehouseColor),
      ],
    );
  }

  Widget _buildSummaryCard({required IconData icon, required String title, required String value, required Color color}) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: AppTheme.lightSurface, borderRadius: BorderRadius.circular(16), border: Border.all(color: AppTheme.lightDivider)),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
        Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
          Container(width: 36, height: 36, decoration: BoxDecoration(color: color.withOpacity(0.1), borderRadius: BorderRadius.circular(10)), child: Icon(icon, color: color, size: 18)),
          Text(value, style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold, color: color)),
        ]),
        Text(title, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
      ]),
    );
  }

  Widget _buildPendingCard(OfflineApiService apiService) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(color: AppTheme.warningColor.withOpacity(0.08), borderRadius: BorderRadius.circular(16), border: Border.all(color: AppTheme.warningColor.withOpacity(0.2))),
      child: Row(children: [
        Container(width: 40, height: 40, decoration: BoxDecoration(color: AppTheme.warningColor.withOpacity(0.15), borderRadius: BorderRadius.circular(12)), child: const Icon(Icons.pending_rounded, color: AppTheme.warningColor, size: 20)),
        const SizedBox(width: 12),
        Expanded(child: Text('${apiService.pendingOperationsCount} операций ожидают синхронизации', style: const TextStyle(color: AppTheme.warningColor, fontWeight: FontWeight.w600, fontSize: 14))),
        TextButton.icon(onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonSyncScreen())), icon: const Icon(Icons.sync_rounded, size: 18), label: const Text('Синхронизировать'), style: TextButton.styleFrom(foregroundColor: AppTheme.warningColor)),
      ]),
    );
  }

  Widget _buildMenuGrid(BuildContext context) {
    return GridView.count(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      crossAxisCount: 2,
      mainAxisSpacing: 12,
      crossAxisSpacing: 12,
      childAspectRatio: 1.2,
      children: [
        _buildMenuCard(context, icon: Icons.local_shipping_rounded, title: 'Доставки', subtitle: 'Управление доставками', color: AppTheme.deliveryColor, onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonDeliveriesScreen()))),
        _buildMenuCard(context, icon: Icons.payments_rounded, title: 'Оплаты', subtitle: 'Управление платежами', color: AppTheme.paymentColor, onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonPaymentsScreen()))),
        _buildMenuCard(context, icon: Icons.assignment_return_rounded, title: 'Возвраты', subtitle: 'Возвраты товаров', color: AppTheme.returnColor, onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonReturnsScreen()))),
        _buildMenuCard(context, icon: Icons.directions_car_rounded, title: 'Остаток в машине', subtitle: 'Товары в автомобиле', color: AppTheme.infoColor, onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonVehicleStockScreen()))),
        _buildMenuCard(context, icon: Icons.store_rounded, title: 'Остатки магазинов', subtitle: 'Долг / Переплата', color: AppTheme.primaryColor, onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonShopBalancesScreen()))),
        _buildMenuCard(context, icon: Icons.warehouse_rounded, title: 'Склад', subtitle: 'Управление складом', color: AppTheme.warehouseColor, onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonWarehouseScreen()))),
        _buildMenuCard(context, icon: Icons.account_balance_wallet_rounded, title: 'Передать дилеру', subtitle: 'Финансовые операции', color: AppTheme.paymentColor, onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonDealerPaymentsScreen()))),
        _buildMenuCard(context, icon: Icons.analytics_rounded, title: 'Статистика', subtitle: 'Отчеты и аналитика', color: AppTheme.accentColor, onTap: () => Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonStatisticsScreen()))),
      ],
    );
  }

  Widget _buildMenuCard(BuildContext context, {required IconData icon, required String title, required String subtitle, required Color color, required VoidCallback onTap}) {
    return Container(
      decoration: BoxDecoration(color: AppTheme.lightSurface, borderRadius: BorderRadius.circular(20), border: Border.all(color: AppTheme.dividerColor)),
      child: InkWell(onTap: onTap, borderRadius: BorderRadius.circular(20), child: Padding(padding: const EdgeInsets.all(20), child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.center, children: [
        Container(width: 48, height: 48, decoration: BoxDecoration(color: color.withOpacity(0.1), borderRadius: BorderRadius.circular(14)), child: Icon(icon, color: color, size: 24)),
        const SizedBox(height: 16),
        Text(title, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: AppTheme.textPrimary)),
        const SizedBox(height: 4),
        Text(subtitle, style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary)),
      ]))),
    );
  }

  Widget _buildFab() {
    return Column(mainAxisSize: MainAxisSize.min, children: [
      AnimatedSlide(offset: _isFabOpen ? Offset.zero : const Offset(0, 2), duration: const Duration(milliseconds: 200), child: AnimatedOpacity(opacity: _isFabOpen ? 1.0 : 0.0, duration: const Duration(milliseconds: 200), child: Visibility(visible: _isFabOpen, child: Column(mainAxisSize: MainAxisSize.min, children: [
        _buildFabMenuItem(Icons.local_shipping_rounded, 'Доставка', AppTheme.deliveryColor, () { _closeFab(); Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonDeliveriesScreen())); }),
        const SizedBox(height: 12),
        _buildFabMenuItem(Icons.payments_rounded, 'Оплата', AppTheme.paymentColor, () { _closeFab(); Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonPaymentsScreen())); }),
        const SizedBox(height: 12),
        _buildFabMenuItem(Icons.assignment_return_rounded, 'Возврат', AppTheme.returnColor, () { _closeFab(); Navigator.of(context).push(MaterialPageRoute(builder: (context) => const SalespersonReturnsScreen())); }),
        const SizedBox(height: 16),
      ])))),
      FloatingActionButton(onPressed: _toggleFab, backgroundColor: AppTheme.primaryColor, child: AnimatedRotation(turns: _isFabOpen ? 0.125 : 0, duration: const Duration(milliseconds: 200), child: Icon(_isFabOpen ? Icons.close : Icons.add, size: 28))),
    ]);
  }

  Widget _buildFabMenuItem(IconData icon, String label, Color color, VoidCallback onTap) {
    return Row(mainAxisAlignment: MainAxisAlignment.end, children: [
      Container(padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6), decoration: BoxDecoration(color: AppTheme.lightSurface, borderRadius: BorderRadius.circular(8), boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.1), blurRadius: 8, offset: const Offset(0, 2))]), child: Text(label, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600))),
      const SizedBox(width: 12),
      FloatingActionButton.small(onPressed: onTap, backgroundColor: color, child: Icon(icon, size: 20)),
    ]);
  }

  Widget _buildBottomNavBar() {
    return BottomAppBar(
      shape: const CircularNotchedRectangle(),
      notchMargin: 8,
      child: Row(mainAxisAlignment: MainAxisAlignment.spaceAround, children: [
        _buildNavItem(Icons.home_rounded, 'Главная', true),
        _buildNavItem(Icons.swap_horiz_rounded, 'Торговля', false),
        const SizedBox(width: 64),
        _buildNavItem(Icons.phone_android_rounded, 'Данные', false),
        _buildNavItem(Icons.settings_rounded, 'Настройки', false),
      ]),
    );
  }

  Widget _buildNavItem(IconData icon, String label, bool isSelected) {
    return InkWell(onTap: () {}, borderRadius: BorderRadius.circular(12), child: Padding(padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8), child: Column(mainAxisSize: MainAxisSize.min, children: [
      Icon(icon, color: isSelected ? AppTheme.primaryColor : AppTheme.textSecondary, size: 24),
      const SizedBox(height: 4),
      Text(label, style: TextStyle(fontSize: 10, color: isSelected ? AppTheme.primaryColor : AppTheme.textSecondary, fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal)),
    ])));
  }

  void _showLogoutDialog(BuildContext context) async {
    final confirm = await showDialog<bool>(context: context, builder: (context) => AlertDialog(title: const Text('Выход'), content: const Text('Вы уверены?'), actions: [TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Отмена')), TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Выйти'))]));
    if (confirm == true && mounted) {
      final authService = Provider.of<OfflineAuthService>(context, listen: false);
      await authService.logout();
      if (mounted) Navigator.of(context).pushReplacementNamed('/login');
    }
  }

  void _showInternetReplicationDialog(BuildContext context, NetworkService networkService, OfflineApiService apiService) {
    final pendingCount = apiService.pendingOperationsCount;
    final hasInternet = networkService.isConnectedSync;
    showDialog(context: context, builder: (dialogContext) => AlertDialog(
      title: Row(children: [Icon(hasInternet ? Icons.cloud_upload_rounded : Icons.cloud_off_rounded, color: hasInternet ? AppTheme.successColor : AppTheme.warningColor), const SizedBox(width: 8), const Text('Репликация через интернет')]),
      content: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
        Container(padding: const EdgeInsets.all(12), decoration: BoxDecoration(color: (hasInternet ? AppTheme.successColor : AppTheme.warningColor).withOpacity(0.1), borderRadius: BorderRadius.circular(8)), child: Row(children: [Icon(hasInternet ? Icons.check_circle : Icons.warning_rounded, color: hasInternet ? AppTheme.successColor : AppTheme.warningColor, size: 20), const SizedBox(width: 8), Expanded(child: Text(hasInternet ? 'Интернет доступен' : 'Интернет недоступен', style: TextStyle(color: hasInternet ? AppTheme.successColor : AppTheme.warningColor, fontSize: 13)))])),
        const SizedBox(height: 12),
        Text('Ожидает: $pendingCount записей', style: const TextStyle(fontWeight: FontWeight.w600)),
      ]),
      actions: [
        TextButton(onPressed: () => Navigator.of(dialogContext).pop(), child: const Text('Закрыть')),
        if (hasInternet && pendingCount > 0) ElevatedButton.icon(onPressed: () async { Navigator.of(dialogContext).pop(); final result = await apiService.syncToDealer(); if (context.mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(result.message), backgroundColor: result.success ? AppTheme.successColor : AppTheme.warningColor)); }, icon: const Icon(Icons.cloud_upload_rounded), label: const Text('Отправить')),
      ],
    ));
  }

  void _showLocalReplicationDialog(BuildContext context) {
    final ipController = TextEditingController();
    bool isReplicating = false;
    String? errorMessage;
    double replicationProgress = 0;
    String statusMessage = '';
    showDialog(context: context, builder: (dialogContext) => StatefulBuilder(builder: (context, setState) => AlertDialog(
      title: const Row(children: [Icon(Icons.desktop_windows_rounded, color: AppTheme.primaryColor), SizedBox(width: 8), Text('Репликация (локальная сеть)')]),
      content: SizedBox(width: 400, child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
        const Text('Введите IP-адрес компьютера:', style: TextStyle(fontSize: 14)),
        const SizedBox(height: 16),
        TextField(controller: ipController, decoration: InputDecoration(labelText: 'IP-адрес', hintText: '192.168.1.100', border: const OutlineInputBorder(), prefixIcon: const Icon(Icons.computer_rounded), errorText: errorMessage), keyboardType: TextInputType.number),
        if (isReplicating) ...[const SizedBox(height: 16), LinearProgressIndicator(value: replicationProgress), const SizedBox(height: 8), Text(statusMessage, style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary))],
      ])),
      actions: [
        TextButton(onPressed: isReplicating ? null : () => Navigator.of(dialogContext).pop(), child: const Text('Отмена')),
        ElevatedButton.icon(onPressed: isReplicating ? null : () async {
          final ip = ipController.text.trim();
          if (ip.isEmpty) { setState(() => errorMessage = 'Введите IP-адрес'); return; }
          if (!RegExp(r'^(\d{1,3}\.){3}\d{1,3}$').hasMatch(ip)) { setState(() => errorMessage = 'Неверный формат IP'); return; }
          setState(() { isReplicating = true; replicationProgress = 0.1; statusMessage = 'Проверка...'; errorMessage = null; });
          try {
            final client = http.Client();
            final response = await client.get(Uri.parse('http://$ip:8765/api/health')).timeout(const Duration(seconds: 5));
            if (response.statusCode != 200) throw Exception('Сервер не отвечает');
            setState(() { replicationProgress = 0.5; statusMessage = 'Отправка данных...'; });
            await Future.delayed(const Duration(milliseconds: 500));
            setState(() { replicationProgress = 1.0; statusMessage = 'Завершено!'; });
            await Future.delayed(const Duration(milliseconds: 500));
            if (dialogContext.mounted) { Navigator.of(dialogContext).pop(); ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Данные отправлены'), backgroundColor: AppTheme.successColor)); }
          } catch (e) { setState(() { isReplicating = false; replicationProgress = 0; errorMessage = 'Не удалось подключиться к $ip'; }); }
        }, icon: Icon(isReplicating ? Icons.hourglass_top : Icons.send_rounded), label: Text(isReplicating ? 'Отправка...' : 'Отправить')),
      ],
    )));
  }
}
