import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../services/api_service.dart';

class DealersScreen extends StatefulWidget {
  const DealersScreen({Key? key}) : super(key: key);

  @override
  State<DealersScreen> createState() => _DealersScreenState();
}

class _DealersScreenState extends State<DealersScreen> {
  List<dynamic> _dealers = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _loadDealers();
  }

  Future<void> _loadDealers() async {
    setState(() => _isLoading = true);
    try {
      final apiService = Provider.of<ApiService>(context, listen: false);
      final dealers = await apiService.getDealers();
      setState(() {
        _dealers = dealers;
        _isLoading = false;
      });
    } catch (e) {
      setState(() => _isLoading = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Ошибка загрузки дилеров: $e')),
      );
    }
  }

  Future<void> _showAddDealerDialog() async {
    final nameController = TextEditingController();
    final cityController = TextEditingController();
    final phoneController = TextEditingController();
    final percentageController = TextEditingController(text: '0');

    return showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Добавить дилера'),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: nameController,
                decoration: const InputDecoration(labelText: 'Название'),
              ),
              TextField(
                controller: cityController,
                decoration: const InputDecoration(labelText: 'Город'),
              ),
              TextField(
                controller: phoneController,
                decoration: const InputDecoration(labelText: 'Телефон'),
                keyboardType: TextInputType.phone,
              ),
              TextField(
                controller: percentageController,
                decoration: const InputDecoration(labelText: 'Процент'),
                keyboardType: TextInputType.number,
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Отмена'),
          ),
          ElevatedButton(
            onPressed: () async {
              try {
                final apiService = Provider.of<ApiService>(context, listen: false);
                await apiService.createDealer({
                  'name': nameController.text,
                  'city': cityController.text,
                  'phone': phoneController.text,
                  'percentage': double.tryParse(percentageController.text) ?? 0,
                });
                Navigator.pop(context);
                _loadDealers();
              } catch (e) {
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text('Ошибка создания дилера: $e')),
                );
              }
            },
            child: const Text('Сохранить'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _loadDealers,
              child: ListView.builder(
                itemCount: _dealers.length,
                itemBuilder: (context, index) {
                  final dealer = _dealers[index];
                  return Card(
                    margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                    child: ListTile(
                      title: Text(dealer['name'] ?? 'Без названия'),
                      subtitle: Text(
                        'Город: ${dealer['city'] ?? 'Не указан'}\n'
                        'Телефон: ${dealer['phone'] ?? 'Не указан'}\n'
                        'Процент: ${dealer['percentage'] ?? 0}%',
                      ),
                      trailing: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          IconButton(
                            icon: const Icon(Icons.edit),
                            onPressed: () {
                              // TODO: Implement edit
                            },
                          ),
                          IconButton(
                            icon: const Icon(Icons.delete),
                            onPressed: () async {
                              final confirm = await showDialog<bool>(
                                context: context,
                                builder: (context) => AlertDialog(
                                  title: const Text('Подтверждение'),
                                  content: const Text('Удалить дилера?'),
                                  actions: [
                                    TextButton(
                                      onPressed: () => Navigator.pop(context, false),
                                      child: const Text('Отмена'),
                                    ),
                                    ElevatedButton(
                                      onPressed: () => Navigator.pop(context, true),
                                      child: const Text('Удалить'),
                                    ),
                                  ],
                                ),
                              );
                              if (confirm == true) {
                                try {
                                  final apiService = Provider.of<ApiService>(context, listen: false);
                                  await apiService.deleteDealer(dealer['id']);
                                  _loadDealers();
                                } catch (e) {
                                  ScaffoldMessenger.of(context).showSnackBar(
                                    SnackBar(content: Text('Ошибка удаления: $e')),
                                  );
                                }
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
        onPressed: _showAddDealerDialog,
        child: const Icon(Icons.add),
      ),
    );
  }
}
