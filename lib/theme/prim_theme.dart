import 'package:flutter/material.dart';

abstract final class PrimColors {
  static const background = Color(0xFF090A0D);
  static const surface = Color(0xFF111319);
  static const surfaceRaised = Color(0xFF181B23);
  static const border = Color(0xFF292D38);
  static const red = Color(0xFFFF3545);
  static const redSoft = Color(0xFF8D2632);
  static const text = Color(0xFFF2F3F6);
  static const muted = Color(0xFF9298A6);
  static const green = Color(0xFF62D6A0);
}

abstract final class PrimTheme {
  static ThemeData dark() {
    final scheme = ColorScheme.fromSeed(
      seedColor: PrimColors.red,
      brightness: Brightness.dark,
      surface: PrimColors.surface,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      colorScheme: scheme,
      scaffoldBackgroundColor: PrimColors.background,
      fontFamily: 'Roboto',
      appBarTheme: const AppBarTheme(
        backgroundColor: PrimColors.background,
        foregroundColor: PrimColors.text,
        elevation: 0,
        centerTitle: false,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: PrimColors.surfaceRaised,
        hintStyle: const TextStyle(color: PrimColors.muted),
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 16,
          vertical: 15,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: PrimColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: PrimColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(18),
          borderSide: const BorderSide(color: PrimColors.red, width: 1.2),
        ),
      ),
    );
  }
}
