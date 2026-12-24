import 'package:flutter/material.dart';

import 'screens/home_screen.dart';
import 'theme/prim_theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const PrimApp());
}

class PrimApp extends StatelessWidget {
  const PrimApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'PRIM',
      debugShowCheckedModeBanner: false,
      theme: PrimTheme.dark(),
      home: const HomeScreen(),
    );
  }
}
