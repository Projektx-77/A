import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'core/theme/app_theme.dart';
import 'core/services/network_service.dart';
import 'services/offline_auth_service.dart';
import 'services/offline_api_service.dart';
import 'screens/salesperson/salesperson_home_screen.dart';
import 'screens/salesperson/salesperson_dashboard.dart';
import 'screens/salesperson/salesperson_trading_screen.dart';
import 'screens/salesperson/salesperson_phone_data_screen.dart';
import 'screens/salesperson/salesperson_settings_screen.dart';

/// Main Salesperson App with bottom navigation and FAB
class SalespersonApp extends StatefulWidget {
  const SalespersonApp({Key? key}) : super(key: key);

  @override
  State<SalespersonApp> createState() => _SalespersonAppState();
}

class _SalespersonAppState extends State<SalespersonApp> {
  int _currentIndex = 0;
  bool _isFabOpen = false;

  final List<Widget> _screens = [
    const SalespersonHomeScreen(),
    const SalespersonDashboard(),
    const SalespersonTradingScreen(),
    const SalespersonPhoneDataScreen(),
    const SalespersonSettingsScreen(),
  ];

  void _onTabTapped(int index) {
    setState(() {
      _currentIndex = index;
      _isFabOpen = false;
    });
  }

  void _toggleFab() {
    setState(() {
      _isFabOpen = !_isFabOpen;
    });
  }

  void _closeFab() {
    if (_isFabOpen) {
      setState(() {
        _isFabOpen = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Stack(
        children: [
          // Main content
          IndexedStack(
            index: _currentIndex,
            children: _screens,
          ),
          
          // FAB overlay
          if (_isFabOpen)
            GestureDetector(
              onTap: _closeFab,
              child: AnimatedOpacity(
                opacity: _isFabOpen ? 0.5 : 0.0,
                duration: const Duration(milliseconds: 200),
                child: Container(
                  color: Colors.black,
                ),
              ),
            ),
        ],
      ),
      
      // Floating Action Button with animated menu
      floatingActionButton: _buildFab(),
      floatingActionButtonLocation: FloatingActionButtonLocation.centerDocked,
      
      // Bottom Navigation Bar
      bottomNavigationBar: _buildBottomNavBar(),
    );
  }

  Widget _buildFab() {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Animated menu items
        AnimatedSlide(
          offset: _isFabOpen ? Offset.zero : const Offset(0, 2),
          duration: const Duration(milliseconds: 200),
          child: AnimatedOpacity(
            opacity: _isFabOpen ? 1.0 : 0.0,
            duration: const Duration(milliseconds: 200),
            child: Visibility(
              visible: _isFabOpen,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  _buildFabMenuItem(
                    icon: Icons.local_shipping_rounded,
                    label: 'Доставка',
                    color: AppTheme.deliveryColor,
                    onTap: () {
                      _closeFab();
                      _navigateToDelivery();
                    },
                  ),
                  const SizedBox(height: 12),
                  _buildFabMenuItem(
                    icon: Icons.payments_rounded,
                    label: 'Оплата',
                    color: AppTheme.paymentColor,
                    onTap: () {
                      _closeFab();
                      _navigateToPayment();
                    },
                  ),
                  const SizedBox(height: 12),
                  _buildFabMenuItem(
                    icon: Icons.assignment_return_rounded,
                    label: 'Возврат',
                    color: AppTheme.returnColor,
                    onTap: () {
                      _closeFab();
                      _navigateToReturn();
                    },
                  ),
                  const SizedBox(height: 16),
                ],
              ),
            ),
          ),
        ),
        
        // Main FAB
        FloatingActionButton(
          onPressed: _toggleFab,
          backgroundColor: AppTheme.primaryColor,
          child: AnimatedRotation(
            turns: _isFabOpen ? 0.125 : 0,
            duration: const Duration(milliseconds: 200),
            child: Icon(
              _isFabOpen ? Icons.close : Icons.add,
              size: 28,
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildFabMenuItem({
    required IconData icon,
    required String label,
    required Color color,
    required VoidCallback onTap,
  }) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
          decoration: BoxDecoration(
            color: AppTheme.lightSurface,
            borderRadius: BorderRadius.circular(8),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withOpacity(0.1),
                blurRadius: 8,
                offset: const Offset(0, 2),
              ),
            ],
          ),
          child: Text(
            label,
            style: const TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w600,
            ),
          ),
        ),
        const SizedBox(width: 12),
        FloatingActionButton.small(
          onPressed: onTap,
          backgroundColor: color,
          child: Icon(icon, size: 20),
        ),
      ],
    );
  }

  Widget _buildBottomNavBar() {
    return BottomAppBar(
      shape: const CircularNotchedRectangle(),
      notchMargin: 8,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceAround,
        children: [
          _buildNavItem(0, Icons.home_rounded, 'Главная'),
          _buildNavItem(1, Icons.dashboard_rounded, 'Панель'),
          const SizedBox(width: 64), // Space for FAB
          _buildNavItem(2, Icons.swap_horiz_rounded, 'Торговля'),
          _buildNavItem(3, Icons.phone_android_rounded, 'Данные'),
          _buildNavItem(4, Icons.settings_rounded, 'Настройки'),
        ],
      ),
    );
  }

  Widget _buildNavItem(int index, IconData icon, String label) {
    final isSelected = _currentIndex == index;
    return InkWell(
      onTap: () => _onTabTapped(index),
      borderRadius: BorderRadius.circular(12),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              icon,
              color: isSelected ? AppTheme.primaryColor : AppTheme.lightTextSecondary,
              size: 24,
            ),
            const SizedBox(height: 4),
            Text(
              label,
              style: TextStyle(
                fontSize: 10,
                color: isSelected ? AppTheme.primaryColor : AppTheme.lightTextSecondary,
                fontWeight: isSelected ? FontWeight.w600 : FontWeight.normal,
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _navigateToDelivery() {
    // Navigate to delivery screen
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (context) => const Scaffold(
          body: Center(child: Text('Доставка')),
        ),
      ),
    );
  }

  void _navigateToPayment() {
    // Navigate to payment screen
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (context) => const Scaffold(
          body: Center(child: Text('Оплата')),
        ),
      ),
    );
  }

  void _navigateToReturn() {
    // Navigate to return screen
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (context) => const Scaffold(
          body: Center(child: Text('Возврат')),
        ),
      ),
    );
  }
}
