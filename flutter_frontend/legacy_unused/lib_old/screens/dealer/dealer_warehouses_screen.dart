import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class DealerWarehousesScreen extends StatefulWidget {
  const DealerWarehousesScreen({Key? key}) : super(key: key);

  @override
  State<DealerWarehousesScreen> createState() => _DealerWarehousesScreenState();
}

class _DealerWarehousesScreenState extends State<DealerWarehousesScreen> {
  List<dynamic> _warehouses = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadWarehouses();
  }

  Future<void> _loadWarehouses() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final warehouses = await apiService.getWarehouses();
      setState(() {
        _warehouses = warehouses;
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
              onRefresh: _loadWarehouses,
              child: ListView.builder(
                itemCount: _warehouses.length,
                itemBuilder: (context, index) {
                  final warehouse = _warehouses[index];
                  return Card(
                    margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: ListTile(
                      title: Text(warehouse['name'] ?? 'Без названия'),
                      subtitle: Text('Адрес: ${warehouse['address'] ?? 'Не указан'}'),
                    ),
                  );
                },
              ),
            ),
    );
  }
}
