import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class SalespeopleScreen extends StatefulWidget {
  const SalespeopleScreen({Key? key}) : super(key: key);

  @override
  State<SalespeopleScreen> createState() => _SalespeopleScreenState();
}

class _SalespeopleScreenState extends State<SalespeopleScreen> {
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
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Ошибка загрузки реализаторов: $e')),
      );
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
                      subtitle: Text('Дилер: ${person['dealer_name'] ?? 'Не указан'}'),
                      trailing: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          IconButton(
                            icon: const Icon(Icons.edit),
                            onPressed: () {},
                          ),
                          IconButton(
                            icon: const Icon(Icons.delete),
                            onPressed: () async {
                              try {
                                final apiService = Provider.of<ApiService>(context, listen: false);
                                await apiService.deleteSalesperson(person['id']);
                                _loadSalespeople();
                              } catch (e) {
                                ScaffoldMessenger.of(context).showSnackBar(
                                  SnackBar(content: Text('Ошибка удаления: $e')),
                                );
                              }
                            },
                          ),
                        ],
                      ),
                    ),
                  );
                },
              ),
            ),
      floatingActionButton: FloatingActionButton(
        onPressed: () {
          // TODO: Implement add salesperson
        },
        child: const Icon(Icons.add),
      ),
    );
  }
}
