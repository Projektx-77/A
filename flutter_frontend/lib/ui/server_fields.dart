import 'package:flutter/material.dart';

import '../core/server_config.dart';
import 'theme.dart';

/// Поле адреса сервера с кнопкой «Проверить».
/// Адрес считается рабочим, только если по нему ответил наш Django (/api/health/).
class ServerUrlField extends StatefulWidget {
  const ServerUrlField({
    super.key,
    required this.controller,
    required this.label,
    required this.hint,
    this.onChecked,
  });

  final TextEditingController controller;
  final String label;
  final String hint;
  final ValueChanged<ServerCheck>? onChecked;

  @override
  State<ServerUrlField> createState() => ServerUrlFieldState();
}

class ServerUrlFieldState extends State<ServerUrlField> {
  ServerCheck? _result;
  bool _checking = false;

  ServerCheck? get result => _result;

  @override
  void initState() {
    super.initState();
    widget.controller.addListener(_onEdit);
  }

  @override
  void dispose() {
    widget.controller.removeListener(_onEdit);
    super.dispose();
  }

  void _onEdit() {
    if (_result != null) setState(() => _result = null);
  }

  Future<ServerCheck?> check() async {
    if (widget.controller.text.trim().isEmpty) return null;
    setState(() => _checking = true);
    final r = await ServerConfig.check(widget.controller.text);
    if (!mounted) return r;
    setState(() {
      _checking = false;
      _result = r;
    });
    if (r.ok && widget.controller.text != r.url) {
      widget.controller.removeListener(_onEdit);
      widget.controller.text = r.url;
      widget.controller.addListener(_onEdit);
    }
    widget.onChecked?.call(r);
    return r;
  }

  @override
  Widget build(BuildContext context) {
    final r = _result;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextField(
          controller: widget.controller,
          keyboardType: TextInputType.url,
          autocorrect: false,
          decoration: InputDecoration(
            labelText: widget.label,
            hintText: widget.hint,
            prefixIcon: const Icon(Icons.dns_outlined),
            suffixIcon: Padding(
              padding: const EdgeInsets.only(right: 6),
              child: _checking
                  ? const Padding(
                      padding: EdgeInsets.all(14),
                      child: SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)),
                    )
                  : TextButton(onPressed: check, child: const Text('Проверить')),
            ),
          ),
        ),
        if (r != null)
          Padding(
            padding: const EdgeInsets.only(top: 6, left: 4),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(r.ok ? Icons.check_circle : Icons.error_outline,
                    size: 16, color: r.ok ? AppColors.success : AppColors.danger),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(r.message,
                      style: TextStyle(fontSize: 12.5, color: r.ok ? AppColors.success : AppColors.danger)),
                ),
              ],
            ),
          ),
      ],
    );
  }
}
