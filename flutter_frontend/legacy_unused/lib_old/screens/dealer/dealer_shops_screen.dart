import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class DealerShopsScreen extends StatefulWidget {
  const DealerShopsScreen({Key? key}) : super(key: key);

  @override
  State<DealerShopsScreen> createState() => _DealerShopsScreenState();
}

class _DealerShopsScreenState extends State<DealerShopsScreen> {
  List<dynamic> _shops = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadShops();
  }

  Future<void> _loadShops() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final shops = await apiService.getShops();
      setState(() {
        _shops = shops;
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
              onRefresh: _loadShops,
              child: ListView.builder(
                itemCount: _shops.length,
                itemBuilder: (context, index) {
                  final shop = _shops[index];
                  return Card(
                    margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: ListTile(
                      title: Text(shop['name'] ?? 'Без названия'),
                      subtitle: Text(
                        'Код: ${shop['coa_code'] ?? 'Не указан'}\n'
                        'Адрес: ${shop['address'] ?? 'Не указан'}\n'
                        'Телефон: ${shop['phone'] ?? 'Не указан'}',
                      ),
                    ),
                  );
                },
              ),
            ),
    );
  }
}
