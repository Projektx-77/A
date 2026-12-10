import 'package:decimal/decimal.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../core/calc.dart';
import '../../core/models.dart';
import '../../services/data_store.dart';
import '../format.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/pickers.dart';

/// Одна форма для четырёх операций с товаром:
/// доставка в магазин, возврат из магазина, товар со склада в машину, возврат с машины на склад.
class TradeFormScreen extends StatefulWidget {
  const TradeFormScreen({super.key, required this.type, this.shop});
  final OpType type;
  final Shop? shop;

  @override
  State<TradeFormScreen> createState() => _TradeFormScreenState();
}

class _TradeFormScreenState extends State<TradeFormScreen> {
  Shop? _shop;
  Warehouse? _warehouse;
  Product? _product;

  final _units = TextEditingController();
  final _kg = TextEditingController();
  final _blocks = TextEditingController();
  final _boxes = TextEditingController();
  final _discount = TextEditingController();

  bool _saving = false;
  String? _error;

  bool get _isShop => widget.type == OpType.shopDelivery || widget.type == OpType.shopReturn;
  bool get _usesVehicleStock => widget.type == OpType.shopDelivery || widget.type == OpType.vehicleReturn;

  @override
  void initState() {
    super.initState();
    _shop = widget.shop;
    final store = context.read<DataStore>();
    if (!_isShop && store.warehouses.length == 1) _warehouse = store.warehouses.first;
    for (final c in [_units, _kg, _blocks, _boxes, _discount]) {
      c.addListener(() => setState(() => _error = null));
    }
  }

  @override
  void dispose() {
    for (final c in [_units, _kg, _blocks, _boxes, _discount]) {
      c.dispose();
    }
    super.dispose();
  }

  Qty get _qty => Qty(
        units: int.tryParse(_units.text.trim()) ?? 0,
        kg: parseDecimal(_kg.text) ?? Decimal.zero,
        blocks: int.tryParse(_blocks.text.trim()) ?? 0,
        boxes: int.tryParse(_boxes.text.trim()) ?? 0,
      );

  Decimal get _disc => parseDecimal(_discount.text) ?? Decimal.zero;

  String get _title => switch (widget.type) {
        OpType.shopDelivery => 'Доставка в магазин',
        OpType.shopReturn => 'Возврат из магазина',
        OpType.vehicleDelivery => 'Товар со склада в машину',
        OpType.vehicleReturn => 'Возврат с машины на склад',
        _ => widget.type.label,
      };

  Qty? _stockFor(DataStore s, Product p) {
    if (_usesVehicleStock || widget.type == OpType.shopReturn) return s.vehicleStock(p.id);
    if (widget.type == OpType.vehicleDelivery && _warehouse != null) return s.warehouseStock(_warehouse!.id, p.id);
    return null;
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

  Future<void> _pickWarehouse() async {
    final s = context.read<DataStore>();
    final v = await pickFromList<Warehouse>(
      context,
      title: 'Склад',
      items: [for (final w in s.warehouses) PickItem(w, w.name)],
    );
    if (v != null) setState(() => _warehouse = v);
  }

  Future<void> _pickProduct() async {
    final s = context.read<DataStore>();
    List<Product> products;
    if (_usesVehicleStock) {
      products = s.vehicleProducts().map((e) => e.$1).toList();
    } else if (widget.type == OpType.vehicleDelivery) {
      if (_warehouse == null) {
        showMessage(context, 'Сначала выберите склад', error: true);
        return;
      }
      products = s.warehouseProducts(_warehouse!.id).map((e) => e.$1).toList();
    } else {
      products = s.products;
    }
    final v = await pickFromList<Product>(
      context,
      title: 'Товар',
      emptyText: _usesVehicleStock
          ? 'В машине нет товара'
          : widget.type == OpType.vehicleDelivery
              ? 'На складе нет товара'
              : 'Нет товаров',
      items: [
        for (final p in products)
          PickItem(p, p.name,
              group: p.categoryName,
              subtitle: _priceText(p),
              trailing: _stockFor(s, p) == null ? null : qtyText(_stockFor(s, p)!)),
      ],
    );
    if (v != null) {
      setState(() {
        _product = v;
        // Поля, которые для товара запрещены, очищаем
        if (Calc.isUnitOnly(v)) _kg.clear();
        if (Calc.isWeightOnly(v)) _units.clear();
        if (!Calc.hasBlockSettings(v)) _blocks.clear();
        if (!Calc.hasBoxSettings(v)) _boxes.clear();
      });
    }
  }

  String _priceText(Product p) {
    final parts = <String>[
      if ((p.pricePerUnit ?? Decimal.zero) > Decimal.zero) '${money(p.pricePerUnit!, withCurrency: false)} / шт',
      if ((p.pricePerKg ?? Decimal.zero) > Decimal.zero) '${money(p.pricePerKg!, withCurrency: false)} / кг',
    ];
    return parts.isEmpty ? 'Без цены' : parts.join(' · ');
  }

  Future<void> _save() async {
    final s = context.read<DataStore>();
    if (_product == null) {
      setState(() => _error = 'Выберите товар');
      return;
    }
    setState(() => _saving = true);
    final err = await s.saveTrade(
      widget.type,
      p: _product!,
      q: _qty,
      shop: _isShop ? _shop : null,
      warehouse: _isShop ? null : _warehouse,
      discount: _isShop ? _disc : null,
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
    final p = _product;
    final color = AppColors.of(widget.type);
    final qty = _qty;
    final stock = p == null ? null : _stockFor(s, p);
    final total = p == null ? Decimal.zero : Calc.totalFor(widget.type, p, qty, discount: _isShop ? _disc : null);
    final liveError = p == null || qty.isEmpty ? null : s.checkTrade(widget.type, p: p, q: qty, warehouseId: _warehouse?.id);

    Qty? after;
    if (p != null && stock != null && !qty.isEmpty && liveError == null) {
      after = Calc.adjust(p, stock, qty, decrease: widget.type != OpType.shopReturn);
    }

    return Scaffold(
      appBar: AppBar(title: Text(_title)),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 120),
          children: [
            if (_isShop)
              PickerField(
                label: 'Магазин',
                icon: Icons.storefront_outlined,
                value: _shop?.name,
                subtitle: _shop == null ? null : 'Баланс: ${money(s.balanceOf(_shop!))}',
                onTap: _pickShop,
              )
            else
              PickerField(
                label: 'Склад',
                icon: Icons.warehouse_outlined,
                value: _warehouse?.name,
                onTap: _pickWarehouse,
              ),
            const SizedBox(height: 12),
            PickerField(
              label: 'Товар',
              icon: Icons.inventory_2_outlined,
              value: p?.name,
              subtitle: p == null ? null : '${Calc.productKind(p)} · ${_priceText(p)}',
              onTap: _pickProduct,
            ),
            if (p != null) ...[
              const SizedBox(height: 12),
              _PackingInfo(product: p, stock: stock, stockLabel: _stockLabel),
              const SectionTitle('Количество'),
              _QtyGrid(
                product: p,
                kgScale: widget.type.kgScale,
                units: _units,
                kg: _kg,
                blocks: _blocks,
                boxes: _boxes,
              ),
              if (_isShop) ...[
                const SizedBox(height: 12),
                TextField(
                  controller: _discount,
                  keyboardType: const TextInputType.numberWithOptions(decimal: true),
                  inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[0-9.,]'))],
                  decoration: const InputDecoration(
                    labelText: 'Скидка, %',
                    prefixIcon: Icon(Icons.percent),
                    hintText: '0',
                  ),
                ),
              ],
              const SizedBox(height: 16),
              Panel(
                child: Column(
                  children: [
                    InfoLine('Количество', qtyText(qty)),
                    if (after != null) InfoLine(_afterLabel, qtyText(after)),
                    const Divider(height: 20),
                    InfoLine('Итого', money(total), bold: true, valueColor: color),
                  ],
                ),
              ),
            ],
            if ((_error ?? liveError) != null) ...[
              const SizedBox(height: 12),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AppColors.danger.withValues(alpha: 0.08),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(_error ?? liveError!, style: const TextStyle(color: AppColors.danger)),
              ),
            ],
          ],
        ),
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
          child: FilledButton(
            style: FilledButton.styleFrom(backgroundColor: color),
            onPressed: _saving ? null : _save,
            child: Text(_saving ? 'Сохранение…' : 'Сохранить · ${money(total)}'),
          ),
        ),
      ),
    );
  }

  String get _stockLabel => switch (widget.type) {
        OpType.vehicleDelivery => 'На складе',
        _ => 'В машине',
      };

  String get _afterLabel => switch (widget.type) {
        OpType.shopReturn => 'В машине станет',
        OpType.vehicleDelivery => 'На складе останется',
        _ => 'В машине останется',
      };
}

class _PackingInfo extends StatelessWidget {
  const _PackingInfo({required this.product, required this.stock, required this.stockLabel});
  final Product product;
  final Qty? stock;
  final String stockLabel;

  @override
  Widget build(BuildContext context) {
    final p = product;
    final chips = <String>[
      if (p.unitsInBlock != null) '${p.unitsInBlock} шт в блоке',
      if (p.weightPerBlockKg != null) '${kgText(p.weightPerBlockKg!)} кг в блоке',
      if (p.blocksInBox != null) '${p.blocksInBox} бл в коробке',
      if (p.manualUnitsPerBox != null) '${p.manualUnitsPerBox} шт в коробке'
      else if (p.unitsPerBox != null) '${p.unitsPerBox} шт в коробке',
      if (p.manualWeightPerBox != null) '${kgText(p.manualWeightPerBox!)} кг в коробке'
      else if (p.weightPerBox != null) '${kgText(p.weightPerBox!)} кг в коробке',
    ];
    return Panel(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (stock != null)
            Row(
              children: [
                Text('$stockLabel: ', style: const TextStyle(color: AppColors.muted)),
                Expanded(
                  child: Text(qtyText(stock!),
                      style: const TextStyle(fontWeight: FontWeight.w700), overflow: TextOverflow.ellipsis),
                ),
              ],
            ),
          if (chips.isNotEmpty) ...[
            if (stock != null) const SizedBox(height: 8),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final c in chips)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(color: AppColors.bg, borderRadius: BorderRadius.circular(8)),
                    child: Text(c, style: const TextStyle(fontSize: 12.5, color: AppColors.muted)),
                  ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

class _QtyGrid extends StatelessWidget {
  const _QtyGrid({
    required this.product,
    required this.kgScale,
    required this.units,
    required this.kg,
    required this.blocks,
    required this.boxes,
  });
  final Product product;
  final int kgScale;
  final TextEditingController units, kg, blocks, boxes;

  @override
  Widget build(BuildContext context) {
    final p = product;
    return Column(
      children: [
        Row(children: [
          Expanded(
              child: _QtyField(
                  label: 'Коробки',
                  controller: boxes,
                  enabled: Calc.hasBoxSettings(p),
                  disabledHint: 'нет настроек коробки')),
          const SizedBox(width: 10),
          Expanded(
              child: _QtyField(
                  label: 'Блоки',
                  controller: blocks,
                  enabled: Calc.hasBlockSettings(p),
                  disabledHint: 'нет настроек блока')),
        ]),
        const SizedBox(height: 10),
        Row(children: [
          Expanded(
              child: _QtyField(
                  label: 'Штуки', controller: units, enabled: !Calc.isWeightOnly(p), disabledHint: 'весовой товар')),
          const SizedBox(width: 10),
          Expanded(
              child: _QtyField(
                  label: 'Кг',
                  controller: kg,
                  decimal: true,
                  kgScale: kgScale,
                  enabled: !Calc.isUnitOnly(p),
                  disabledHint: 'штучный товар')),
        ]),
      ],
    );
  }
}

class _QtyField extends StatelessWidget {
  const _QtyField({
    required this.label,
    required this.controller,
    required this.enabled,
    required this.disabledHint,
    this.decimal = false,
    this.kgScale = 3,
  });
  final String label;
  final TextEditingController controller;
  final bool enabled;
  final String disabledHint;
  final bool decimal;
  final int kgScale;

  @override
  Widget build(BuildContext context) {
    return TextField(
      controller: controller,
      enabled: enabled,
      textAlign: TextAlign.center,
      style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
      keyboardType: TextInputType.numberWithOptions(decimal: decimal),
      inputFormatters: [
        decimal
            ? FilteringTextInputFormatter.allow(RegExp('^\\d*[.,]?\\d{0,$kgScale}'))
            : FilteringTextInputFormatter.digitsOnly,
      ],
      decoration: InputDecoration(
        labelText: label,
        hintText: enabled ? '0' : disabledHint,
        hintStyle: const TextStyle(fontSize: 12),
        floatingLabelAlignment: FloatingLabelAlignment.center,
      ),
    );
  }
}
