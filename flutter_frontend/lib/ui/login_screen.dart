import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/server_config.dart';
import '../services/auth_service.dart';
import 'server_fields.dart';
import 'theme.dart';
import 'widgets/common.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _server = TextEditingController(
      text: ServerConfig.instance.localUrl ?? ServerConfig.instance.internetUrl ?? '');
  final _serverKey = GlobalKey<ServerUrlFieldState>();
  final _user = TextEditingController();
  final _pass = TextEditingController();
  bool _obscure = true;
  bool _busy = false;

  @override
  void dispose() {
    _server.dispose();
    _user.dispose();
    _pass.dispose();
    super.dispose();
  }

  Future<void> _login() async {
    if (_user.text.trim().isEmpty || _pass.text.isEmpty) {
      showMessage(context, 'Введите логин и пароль', error: true);
      return;
    }
    setState(() => _busy = true);
    final check = await _serverKey.currentState!.check();
    if (!mounted) return;
    if (check == null || !check.ok) {
      setState(() => _busy = false);
      showMessage(context, check?.message ?? 'Укажите адрес сервера', error: true);
      return;
    }

    // Адрес с IP из частной сети — локальный, иначе — интернет-адрес
    final host = Uri.parse(check.url).host;
    final isLan = RegExp(r'^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)').hasMatch(host);
    final cfg = ServerConfig.instance;
    await cfg.save(
      internet: isLan ? ServerConfig.keepCurrent : check.url,
      local: isLan ? check.url : ServerConfig.keepCurrent,
    );

    if (!mounted) return;
    final err = await context.read<AuthService>().login(check.url, _user.text.trim(), _pass.text);
    if (!mounted) return;
    setState(() => _busy = false);
    if (err != null) showMessage(context, err, error: true);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Center(
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 18),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(20),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withValues(alpha: 0.08),
                            blurRadius: 16,
                            offset: const Offset(0, 6),
                          ),
                        ],
                      ),
                      child: Image.asset(
                        'assets/logo.png',
                        height: 56,
                        fit: BoxFit.contain,
                      ),
                    ),
                  ),
                  const SizedBox(height: 20),
                  const Text('Торговый', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w800)),
                  const SizedBox(height: 4),
                  const Text('Доставки, оплаты и возвраты — даже без интернета',
                      style: TextStyle(color: AppColors.muted)),
                  const SizedBox(height: 28),
                  ServerUrlField(
                    key: _serverKey,
                    controller: _server,
                    label: 'Адрес сервера',
                    hint: '192.168.1.10:8000',
                  ),
                  const SizedBox(height: 14),
                  TextField(
                    controller: _user,
                    autocorrect: false,
                    textInputAction: TextInputAction.next,
                    decoration: const InputDecoration(labelText: 'Логин', prefixIcon: Icon(Icons.person_outline)),
                  ),
                  const SizedBox(height: 14),
                  TextField(
                    controller: _pass,
                    obscureText: _obscure,
                    onSubmitted: (_) => _login(),
                    decoration: InputDecoration(
                      labelText: 'Пароль',
                      prefixIcon: const Icon(Icons.lock_outline),
                      suffixIcon: IconButton(
                        icon: Icon(_obscure ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                        onPressed: () => setState(() => _obscure = !_obscure),
                      ),
                    ),
                  ),
                  const SizedBox(height: 24),
                  FilledButton(
                    onPressed: _busy ? null : _login,
                    child: _busy
                        ? const SizedBox(
                            width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Text('Войти'),
                  ),
                  const SizedBox(height: 16),
                  const Text(
                    'Первый вход нужен с доступом к серверу. Потом приложение работает оффлайн, '
                    'а данные отправляются автоматически при появлении связи.',
                    textAlign: TextAlign.center,
                    style: TextStyle(color: AppColors.muted, fontSize: 12.5),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
