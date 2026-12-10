import 'package:decimal/decimal.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../core/models.dart';
import '../../services/data_store.dart';
import '../format.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/pickers.dart';

final _amountFormatter = FilteringTextInputFormatter.allow(RegExp(r'^\d*[.,]?\d{0,2}'));

Widget _methodSelector(PayMethod value, ValueChanged<PayMethod> onChanged) => SegmentedButton<PayMethod>(
      segments: [
        for (final m in PayMethod.values) ButtonSegment(value: m, label: Text(m.label)),
      ],
      selected: {value},
      showSelectedIcon: false,
      onSelectionChanged: (s) => onChanged(s.first),
    );

Widget _errorBox(String text) => Container(
      margin: const EdgeInsets.only(top: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppColors.danger.withValues(alpha: 0.08),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Text(text, style: const TextStyle(color: AppColors.danger)),
    );

/// Оплата от магазина (ShopPayment).
class PaymentFormScreen extends StatefulWidget {
  const PaymentFormScreen({super.key, this.shop});
  final Shop? shop;

  @override
  State<PaymentFormScreen> createState() => _PaymentFormScreenState();
}

class _PaymentFormScreenState extends State<PaymentFormScreen> {
  Shop? _shop;
  PayMethod _method = PayMethod.cash;
  final _amount = TextEditingController();
  final _desc = TextEditingController();
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _shop = widget.shop;
    _amount.addListener(() => setState(() => _error = null));
  }

  @override
  void dispose() {
    _amount.dispose();
    _desc.dispose();
    super.dispose();
  }

  Future<void> _pickShop() async {
    final s = context.read<DataStore>();
    final v = await pickFromList<Shop>(
      context,
      title: 'Магазин',
      emptyText: 'Нет магазинов. Синхронизируйте данные',
      items: [
        for (final sh in s.shops)
          PickItem(sh, sh.name,
              subtitle: [if (sh.code.isNotEmpty) sh.code, if (sh.phone.isNotEmpty) sh.phone].join(' · '),
              trailing: money(s.balanceOf(sh)),
              trailingColor: s.balanceOf(sh) > Decimal.zero ? AppColors.danger : AppColors.success),
      ],
    );
    if (v != null) setState(() => _shop = v);
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    final err = await context.read<DataStore>().saveShopPayment(
          shop: _shop,
          amount: parseDecimal(_amount.text),
          method: _method,
          description: _desc.text.trim(),
        );
    if (!mounted) return;
    setState(() {
      _saving = false;
      _error = err;
    });
    if (err == null) {
      showMessage(context, 'Оплата сохранена. Отправится на сервер автоматически');
      Navigator.pop(context, true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<DataStore>();
    final balance = _shop == null ? null : s.balanceOf(_shop!);
    final amount = parseDecimal(_amount.text) ?? Decimal.zero;

    return Scaffold(
      appBar: AppBar(title: const Text('Оплата от магазина')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 120),
          children: [
            PickerField(
              label: 'Магазин',
              icon: Icons.storefront_outlined,
              value: _shop?.name,
              onTap: _pickShop,
            ),
            if (balance != null) ...[
              const SizedBox(height: 12),
              Panel(
                child: Column(children: [
                  InfoLine(
                    balance >= Decimal.zero ? 'Долг магазина' : 'Переплата магазина',
                    money(balance.abs()),
                    valueColor: balance > Decimal.zero ? AppColors.danger : AppColors.success,
                    bold: true,
                  ),
                  if (amount > Decimal.zero)
                    InfoLine('После оплаты', money(balance - amount),
                        valueColor: balance - amount > Decimal.zero ? AppColors.danger : AppColors.success),
                ]),
              ),
            ],
            const SectionTitle('Сумма'),
            TextField(
              controller: _amount,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              inputFormatters: [_amountFormatter],
              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700),
              decoration: const InputDecoration(hintText: '0.00', suffixText: currency),
            ),
            if (balance != null && balance > Decimal.zero) ...[
              const SizedBox(height: 8),
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton(
                  onPressed: () => _amount.text = balance.toStringAsFixed(2),
                  child: Text('Весь долг: ${money(balance)}'),
                ),
              ),
            ],
            const SectionTitle('Способ оплаты'),
            _methodSelector(_method, (m) => setState(() => _method = m)),
            const SizedBox(height: 16),
            TextField(
              controller: _desc,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'Комментарий (необязательно)'),
            ),
            if (_error != null) _errorBox(_error!),
          ],
        ),
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppColors.payment),
            onPressed: _saving ? null : _save,
            child: Text(_saving ? 'Сохранение…' : 'Принять оплату'),
          ),
        ),
      ),
    );
  }
}

/// Передача денег дилеру (SalespersonDealerPayment).
class DealerPaymentScreen extends StatefulWidget {
  const DealerPaymentScreen({super.key});

  @override
  State<DealerPaymentScreen> createState() => _DealerPaymentScreenState();
}

class _DealerPaymentScreenState extends State<DealerPaymentScreen> {
  PayMethod _method = PayMethod.cash;
  String _cardDestination = 'bank';
  final _amount = TextEditingController();
  final _desc = TextEditingController();
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _amount.addListener(() => setState(() => _error = null));
  }

  @override
  void dispose() {
    _amount.dispose();
    _desc.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    final err = await context.read<DataStore>().saveDealerPayment(
          amount: parseDecimal(_amount.text),
          method: _method,
          cardDestination: _cardDestination,
          description: _desc.text.trim(),
        );
    if (!mounted) return;
    setState(() {
      _saving = false;
      _error = err;
    });
    if (err == null) {
      showMessage(context, 'Сохранено. Отправится на сервер автоматически');
      Navigator.pop(context, true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<DataStore>();
    final available = s.money(_method);

    return Scaffold(
      appBar: AppBar(title: const Text('Передать деньги дилеру')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 120),
          children: [
            Panel(
              child: Column(children: [
                if ((s.me?.dealerName ?? '').isNotEmpty) InfoLine('Дилер', s.me!.dealerName, bold: true),
                for (final m in PayMethod.values)
                  InfoLine('У меня · ${m.label}', money(s.money(m)),
                      valueColor: m == _method ? AppColors.primary : null, bold: m == _method),
              ]),
            ),
            const SectionTitle('Способ'),
            _methodSelector(_method, (m) => setState(() {
                  _method = m;
                  _error = null;
                })),
            if (_method == PayMethod.card) ...[
              const SizedBox(height: 12),
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'bank', label: Text('На счёт дилера')),
                  ButtonSegment(value: 'card', label: Text('На карту дилера')),
                ],
                selected: {_cardDestination},
                showSelectedIcon: false,
                onSelectionChanged: (v) => setState(() => _cardDestination = v.first),
              ),
            ],
            const SectionTitle('Сумма'),
            TextField(
              controller: _amount,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              inputFormatters: [_amountFormatter],
              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w700),
              decoration: InputDecoration(hintText: '0.00', suffixText: currency, helperText: 'Доступно: ${money(available)}'),
            ),
            if (available > Decimal.zero)
              Align(
                alignment: Alignment.centerLeft,
                child: TextButton(
                  onPressed: () => _amount.text = available.toStringAsFixed(2),
                  child: Text('Всё: ${money(available)}'),
                ),
              ),
            const SizedBox(height: 8),
            TextField(
              controller: _desc,
              maxLines: 2,
              decoration: const InputDecoration(labelText: 'Комментарий (необязательно)'),
            ),
            if (_error != null) _errorBox(_error!),
          ],
        ),
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: FilledButton(
            style: FilledButton.styleFrom(backgroundColor: AppColors.dealer),
            onPressed: _saving ? null : _save,
            child: Text(_saving ? 'Сохранение…' : 'Передать'),
          ),
        ),
      ),
    );
  }
}
