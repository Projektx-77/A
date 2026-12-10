import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class ReturnsScreen extends StatefulWidget {
  const ReturnsScreen({Key? key}) : super(key: key);

  @override
  State<ReturnsScreen> createState() => _ReturnsScreenState();
}

class _ReturnsScreenState extends State<ReturnsScreen> {
  List<dynamic> _returns = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadReturns();
  }

  Future<void> _loadReturns() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final returns = await apiService.getShopReturns();
      setState(() {
        _returns = returns;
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
          : ListView.builder(
              itemCount: _returns.length,
              itemBuilder: (context, index) {
                final returnItem = _returns[index];
                return Card(
                  margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  child: ListTile(
                    title: Text('Магазин: ${returnItem['shop_name'] ?? 'Не указан'}'),
                    subtitle: Text(
                      'Продукт: ${returnItem['product_name'] ?? 'Не указан'}\n'
                      'Количество: ${returnItem['units'] ?? 0} шт.\n'
                      'Сумма: ${returnItem['total_price'] ?? 0}',
                    ),
                  ),
                );
              },
            ),
    );
  }
}
