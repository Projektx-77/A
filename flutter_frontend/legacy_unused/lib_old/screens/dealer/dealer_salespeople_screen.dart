import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class DealerSalespeopleScreen extends StatefulWidget {
  const DealerSalespeopleScreen({Key? key}) : super(key: key);

  @override
  State<DealerSalespeopleScreen> createState() => _DealerSalespeopleScreenState();
}

class _DealerSalespeopleScreenState extends State<DealerSalespeopleScreen> {
  List<dynamic> _salespeople = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadSalespeople();
  }

  Future<void> _loadSalespeople() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final salespeople = await apiService.getSalespeople();
      setState(() {
        _salespeople = salespeople;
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
              onRefresh: _loadSalespeople,
              child: ListView.builder(
                itemCount: _salespeople.length,
                itemBuilder: (context, index) {
                  final person = _salespeople[index];
                  return Card(
                    margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: ListTile(
                      title: Text(person['name'] ?? 'Без названия'),
                      subtitle: Text('Телефон: ${person['phone'] ?? 'Не указан'}'),
                    ),
                  );
                },
              ),
            ),
    );
  }
}
