import 'package:flutter/material.dart';

import '../core/models.dart';

/// Современный минимализм: светлый фон, белые карточки с тонкой рамкой,
/// один акцентный цвет и свой цвет для каждого типа операции.
class AppColors {
  static const bg = Color(0xFFF5F6F8);
  static const surface = Colors.white;
  static const border = Color(0xFFE6E8EC);
  static const text = Color(0xFF14161A);
  static const muted = Color(0xFF6B7280);
  static const primary = Color(0xFF2F5BEA);

  static const delivery = Color(0xFF2F5BEA);
  static const payment = Color(0xFF12A150);
  static const shopReturn = Color(0xFFEA7A1A);
  static const vehicle = Color(0xFF7C4DDB);
  static const warehouse = Color(0xFF0E9AA7);
  static const dealer = Color(0xFFC2410C);
  static const entity = Color(0xFF64748B);

  static const success = Color(0xFF12A150);
  static const warning = Color(0xFFE59A0B);
  static const danger = Color(0xFFDC2626);

  static Color of(OpType t) => switch (t) {
        OpType.shopDelivery => delivery,
        OpType.shopPayment => payment,
        OpType.shopReturn => shopReturn,
        OpType.vehicleDelivery => vehicle,
        OpType.vehicleReturn => warehouse,
        OpType.dealerPayment => dealer,
        OpType.shopSave || OpType.shelfSave || OpType.fridgeSave => entity,
        OpType.shelfDelete || OpType.fridgeDelete => danger,
      };

  static IconData icon(OpType t) => switch (t) {
        OpType.shopDelivery => Icons.local_shipping_outlined,
        OpType.shopPayment => Icons.payments_outlined,
        OpType.shopReturn => Icons.assignment_return_outlined,
        OpType.vehicleDelivery => Icons.move_to_inbox_outlined,
        OpType.vehicleReturn => Icons.warehouse_outlined,
        OpType.dealerPayment => Icons.account_balance_wallet_outlined,
        OpType.shopSave => Icons.storefront_outlined,
        OpType.shelfSave || OpType.shelfDelete => Icons.inventory_2_outlined,
        OpType.fridgeSave || OpType.fridgeDelete => Icons.kitchen_outlined,
      };
}

ThemeData buildTheme() {
  final scheme = ColorScheme.fromSeed(
    seedColor: AppColors.primary,
    primary: AppColors.primary,
    surface: AppColors.surface,
    brightness: Brightness.light,
  );
  final radius = BorderRadius.circular(14);
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: AppColors.bg,
    appBarTheme: const AppBarTheme(
      backgroundColor: AppColors.bg,
      foregroundColor: AppColors.text,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: TextStyle(color: AppColors.text, fontSize: 20, fontWeight: FontWeight.w700),
    ),
    cardTheme: CardThemeData(
      color: AppColors.surface,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: radius, side: const BorderSide(color: AppColors.border)),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: AppColors.surface,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      border: OutlineInputBorder(borderRadius: radius, borderSide: const BorderSide(color: AppColors.border)),
      enabledBorder: OutlineInputBorder(borderRadius: radius, borderSide: const BorderSide(color: AppColors.border)),
      focusedBorder:
          OutlineInputBorder(borderRadius: radius, borderSide: const BorderSide(color: AppColors.primary, width: 1.5)),
      disabledBorder: OutlineInputBorder(
          borderRadius: radius, borderSide: BorderSide(color: AppColors.border.withValues(alpha: 0.5))),
      labelStyle: const TextStyle(color: AppColors.muted),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size.fromHeight(52),
        shape: RoundedRectangleBorder(borderRadius: radius),
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size.fromHeight(48),
        shape: RoundedRectangleBorder(borderRadius: radius),
        side: const BorderSide(color: AppColors.border),
      ),
    ),
    floatingActionButtonTheme: const FloatingActionButtonThemeData(
      backgroundColor: AppColors.primary,
      foregroundColor: Colors.white,
      elevation: 2,
      shape: CircleBorder(),
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: AppColors.surface,
      showDragHandle: true,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(24))),
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      shape: RoundedRectangleBorder(borderRadius: radius),
    ),
    dividerTheme: const DividerThemeData(color: AppColors.border, space: 1),
    segmentedButtonTheme: SegmentedButtonThemeData(
      style: SegmentedButton.styleFrom(
        shape: RoundedRectangleBorder(borderRadius: radius),
        side: const BorderSide(color: AppColors.border),
      ),
    ),
  );
}
