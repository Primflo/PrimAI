import 'package:flutter_test/flutter_test.dart';
import 'package:prim_android/main.dart';

void main() {
  testWidgets('PRIM home interface renders its main controls', (tester) async {
    await tester.view.setPhysicalSize(const Size(1080, 1920));
    await tester.view.setDevicePixelRatio(1);
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const PrimApp());

    expect(find.text('PRIM'), findsOneWidget);
    expect(find.text('YOUR INTELLIGENCE.'), findsOneWidget);
    expect(find.text('Message PRIM...'), findsOneWidget);
    expect(find.byTooltip('History'), findsOneWidget);
    expect(find.byTooltip('Settings'), findsOneWidget);
  });
}
