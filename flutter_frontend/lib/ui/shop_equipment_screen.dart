import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/models.dart';
import '../../services/data_store.dart';
import 'theme.dart';
import 'widgets/common.dart';

void _toast(ScaffoldMessengerState messenger, String text) {
  messenger
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(
      content: Text(text),
      backgroundColor: AppColors.danger,
      duration: const Duration(seconds: 5),
    ));
}

/// Полки и холодильники магазина — оффлайн CRUD.
/// Магазин удаляет только дилер; здесь — полки и холодильники.
class ShopEquipmentScreen extends StatelessWidget {
  const ShopEquipmentScreen({super.key, required this.shop});
  final Shop shop;

  @override
  Widget build(BuildContext context) {
    final store = context.watch<DataStore>();
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: Text(shop.name, maxLines: 1, overflow: TextOverflow.ellipsis),
          bottom: const TabBar(tabs: [Tab(text: 'Полки'), Tab(text: 'Холодильники')]),
        ),
        floatingActionButton: FloatingActionButton.extended(
          onPressed: () => _chooseKind(context),
          icon: const Icon(Icons.add),
          label: const Text('Добавить'),
        ),
        body: TabBarView(
          children: [
            _ShelfTab(shop: shop, items: store.shelvesOfShop(shop)),
            _FridgeTab(shop: shop, items: store.fridgesOfShop(shop)),
          ],
        ),
      ),
    );
  }

  void _chooseKind(BuildContext context) {
    showModalBottomSheet(
      context: context,
      builder: (c) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.inventory_2_outlined),
              title: const Text('Полка', style: TextStyle(fontWeight: FontWeight.w600)),
              subtitle: const Text('Название и количество'),
              onTap: () {
                Navigator.pop(c);
                _editShelf(context, null);
              },
            ),
            ListTile(
              leading: const Icon(Icons.kitchen_outlined),
              title: const Text('Холодильник', style: TextStyle(fontWeight: FontWeight.w600)),
              subtitle: const Text('Количество и описание'),
              onTap: () {
                Navigator.pop(c);
                _editFridge(context, null);
              },
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _editShelf(BuildContext context, ShopShelf? shelf) async {
    final store = context.read<DataStore>();
    final messenger = ScaffoldMessenger.of(context);
    final name = TextEditingController(text: shelf?.name ?? '');
    final qty = TextEditingController(text: '${shelf?.quantity ?? 1}');
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(shelf == null ? 'Новая полка' : 'Полка'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: name, decoration: const InputDecoration(labelText: 'Название')),
            TextField(
              controller: qty,
              decoration: const InputDecoration(labelText: 'Количество'),
              keyboardType: TextInputType.number,
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Отмена')),
          FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Сохранить')),
        ],
      ),
    );
    final nameText = name.text.trim();
    final qtyText = int.tryParse(qty.text.trim()) ?? 0;
    name.dispose();
    qty.dispose();
    if (ok != true) return;
    final err = await store.saveShelf(
          existing: shelf,
          shop: shop,
          name: nameText,
          quantity: qtyText,
        );
    if (err != null) _toast(messenger, err);
  }

  Future<void> _editFridge(BuildContext context, ShopFridge? fridge) async {
    final store = context.read<DataStore>();
    final messenger = ScaffoldMessenger.of(context);
    final qty = TextEditingController(text: '${fridge?.quantity ?? 1}');
    final desc = TextEditingController(text: fridge?.description ?? '');
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(fridge == null ? 'Новый холодильник' : 'Холодильник'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: qty,
              decoration: const InputDecoration(labelText: 'Количество'),
              keyboardType: TextInputType.number,
            ),
            TextField(controller: desc, decoration: const InputDecoration(labelText: 'Описание')),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Отмена')),
          FilledButton(onPressed: () => Navigator.pop(c, true), child: const Text('Сохранить')),
        ],
      ),
    );
    final qtyText = int.tryParse(qty.text.trim()) ?? 0;
    final descText = desc.text.trim();
    qty.dispose();
    desc.dispose();
    if (ok != true) return;
    final err = await store.saveFridge(
          existing: fridge,
          shop: shop,
          quantity: qtyText,
          description: descText,
        );
    if (err != null) _toast(messenger, err);
  }
}

class _ShelfTab extends StatelessWidget {
  const _ShelfTab({required this.shop, required this.items});
  final Shop shop;
  final List<ShopShelf> items;

  @override
  Widget build(BuildContext context) {
    final screen = context.findAncestorWidgetOfExactType<ShopEquipmentScreen>()!;
    if (items.isEmpty) {
      return const EmptyState(icon: Icons.inventory_2_outlined, text: 'Полок нет');
    }
    return ListView.separated(
      padding: const EdgeInsets.all(16),
      itemCount: items.length,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (_, i) {
        final s = items[i];
        return Card(
          child: ListTile(
            leading: const TypeBadge(color: AppColors.entity, icon: Icons.inventory_2_outlined, size: 36),
            title: Text(s.name, style: const TextStyle(fontWeight: FontWeight.w600)),
            subtitle: Text('${s.quantity} шт', style: const TextStyle(color: AppColors.muted)),
            trailing: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                IconButton(
                  icon: const Icon(Icons.edit_outlined),
                  onPressed: () => screen._editShelf(context, s),
                ),
                IconButton(
                  icon: const Icon(Icons.delete_outline, color: AppColors.danger),
                  onPressed: () => _confirmDelete(context, s),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Future<void> _confirmDelete(BuildContext context, ShopShelf shelf) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text('Удалить полку «${shelf.name}»?'),
        content: const Text('Изменение отправится на сервер при синхронизации.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Отмена')),
          TextButton(onPressed: () => Navigator.pop(c, true), child: const Text('Удалить')),
        ],
      ),
    );
    if (ok == true && context.mounted) {
      await context.read<DataStore>().deleteShelf(shelf, shop);
    }
  }
}

class _FridgeTab extends StatelessWidget {
  const _FridgeTab({required this.shop, required this.items});
  final Shop shop;
  final List<ShopFridge> items;

  @override
  Widget build(BuildContext context) {
    final screen = context.findAncestorWidgetOfExactType<ShopEquipmentScreen>()!;
    if (items.isEmpty) {
      return const EmptyState(icon: Icons.kitchen_outlined, text: 'Холодильников нет');
    }
    return ListView.separated(
      padding: const EdgeInsets.all(16),
      itemCount: items.length,
      separatorBuilder: (_, __) => const SizedBox(height: 8),
      itemBuilder: (_, i) {
        final f = items[i];
        return Card(
          child: ListTile(
            leading: const TypeBadge(color: AppColors.entity, icon: Icons.kitchen_outlined, size: 36),
            title: Text('${f.quantity} шт', style: const TextStyle(fontWeight: FontWeight.w600)),
            subtitle: Text(f.description.isEmpty ? 'Холодильник' : f.description,
                style: const TextStyle(color: AppColors.muted)),
            trailing: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                IconButton(
                  icon: const Icon(Icons.edit_outlined),
                  onPressed: () => screen._editFridge(context, f),
                ),
                IconButton(
                  icon: const Icon(Icons.delete_outline, color: AppColors.danger),
                  onPressed: () => _confirmDelete(context, f),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Future<void> _confirmDelete(BuildContext context, ShopFridge fridge) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (c) => AlertDialog(
        title: const Text('Удалить холодильник?'),
        content: const Text('Изменение отправится на сервер при синхронизации.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c, false), child: const Text('Отмена')),
          TextButton(onPressed: () => Navigator.pop(c, true), child: const Text('Удалить')),
        ],
      ),
    );
    if (ok == true && context.mounted) {
      await context.read<DataStore>().deleteFridge(fridge, shop);
    }
  }
}
