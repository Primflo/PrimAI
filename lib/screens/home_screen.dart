import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/prim_theme.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen>
    with SingleTickerProviderStateMixin {
  final TextEditingController _composer = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  final List<_ChatMessage> _messages = [];
  late final AnimationController _orbController;

  @override
  void initState() {
    super.initState();
    _orbController = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 8),
    )..repeat();
  }

  @override
  void dispose() {
    _composer.dispose();
    _scrollController.dispose();
    _orbController.dispose();
    super.dispose();
  }

  void _sendMessage() {
    final text = _composer.text.trim();
    if (text.isEmpty) return;

    setState(() {
      _messages.add(_ChatMessage(text: text, isUser: true));
      _composer.clear();
    });

    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 260),
          curve: Curves.easeOut,
        );
      }
    });
  }

  void _showNotice(String title, String message) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          content: Text('$title — $message'),
          behavior: SnackBarBehavior.floating,
          backgroundColor: PrimColors.surfaceRaised,
        ),
      );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        toolbarHeight: 68,
        titleSpacing: 18,
        title: Row(
          children: [
            Container(
              width: 35,
              height: 35,
              decoration: BoxDecoration(
                color: PrimColors.red.withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(11),
                border: Border.all(
                  color: PrimColors.red.withValues(alpha: 0.45),
                ),
              ),
              child: const Center(
                child: Text(
                  'P',
                  style: TextStyle(
                    color: PrimColors.red,
                    fontSize: 22,
                    fontWeight: FontWeight.w800,
                  ),
                ),
              ),
            ),
            const SizedBox(width: 11),
            const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'PRIM',
                  style: TextStyle(
                    fontSize: 16,
                    letterSpacing: 3.2,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                SizedBox(height: 2),
                Text(
                  'PERSONAL AI',
                  style: TextStyle(
                    color: PrimColors.muted,
                    fontSize: 9,
                    letterSpacing: 2.0,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
          ],
        ),
        actions: [
          _HeaderAction(
            icon: Icons.history_rounded,
            tooltip: 'History',
            onPressed: () => _showNotice(
              'History',
              'Conversation storage is coming in a later phase.',
            ),
          ),
          _HeaderAction(
            icon: Icons.tune_rounded,
            tooltip: 'Settings',
            onPressed: () => _showNotice(
              'Settings',
              'Model and runtime settings are coming soon.',
            ),
          ),
          const SizedBox(width: 10),
        ],
      ),
      body: SafeArea(
        top: false,
        child: Column(
          children: [
            const _SystemStatus(),
            Expanded(
              child: _messages.isEmpty
                  ? _WelcomePanel(controller: _orbController)
                  : ListView.builder(
                      controller: _scrollController,
                      padding: const EdgeInsets.fromLTRB(18, 22, 18, 24),
                      itemCount: _messages.length,
                      itemBuilder: (context, index) {
                        final message = _messages[index];
                        return _MessageBubble(message: message);
                      },
                    ),
            ),
            _Composer(
              controller: _composer,
              onSend: _sendMessage,
              onAttach: () => _showNotice(
                'Attachments',
                'Image input will be added with vision support.',
              ),
            ),
            const SizedBox(height: 10),
            const Text(
              'LOCAL FIRST  •  YOUR DATA STAYS ON YOUR DEVICE',
              style: TextStyle(
                color: PrimColors.muted,
                fontSize: 8,
                letterSpacing: 1.35,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 12),
          ],
        ),
      ),
    );
  }
}

class _HeaderAction extends StatelessWidget {
  const _HeaderAction({
    required this.icon,
    required this.tooltip,
    required this.onPressed,
  });

  final IconData icon;
  final String tooltip;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return IconButton(
      onPressed: onPressed,
      tooltip: tooltip,
      icon: Icon(icon, color: PrimColors.muted, size: 21),
    );
  }
}

class _SystemStatus extends StatelessWidget {
  const _SystemStatus();

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.fromLTRB(18, 2, 18, 0),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(
        color: PrimColors.surface,
        borderRadius: BorderRadius.circular(13),
        border: Border.all(color: PrimColors.border),
      ),
      child: Row(
        children: [
          Container(
            width: 7,
            height: 7,
            decoration: const BoxDecoration(
              color: PrimColors.green,
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 9),
          const Text(
            'SYSTEM STANDBY',
            style: TextStyle(
              color: PrimColors.text,
              fontSize: 9,
              letterSpacing: 1.25,
              fontWeight: FontWeight.w700,
            ),
          ),
          const Spacer(),
          const Icon(Icons.memory_rounded, size: 13, color: PrimColors.muted),
          const SizedBox(width: 5),
          const Text(
            'ENGINE NOT CONNECTED',
            style: TextStyle(
              color: PrimColors.muted,
              fontSize: 8,
              letterSpacing: 0.8,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
}

class _WelcomePanel extends StatelessWidget {
  const _WelcomePanel({required this.controller});

  final Animation<double> controller;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        return SingleChildScrollView(
          physics: const BouncingScrollPhysics(),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight),
            child: Padding(
              padding: const EdgeInsets.fromLTRB(24, 20, 24, 24),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  AnimatedBuilder(
                    animation: controller,
                    builder: (context, child) {
                      return CustomPaint(
                        size: const Size(206, 206),
                        painter: _HeartPainter(controller.value),
                      );
                    },
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'YOUR INTELLIGENCE.',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: PrimColors.text,
                      fontSize: 22,
                      letterSpacing: 2.4,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 5),
                  const Text(
                    'YOUR DEVICE. YOUR CONTROL.',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: PrimColors.red,
                      fontSize: 10,
                      letterSpacing: 2.1,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 17),
                  const Text(
                    'A private AI workspace, built to run locally.',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: PrimColors.muted,
                      fontSize: 13,
                      height: 1.5,
                    ),
                  ),
                  const SizedBox(height: 26),
                  const _CapabilityTile(
                    icon: Icons.chat_bubble_outline_rounded,
                    title: 'Private conversations',
                    subtitle: 'Your chats stay on your device.',
                  ),
                  const SizedBox(height: 9),
                  const _CapabilityTile(
                    icon: Icons.offline_bolt_outlined,
                    title: 'Offline intelligence',
                    subtitle: 'Connect a local model when ready.',
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

class _CapabilityTile extends StatelessWidget {
  const _CapabilityTile({
    required this.icon,
    required this.title,
    required this.subtitle,
  });

  final IconData icon;
  final String title;
  final String subtitle;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(
        color: PrimColors.surface.withValues(alpha: 0.78),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: PrimColors.border),
      ),
      child: Row(
        children: [
          Container(
            width: 37,
            height: 37,
            decoration: BoxDecoration(
              color: PrimColors.red.withValues(alpha: 0.09),
              borderRadius: BorderRadius.circular(11),
            ),
            child: Icon(icon, size: 18, color: PrimColors.red),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    color: PrimColors.text,
                    fontSize: 12,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  subtitle,
                  style: const TextStyle(
                    color: PrimColors.muted,
                    fontSize: 10,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _HeartPainter extends CustomPainter {
  _HeartPainter(this.progress);

  final double progress;

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final pulse = 1 + 0.025 * math.sin(progress * math.pi * 2);

    final glowPaint = Paint()
      ..shader = RadialGradient(
        colors: [
          PrimColors.red.withValues(alpha: 0.20),
          PrimColors.red.withValues(alpha: 0.06),
          Colors.transparent,
        ],
      ).createShader(Rect.fromCircle(center: center, radius: 98));
    canvas.drawCircle(center, 98, glowPaint);

    for (var i = 0; i < 3; i++) {
      final radius = (58.0 + i * 13) * pulse;
      final ringPaint = Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = i == 0 ? 1.4 : 0.8
        ..color = PrimColors.red.withValues(
          alpha: (0.55 - i * 0.13).clamp(0.1, 1.0),
        );
      canvas.drawCircle(center, radius, ringPaint);
    }

    final orbitAngle = progress * math.pi * 2;
    final orbitPoint = Offset(
      center.dx + math.cos(orbitAngle) * 76,
      center.dy + math.sin(orbitAngle) * 76,
    );
    canvas.drawCircle(
      orbitPoint,
      3.2,
      Paint()..color = const Color(0xFFFF8992),
    );

    final heart = Path()
      ..moveTo(center.dx, center.dy + 31)
      ..cubicTo(center.dx - 58, center.dy - 5, center.dx - 32,
          center.dy - 48, center.dx, center.dy - 20)
      ..cubicTo(center.dx + 32, center.dy - 48, center.dx + 58,
          center.dy - 5, center.dx, center.dy + 31)
      ..close();

    final heartPaint = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [Color(0xFFFF6875), PrimColors.red, Color(0xFF741923)],
      ).createShader(Rect.fromCenter(
        center: center,
        width: 110,
        height: 90,
      ))
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 0.3);
    canvas.drawPath(heart, heartPaint);

    final corePaint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1
      ..color = Colors.white.withValues(alpha: 0.55);
    canvas.drawPath(heart, corePaint);

    final centerDot = Paint()..color = Colors.white.withValues(alpha: 0.9);
    canvas.drawCircle(center.translate(0, -4), 2.1, centerDot);
  }

  @override
  bool shouldRepaint(covariant _HeartPainter oldDelegate) =>
      oldDelegate.progress != progress;
}

class _ChatMessage {
  const _ChatMessage({required this.text, required this.isUser});

  final String text;
  final bool isUser;
}

class _MessageBubble extends StatelessWidget {
  const _MessageBubble({required this.message});

  final _ChatMessage message;

  @override
  Widget build(BuildContext context) {
    final isUser = message.isUser;
    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        constraints: const BoxConstraints(maxWidth: 310),
        margin: const EdgeInsets.only(bottom: 13),
        padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 12),
        decoration: BoxDecoration(
          color: isUser ? PrimColors.red.withValues(alpha: 0.13) : PrimColors.surface,
          borderRadius: BorderRadius.only(
            topLeft: const Radius.circular(16),
            topRight: const Radius.circular(16),
            bottomLeft: Radius.circular(isUser ? 16 : 5),
            bottomRight: Radius.circular(isUser ? 5 : 16),
          ),
          border: Border.all(
            color: isUser
                ? PrimColors.red.withValues(alpha: 0.30)
                : PrimColors.border,
          ),
        ),
        child: Text(
          message.text,
          style: const TextStyle(
            color: PrimColors.text,
            fontSize: 14,
            height: 1.45,
          ),
        ),
      ),
    );
  }
}

class _Composer extends StatelessWidget {
  const _Composer({
    required this.controller,
    required this.onSend,
    required this.onAttach,
  });

  final TextEditingController controller;
  final VoidCallback onSend;
  final VoidCallback onAttach;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
      child: Container(
        padding: const EdgeInsets.fromLTRB(7, 7, 7, 7),
        decoration: BoxDecoration(
          color: PrimColors.surface,
          borderRadius: BorderRadius.circular(21),
          border: Border.all(color: PrimColors.border),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withValues(alpha: 0.20),
              blurRadius: 18,
              offset: const Offset(0, 6),
            ),
          ],
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            IconButton(
              onPressed: onAttach,
              tooltip: 'Attach image',
              icon: const Icon(
                Icons.add_rounded,
                color: PrimColors.muted,
                size: 23,
              ),
            ),
            Expanded(
              child: TextField(
                controller: controller,
                minLines: 1,
                maxLines: 5,
                textInputAction: TextInputAction.send,
                onSubmitted: (_) => onSend(),
                style: const TextStyle(
                  color: PrimColors.text,
                  fontSize: 14,
                ),
                decoration: const InputDecoration(
                  hintText: 'Message PRIM...',
                  filled: false,
                  border: InputBorder.none,
                  enabledBorder: InputBorder.none,
                  focusedBorder: InputBorder.none,
                  contentPadding: EdgeInsets.symmetric(vertical: 13),
                ),
              ),
            ),
            const SizedBox(width: 5),
            Material(
              color: PrimColors.red,
              borderRadius: BorderRadius.circular(15),
              child: InkWell(
                onTap: onSend,
                borderRadius: BorderRadius.circular(15),
                child: const SizedBox(
                  width: 44,
                  height: 44,
                  child: Icon(
                    Icons.arrow_upward_rounded,
                    color: Colors.white,
                    size: 21,
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
