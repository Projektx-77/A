import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/auth_service.dart';
import '../../services/api_service.dart';
import 'dealer_statistics_screen.dart';
import 'dealer_salespeople_screen.dart';
import 'dealer_shops_screen.dart';
import 'dealer_warehouses_screen.dart';
import 'dealer_vehicles_screen.dart';
import 'dealer_deliveries_screen.dart';
import 'dealer_returns_screen.dart';
import 'dealer_payments_screen.dart';

class DealerDashboard extends StatefulWidget {
  const DealerDashboard({Key? key}) : super(key: key);

  @override
  State<DealerDashboard> createState() => _DealerDashboardState();
}

class _DealerDashboardState extends State<DealerDashboard> {
  int _selectedIndex = 0;
  
  final List<Widget> _screens = [
    const DealerStatisticsScreen(),
    const DealerSalespeopleScreen(),
    const DealerShopsScreen(),
    const DealerWarehousesScreen(),
    const DealerVehiclesScreen(),
    const DealerDeliveriesScreen(),
    const DealerReturnsScreen(),
    const DealerPaymentsScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    final authService = Provider.of<AuthService>(context);
    
    return Scaffold(
      appBar: AppBar(
        title: Text('Панель Дилера: ${authService.username ?? "Гость"}'),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () {
              authService.logout();
              Navigator.pushReplacementNamed(context, '/login');
            },
          ),
        ],
      ),
      body: _screens[_selectedIndex],
      drawer: Drawer(
        child: ListView(
          children: [
            DrawerHeader(
              decoration: const BoxDecoration(color: Colors.green),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.business, size: 48, color: Colors.white),
                  const SizedBox(height: 16),
                  Text(
                    'Дилер: ${authService.username ?? "Гость"}',
                    style: const TextStyle(color: Colors.white, fontSize: 20),
                  ),
                ],
              ),
            ),
            _buildDrawerItem(0, Icons.dashboard, 'Статистика'),
            _buildDrawerItem(1, Icons.people, 'Мои реализаторы'),
            _buildDrawerItem(2, Icons.store, 'Мои магазины'),
            _buildDrawerItem(3, Icons.warehouse, 'Мои склады'),
            _buildDrawerItem(4, Icons.local_shipping, 'Мои машины'),
            _buildDrawerItem(5, Icons.delivery_dining, 'Поставки'),
            _buildDrawerItem(6, Icons.assignment_return, 'Возвраты'),
            _buildDrawerItem(7, Icons.payments, 'Платежи'),
          ],
        ),
      ),
    );
  }

  Widget _buildDrawerItem(int index, IconData icon, String title) {
    return ListTile(
      leading: Icon(icon),
      title: Text(title),
      selected: _selectedIndex == index,
      onTap: () {
        setState(() {
          _selectedIndex = index;
        });
        Navigator.pop(context);
      },
    );
  }
}
