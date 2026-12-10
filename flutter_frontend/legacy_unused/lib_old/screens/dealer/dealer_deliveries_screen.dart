import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class DealerDeliveriesScreen extends StatefulWidget {
  const DealerDeliveriesScreen({Key? key}) : super(key: key);

  @override
  State<DealerDeliveriesScreen> createState() => _DealerDeliveriesScreenState();
}

class _DealerDeliveriesScreenState extends State<DealerDeliveriesScreen> {
  List<dynamic> _deliveries = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadDeliveries();
  }

  Future<void> _loadDeliveries() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final deliveries = await apiService.getShopDeliveries();
      setState(() {
        _deliveries = deliveries;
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
              onRefresh: _loadDeliveries,
              child: ListView.builder(
                itemCount: _deliveries.length,
                itemBuilder: (context, index) {
                  final delivery = _deliveries[index];
                  return Card(
                    margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: ListTile(
                      title: Text('Магазин: ${delivery['shop_name'] ?? 'Не указан'}'),
                      subtitle: Text(
                        'Продукт: ${delivery['product_name'] ?? 'Не указан'}\n'
                        'Количество: ${delivery['units'] ?? 0} шт.\n'
                        'Сумма: ${delivery['total_price'] ?? 0}',
                      ),
                    ),
                  );
                },
              ),
            ),
    );
  }
}
