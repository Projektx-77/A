import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class DealerVehiclesScreen extends StatefulWidget {
  const DealerVehiclesScreen({Key? key}) : super(key: key);

  @override
  State<DealerVehiclesScreen> createState() => _DealerVehiclesScreenState();
}

class _DealerVehiclesScreenState extends State<DealerVehiclesScreen> {
  List<dynamic> _vehicles = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadVehicles();
  }

  Future<void> _loadVehicles() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final vehicles = await apiService.getVehicles();
      setState(() {
        _vehicles = vehicles;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadVehicles,
              child: ListView.builder(
                itemCount: _vehicles.length,
                itemBuilder: (context, index) {
                  final vehicle = _vehicles[index];
                  return Card(
                    margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: ListTile(
                      title: Text(vehicle['name'] ?? 'Без названия'),
                      subtitle: Text(
                        'Номер: ${vehicle['plate_number'] ?? 'Не указан'}\n'
                        'Водитель: ${vehicle['driver_name'] ?? 'Не указан'}',
                      ),
                    ),
                  );
                },
              ),
            ),
    );
  }
}
