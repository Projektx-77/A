import 'package:decimal/decimal.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/models.dart';
import '../../services/data_store.dart';
import '../format.dart';
import '../theme.dart';
import '../widgets/common.dart';

/// Создание/редактирование магазина — полностью оффлайн.
/// Код (M-00001…) присвоит сервер при синхронизации; до этого магазин
/// виден с временным именем и клиентским uuid.
class ShopFormScreen extends StatefulWidget {
  const ShopFormScreen({super.key, this.shop});
  final Shop? shop;

  @override
  State<ShopFormScreen> createState() => _ShopFormScreenState();
}

class _ShopFormScreenState extends State<ShopFormScreen> {
  late final _name = TextEditingController(text: widget.shop?.name ?? '');
  late final _owner = TextEditingController(text: widget.shop?.owner ?? '');
  late final _phone = TextEditingController(text: widget.shop?.phone ?? '');
  late final _code = TextEditingController(text: widget.shop?.code ?? '');
  late final _location = TextEditingController(text: widget.shop?.location ?? '');
  late final _debt = TextEditingController(
      text: widget.shop == null ? '' : widget.shop!.initialDebt.toString());
  bool _saving = false;

  bool get _isNew => widget.shop == null;

  @override
  void dispose() {
    for (final c in [_name, _owner, _phone, _code, _location, _debt]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _save() async {
    final debt = _debt.text.trim().isEmpty ? Decimal.zero : parseDecimal(_debt.text);
    if (debt == null) {
      showMessage(context, 'Начальный долг: неверное число', error: true);
      return;
    }
    setState(() => _saving = true);
    final err = await context.read<DataStore>().saveShop(
          existing: widget.shop,
          name: _name.text,
          owner: _owner.text,
          phone: _phone.text,
          code: _code.text,
          location: _location.text,
          initialDebt: debt,
        );
    if (!mounted) return;
    setState(() => _saving = false);
    if (err != null) {
      showMessage(context, err, error: true);
    } else {
      Navigator.pop(context);
    }
  }

  @override
  Widget build(BuildContext context) {
    final local = widget.shop?.isLocal ?? true;
    return Scaffold(
      appBar: AppBar(title: Text(_isNew ? 'Новый магазин' : 'Магазин')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
        children: [
          if (local)
            const Padding(
              padding: EdgeInsets.only(bottom: 12),
              child: Panel(
                padding: EdgeInsets.all(12),
                child: Row(children: [
                  Icon(Icons.cloud_off_outlined, color: AppColors.muted, size: 18),
                  SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'Магазин сохранится на телефоне и отправится на сервер при синхронизации. Код присвоит сервер.',
                      style: TextStyle(color: AppColors.muted, fontSize: 12.5),
                    ),
                  ),
                ]),
              ),
            ),
          TextField(controller: _name, decoration: const InputDecoration(labelText: 'Название *')),
          const SizedBox(height: 12),
          TextField(controller: _owner, decoration: const InputDecoration(labelText: 'Владелец')),
          const SizedBox(height: 12),
          TextField(
            controller: _phone,
            decoration: const InputDecoration(labelText: 'Телефон *'),
            keyboardType: TextInputType.phone,
          ),
          const SizedBox(height: 12),
          TextField(controller: _code, decoration: const InputDecoration(labelText: 'Код (необязательно)')),
          const SizedBox(height: 12),
          TextField(controller: _location, decoration: const InputDecoration(labelText: 'Адрес / расположение')),
          const SizedBox(height: 12),
          TextField(
            controller: _debt,
            decoration: const InputDecoration(labelText: 'Начальный долг, TMT'),
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
          ),
          const SizedBox(height: 20),
          FilledButton(
            onPressed: _saving ? null : _save,
            child: Text(_isNew ? 'Создать магазин' : 'Сохранить'),
          ),
        ],
      ),
    );
  }
}
