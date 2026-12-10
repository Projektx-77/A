import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class DealerPaymentsScreen extends StatefulWidget {
  const DealerPaymentsScreen({Key? key}) : super(key: key);

  @override
  State<DealerPaymentsScreen> createState() => _DealerPaymentsScreenState();
}

class _DealerPaymentsScreenState extends State<DealerPaymentsScreen> {
  List<dynamic> _payments = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadPayments();
  }

  Future<void> _loadPayments() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final payments = await apiService.getShopPayments();
      setState(() {
        _payments = payments;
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
              onRefresh: _loadPayments,
              child: ListView.builder(
                itemCount: _payments.length,
                itemBuilder: (context, index) {
                  final payment = _payments[index];
                  return Card(
                    margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: ListTile(
                      title: Text('Магазин: ${payment['shop_name'] ?? 'Не указан'}'),
                      subtitle: Text(
                        'Сумма: ${payment['amount'] ?? 0}\n'
                        'Тип: ${payment['payment_type'] ?? 'Не указан'}\n'
                        'Дата: ${payment['date'] ?? 'Не указана'}',
                      ),
                    ),
                  );
                },
              ),
            ),
    );
  }
}
