import 'package:flutter/material.dart';

import '../theme.dart';

class PickItem<T> {
  final T value;
  final String title;
  final String? subtitle;
  final String? trailing;
  final Color? trailingColor;
  final String? group;
  const PickItem(this.value, this.title, {this.subtitle, this.trailing, this.trailingColor, this.group});
}

/// Выбор из списка с поиском и фильтром по группе (например, категории товара).
Future<T?> pickFromList<T>(
  BuildContext context, {
  required String title,
  required List<PickItem<T>> items,
  String emptyText = 'Ничего нет',
}) {
  return showModalBottomSheet<T>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    builder: (_) => FractionallySizedBox(
      heightFactor: 0.88,
      child: _PickSheet<T>(title: title, items: items, emptyText: emptyText),
    ),
  );
}

class _PickSheet<T> extends StatefulWidget {
  const _PickSheet({super.key, required this.title, required this.items, required this.emptyText});
  final String title;
  final List<PickItem<T>> items;
  final String emptyText;

  @override
  State<_PickSheet<T>> createState() => _PickSheetState<T>();
}

class _PickSheetState<T> extends State<_PickSheet<T>> {
  String _q = '';
  String? _group;

  @override
  Widget build(BuildContext context) {
    final groups = widget.items.map((e) => e.group).whereType<String>().where((g) => g.isNotEmpty).toSet().toList()
      ..sort();
    final q = _q.toLowerCase();
    final list = widget.items.where((e) {
      if (_group != null && e.group != _group) return false;
      if (q.isEmpty) return true;
      return e.title.toLowerCase().contains(q) || (e.subtitle ?? '').toLowerCase().contains(q);
    }).toList();

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 12),
          child: Row(children: [
            Text(widget.title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
          ]),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: TextField(
            autofocus: false,
            decoration: const InputDecoration(
              hintText: 'Поиск',
              prefixIcon: Icon(Icons.search),
              fillColor: AppColors.bg,
            ),
            onChanged: (v) => setState(() => _q = v),
          ),
        ),
        if (groups.length > 1)
          SizedBox(
            height: 48,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
              children: [
                _chip('Все', _group == null, () => setState(() => _group = null)),
                for (final g in groups) _chip(g, _group == g, () => setState(() => _group = g)),
              ],
            ),
          ),
        const SizedBox(height: 8),
        Expanded(
          child: list.isEmpty
              ? Center(child: Text(widget.emptyText, style: const TextStyle(color: AppColors.muted)))
              : ListView.separated(
                  itemCount: list.length,
                  separatorBuilder: (_, __) => const Divider(indent: 20, endIndent: 20),
                  itemBuilder: (_, i) {
                    final e = list[i];
                    return ListTile(
                      contentPadding: const EdgeInsets.symmetric(horizontal: 20, vertical: 2),
                      title: Text(e.title, style: const TextStyle(fontWeight: FontWeight.w600)),
                      subtitle: e.subtitle == null
                          ? null
                          : Text(e.subtitle!, style: const TextStyle(color: AppColors.muted, fontSize: 12.5)),
                      trailing: e.trailing == null
                          ? null
                          : Text(e.trailing!,
                              style: TextStyle(
                                  fontWeight: FontWeight.w600, color: e.trailingColor ?? AppColors.text, fontSize: 13)),
                      onTap: () => Navigator.pop(context, e.value),
                    );
                  },
                ),
        ),
      ],
    );
  }

  Widget _chip(String text, bool selected, VoidCallback onTap) => Padding(
        padding: const EdgeInsets.only(right: 8),
        child: ChoiceChip(label: Text(text), selected: selected, onSelected: (_) => onTap()),
      );
}

/// Поле-кнопка «выбрать …» в форме.
class PickerField extends StatelessWidget {
  const PickerField({
    super.key,
    required this.label,
    required this.value,
    required this.onTap,
    this.subtitle,
    this.icon,
    this.enabled = true,
  });
  final String label;
  final String? value;
  final String? subtitle;
  final IconData? icon;
  final VoidCallback onTap;
  final bool enabled;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: enabled ? onTap : null,
      borderRadius: BorderRadius.circular(14),
      child: InputDecorator(
        decoration: InputDecoration(
          labelText: label,
          prefixIcon: icon == null ? null : Icon(icon),
          suffixIcon: const Icon(Icons.expand_more),
          enabled: enabled,
        ),
        isEmpty: value == null,
        child: value == null
            ? const SizedBox(height: 20)
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(value!, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 16)),
                  if (subtitle != null)
                    Text(subtitle!, style: const TextStyle(color: AppColors.muted, fontSize: 12.5)),
                ],
              ),
      ),
    );
  }
}
