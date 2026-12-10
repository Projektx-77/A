import 'package:flutter/material.dart';
import '../../../core/theme/app_theme.dart';

/// Phone Data screen for replication
class SalespersonPhoneDataScreen extends StatelessWidget {
  const SalespersonPhoneDataScreen({Key? key}) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Данные с телефона'),
        automaticallyImplyLeading: false,
      ),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(
                Icons.phone_android_rounded,
                size: 64,
                color: AppTheme.primaryColor,
              ),
              const SizedBox(height: 16),
              const Text(
                'Репликация данных',
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Данные с телефона будут отображены здесь',
                textAlign: TextAlign.center,
                style: TextStyle(color: AppTheme.lightTextSecondary),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
