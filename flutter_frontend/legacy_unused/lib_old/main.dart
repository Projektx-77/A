import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'core/theme/app_theme.dart';
import 'screens/auth/login_screen.dart';
import 'screens/salesperson/salesperson_dashboard.dart';
import 'services/offline_auth_service.dart';
import 'services/offline_api_service.dart';
import 'services/bluetooth_printer_service.dart';
import 'core/services/network_service.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final storage = FlutterSecureStorage();
  
  // Check for existing token
  final token = await storage.read(key: 'access_token');
  
  runApp(MyApp(initialToken: token));
}

class MyApp extends StatelessWidget {
  final String? initialToken;
  
  const MyApp({Key? key, this.initialToken}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => OfflineAuthService()),
        ChangeNotifierProvider(create: (_) => OfflineApiService()),
        ChangeNotifierProvider(create: (_) => BluetoothPrinterService()),
        ChangeNotifierProvider(create: (_) => NetworkService()),
      ],
      child: MaterialApp(
        title: 'Торговая Система',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.lightTheme,
        home: initialToken != null ? const RoleRouter() : const LoginScreen(),
        routes: {
          '/login': (context) => const LoginScreen(),
          '/salesperson': (context) => const SalespersonDashboard(),
        },
      ),
    );
  }
}

class RoleRouter extends StatelessWidget {
  const RoleRouter({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Consumer<OfflineAuthService>(
      builder: (context, authService, child) {
        if (authService.isLoading) {
          return const Scaffold(
            body: Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  CircularProgressIndicator(),
                  SizedBox(height: 16),
                  Text('Загрузка...'),
                ],
              ),
            ),
          );
        }

        if (!authService.isAuthenticated) {
          return const LoginScreen();
        }

        // Only salesperson role for this app
        return const SalespersonDashboard();
      },
    );
  }
}
