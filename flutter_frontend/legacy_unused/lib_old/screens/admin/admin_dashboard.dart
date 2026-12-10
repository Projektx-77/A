import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/auth_service.dart';
import '../../services/api_service.dart';
import 'dealers_screen.dart';
import 'salespeople_screen.dart';
import 'drivers_screen.dart';
import 'warehouses_screen.dart';
import 'products_screen.dart';
import 'shops_screen.dart';
import 'vehicles_screen.dart';
import 'deliveries_screen.dart';
import 'returns_screen.dart';
import 'payments_screen.dart';
import 'statistics_screen.dart';

class AdminDashboard extends StatefulWidget {
  const AdminDashboard({Key? key}) : super(key: key);

  @override
  State<AdminDashboard> createState() => _AdminDashboardState();
}

class _AdminDashboardState extends State<AdminDashboard> {
  int _selectedIndex = 0;
  
  final List<Widget> _screens = [
    const StatisticsScreen(),
    const DealersScreen(),
    const SalespeopleScreen(),
    const DriversScreen(),
    const WarehousesScreen(),
    const ProductsScreen(),
    const ShopsScreen(),
    const VehiclesScreen(),
    const DeliveriesScreen(),
    const ReturnsScreen(),
    const PaymentsScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Панель Администратора'),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () {
              Provider.of<AuthService>(context, listen: false).logout();
              Navigator.pushReplacementNamed(context, '/login');
            },
          ),
        ],
      ),
      body: _screens[_selectedIndex],
      drawer: Drawer(
        child: ListView(
          children: [
            const DrawerHeader(
              decoration: BoxDecoration(color: Colors.blue),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(Icons.admin_panel_settings, size: 48, color: Colors.white),
                  SizedBox(height: 16),
                  Text('Админ Панель', style: TextStyle(color: Colors.white, fontSize: 24)),
                ],
              ),
            ),
            _buildDrawerItem(0, Icons.dashboard, 'Статистика'),
            _buildDrawerItem(1, Icons.business, 'Дилеры'),
            _buildDrawerItem(2, Icons.people, 'Реализаторы'),
            _buildDrawerItem(3, Icons.drive_eta, 'Водители'),
            _buildDrawerItem(4, Icons.warehouse, 'Склады'),
            _buildDrawerItem(5, Icons.inventory_2, 'Продукты'),
            _buildDrawerItem(6, Icons.store, 'Магазины'),
            _buildDrawerItem(7, Icons.local_shipping, 'Машины'),
            _buildDrawerItem(8, Icons.delivery_dining, 'Поставки'),
            _buildDrawerItem(9, Icons.assignment_return, 'Возвраты'),
            _buildDrawerItem(10, Icons.payments, 'Платежи'),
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
