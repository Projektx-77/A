import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/app_theme.dart';
import '../../services/offline_api_service.dart';

class SalespersonVehicleScreen extends StatefulWidget {
  const SalespersonVehicleScreen({Key? key}) : super(key: key);

  @override
  State<SalespersonVehicleScreen> createState() => _SalespersonVehicleScreenState();
}

class _SalespersonVehicleScreenState extends State<SalespersonVehicleScreen> {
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
        title: const Text('Автомобиль'),
      ),
      body: Consumer<OfflineApiService>(
        builder: (context, apiService, child) {
          final vehicles = apiService.localVehicles;
          
          if (vehicles.isEmpty) {
            return Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(
                    Icons.directions_car_rounded,
                    size: 64,
                    color: AppTheme.textSecondary.withOpacity(0.5),
                  ),
                  const SizedBox(height: 16),
                  Text(
                    'Нет записей об автомобиле',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          color: AppTheme.textSecondary,
                        ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Создайте возврат автомобиля или синхронизируйтесь с дилером',
                    style: Theme.of(context).textTheme.bodySmall,
                    textAlign: TextAlign.center,
                  ),
                ],
              ),
            );
          }

          return ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: vehicles.length,
            itemBuilder: (context, index) {
              final vehicle = vehicles[index];
              return Card(
                margin: const EdgeInsets.only(bottom: 12),
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: AppTheme.infoColor.withOpacity(0.1),
                    child: Icon(
                      Icons.directions_car_rounded,
                      color: AppTheme.infoColor,
                    ),
                  ),
                  title: Text(
                    vehicle['vehicle_name'] ?? 'Автомобиль',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  subtitle: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (vehicle['return_date'] != null) Text('Дата возврата: ${vehicle['return_date']}'),
                      if (vehicle['notes'] != null) Text('Примечание: ${vehicle['notes']}'),
                    ],
                  ),
                  trailing: vehicle['sync_status'] == 'pending'
                      ? Icon(Icons.pending_rounded, color: AppTheme.warningColor, size: 20)
                      : null,
                ),
              );
            },
          );
        },
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () {
          // TODO: Create new vehicle return
          ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Создание возврата автомобиля - в разработке')),
          );
        },
        child: const Icon(Icons.add_rounded),
      ),
    );
  }
}
