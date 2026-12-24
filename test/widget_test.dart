import 'package:flutter_test/flutter_test.dart';
import 'package:prim_android/main.dart';

void main() {
  testWidgets('PRIM home interface renders its main controls', (tester) async {
    await tester.pumpWidget(const PrimApp());

    expect(find.text('PRIM'), findsOneWidget);
    expect(find.text('YOUR INTELLIGENCE.'), findsOneWidget);
    expect(find.byType(TextField), findsOneWidget);
    expect(find.byTooltip('History'), findsOneWidget);
    expect(find.byTooltip('Settings'), findsOneWidget);
  });
}
