import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:file_picker/file_picker.dart';
import 'services/api_service.dart';

// UI-only revision. ApiService.scanUrl / scanMessage / scanFile / scanQr are
// called exactly as before, with the same arguments. No new packages needed.

void main() => runApp(const AitipApp());

// ---------------------------------------------------------------------------
// Design tokens
// ---------------------------------------------------------------------------
class Ui {
  static const navy = Color(0xFF0B1026);
  static const ink = Color(0xFF151A33);
  static const muted = Color(0xFF6A7088);
  static const line = Color(0xFFE4E6F0);
  static const bg = Color(0xFFF4F5FA);
  static const field = Color(0xFFF5F6FB);
  static const accent = Color(0xFF4F46E5);
  static const accent2 = Color(0xFF7C5CFF);
  static const high = Color(0xFFD92D20);
  static const warn = Color(0xFFD97706);
  static const safe = Color(0xFF12805C);

  static const shadow = [
    BoxShadow(color: Color(0x140B1026), blurRadius: 28, offset: Offset(0, 12)),
  ];

  /// Colour with an opacity, without the deprecated withOpacity.
  static Color a(Color c, double o) => c.withAlpha((o * 255).round());
}

class AitipApp extends StatelessWidget {
  const AitipApp({super.key});
  @override
  Widget build(BuildContext c) => MaterialApp(
        debugShowCheckedModeBanner: false,
        title: 'AITIP',
        theme: ThemeData(
          useMaterial3: true,
          colorSchemeSeed: Ui.accent,
          scaffoldBackgroundColor: Ui.bg,
          snackBarTheme: SnackBarThemeData(
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          ),
        ),
        home: const Home(),
      );
}

enum ScanType { url, message, file, qr }

extension on ScanType {
  String get label => switch (this) {
        ScanType.url => 'URL',
        ScanType.message => 'Message',
        ScanType.file => 'File',
        ScanType.qr => 'QR Code',
      };
  IconData get icon => switch (this) {
        ScanType.url => Icons.link_rounded,
        ScanType.message => Icons.sms_rounded,
        ScanType.file => Icons.insert_drive_file_rounded,
        ScanType.qr => Icons.qr_code_scanner_rounded,
      };
  String get cta => switch (this) {
        ScanType.url => 'Scan link',
        ScanType.message => 'Scan message',
        ScanType.file => 'Choose a file to scan',
        ScanType.qr => 'Choose a QR image',
      };
}

// ---------------------------------------------------------------------------
// Home
// ---------------------------------------------------------------------------
class Home extends StatefulWidget {
  const Home({super.key});
  @override
  State<Home> createState() => _HomeState();
}

class _HomeState extends State<Home> with SingleTickerProviderStateMixin {
  final url = TextEditingController(text: 'http://verify-account.example/login');
  final msg = TextEditingController(text: 'URGENT verify your account now');
  late final AnimationController _sweep =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 2400));

  ScanType type = ScanType.url;
  Map<String, dynamic>? result;
  bool busy = false;
  String? pickedFileName;

  @override
  void dispose() {
    _sweep.dispose();
    url.dispose();
    msg.dispose();
    super.dispose();
  }

  Future<void> run(Future<Map<String, dynamic>> f) async {
    setState(() {
      busy = true;
      result = null;
    });
    if (!MediaQuery.of(context).disableAnimations) _sweep.repeat();
    try {
      final r = await f;
      if (mounted) setState(() => result = r);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: Ui.high,
            content: Text('Scan failed: $e'),
          ),
        );
      }
    } finally {
      if (mounted) {
        _sweep.stop();
        _sweep.value = 0;
        setState(() => busy = false);
      }
    }
  }

  Future<void> pickAndScan(bool qr) async {
    final picked = await FilePicker.platform
        .pickFiles(withData: true, type: qr ? FileType.image : FileType.any);
    if (picked == null || picked.files.single.bytes == null) return;
    final f = picked.files.single;
    setState(() => pickedFileName = f.name);
    await run(qr ? ApiService.scanQr(f.bytes!, f.name) : ApiService.scanFile(f.bytes!, f.name));
  }

  void scan() {
    switch (type) {
      case ScanType.url:
        run(ApiService.scanUrl(url.text));
      case ScanType.message:
        run(ApiService.scanMessage(msg.text));
      case ScanType.file:
        pickAndScan(false);
      case ScanType.qr:
        pickAndScan(true);
    }
  }

  Future<void> _paste(TextEditingController c) async {
    final data = await Clipboard.getData(Clipboard.kTextPlain);
    final text = data?.text;
    if (text != null && text.isNotEmpty) setState(() => c.text = text.trim());
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Scaffold(
      backgroundColor: Ui.bg,
      body: SingleChildScrollView(
        child: Column(
          children: [
            _Hero(sweep: _sweep, scanning: busy),
            Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 640),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 20, 16, 40),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _console(cs),
                      const SizedBox(height: 24),
                      if (busy)
                        _scanningCard()
                      else if (result != null)
                        _Entrance(child: ResultCard(data: result!))
                      else
                        _emptyState(),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // ----- Console card -------------------------------------------------------
  Widget _console(ColorScheme cs) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: Ui.line),
        boxShadow: Ui.shadow,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _typeSelector(),
          const SizedBox(height: 16),
          AnimatedSwitcher(
            duration: const Duration(milliseconds: 200),
            child: KeyedSubtree(key: ValueKey(type), child: _input()),
          ),
          const SizedBox(height: 16),
          _GradientButton(
            onPressed: busy ? null : scan,
            icon: busy
                ? const SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(strokeWidth: 2.2, color: Colors.white),
                  )
                : Icon(type.icon, color: Colors.white, size: 20),
            label: busy ? 'Scanning…' : type.cta,
          ),
        ],
      ),
    );
  }

  Widget _typeSelector() {
    final values = ScanType.values;
    final index = values.indexOf(type);
    return Container(
      padding: const EdgeInsets.all(4),
      decoration: BoxDecoration(
        color: const Color(0xFFEEF0F8),
        borderRadius: BorderRadius.circular(16),
      ),
      child: LayoutBuilder(builder: (context, box) {
        final w = box.maxWidth / values.length;
        return Stack(
          children: [
            AnimatedPositioned(
              duration: const Duration(milliseconds: 220),
              curve: Curves.easeOutCubic,
              left: index * w,
              top: 0,
              bottom: 0,
              width: w,
              child: Container(
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(12),
                  boxShadow: const [
                    BoxShadow(color: Color(0x1A0B1026), blurRadius: 8, offset: Offset(0, 2)),
                  ],
                ),
              ),
            ),
            Row(
              children: [
                for (final t in values)
                  SizedBox(
                    width: w,
                    child: Material(
                      type: MaterialType.transparency,
                      child: InkWell(
                        borderRadius: BorderRadius.circular(12),
                        onTap: busy
                            ? null
                            : () => setState(() {
                                  type = t;
                                  pickedFileName = null;
                                }),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(vertical: 10, horizontal: 4),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(t.icon,
                                  size: 21, color: t == type ? Ui.accent : Ui.muted),
                              const SizedBox(height: 4),
                              FittedBox(
                                fit: BoxFit.scaleDown,
                                child: Text(
                                  t.label,
                                  style: TextStyle(
                                    fontSize: 12,
                                    fontWeight: t == type ? FontWeight.w700 : FontWeight.w600,
                                    color: t == type ? Ui.ink : Ui.muted,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ],
        );
      }),
    );
  }

  InputDecoration _dec(String label, IconData icon,
      {String? hint, bool alignHint = false, VoidCallback? onPaste}) {
    OutlineInputBorder border(Color c, [double w = 1]) => OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: c, width: w),
        );
    return InputDecoration(
      labelText: label,
      hintText: hint,
      alignLabelWithHint: alignHint,
      prefixIcon: Icon(icon, color: Ui.muted),
      suffixIcon: onPaste == null
          ? null
          : IconButton(
              tooltip: 'Paste',
              icon: const Icon(Icons.content_paste_rounded, size: 20, color: Ui.muted),
              onPressed: onPaste,
            ),
      filled: true,
      fillColor: Ui.field,
      floatingLabelStyle: const TextStyle(color: Ui.accent, fontWeight: FontWeight.w600),
      border: border(Colors.transparent),
      enabledBorder: border(Ui.line),
      focusedBorder: border(Ui.accent, 1.6),
    );
  }

  Widget _input() {
    return switch (type) {
      ScanType.url => TextField(
          controller: url,
          keyboardType: TextInputType.url,
          decoration: _dec('URL', Icons.link_rounded,
              hint: 'https://example.com', onPaste: () => _paste(url)),
        ),
      ScanType.message => TextField(
          controller: msg,
          maxLines: 5,
          decoration: _dec('Message / Email / SMS', Icons.sms_rounded,
              alignHint: true, onPaste: () => _paste(msg)),
        ),
      ScanType.file || ScanType.qr => _filePickArea(),
    };
  }

  Widget _filePickArea() {
    final isQr = type == ScanType.qr;
    final picked = pickedFileName != null;
    return InkWell(
      borderRadius: BorderRadius.circular(16),
      onTap: busy ? null : () => pickAndScan(isQr),
      child: CustomPaint(
        painter: _DashedRRectPainter(color: picked ? Ui.accent : Ui.line, radius: 16),
        child: Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(vertical: 30, horizontal: 16),
          decoration: BoxDecoration(
            color: Ui.field,
            borderRadius: BorderRadius.circular(16),
          ),
          child: Column(
            children: [
              Container(
                width: 52,
                height: 52,
                decoration: BoxDecoration(
                  color: Ui.a(Ui.accent, 0.10),
                  shape: BoxShape.circle,
                ),
                child: Icon(
                  picked
                      ? Icons.check_rounded
                      : (isQr ? Icons.qr_code_scanner_rounded : Icons.upload_file_rounded),
                  color: Ui.accent,
                  size: 26,
                ),
              ),
              const SizedBox(height: 12),
              Text(
                pickedFileName ?? (isQr ? 'Tap to upload a QR image' : 'Tap to choose a file'),
                textAlign: TextAlign.center,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                    color: Ui.ink, fontWeight: FontWeight.w700, fontSize: 15),
              ),
              const SizedBox(height: 4),
              Text(
                picked ? 'Tap to choose a different one' : 'It is scanned as soon as you select it',
                style: const TextStyle(color: Ui.muted, fontSize: 12.5),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // ----- Status panels ------------------------------------------------------
  Widget _scanningCard() {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: Ui.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const SizedBox(
                width: 20,
                height: 20,
                child: CircularProgressIndicator(strokeWidth: 2.4, color: Ui.accent),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  'Analysing ${type.label.toLowerCase()}…',
                  style: const TextStyle(
                      color: Ui.ink, fontWeight: FontWeight.w700, fontSize: 16),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          ClipRRect(
            borderRadius: BorderRadius.circular(6),
            child: LinearProgressIndicator(
              minHeight: 6,
              color: Ui.accent,
              backgroundColor: Ui.a(Ui.accent, 0.12),
            ),
          ),
          const SizedBox(height: 10),
          const Text('Your result will appear here in a moment.',
              style: TextStyle(color: Ui.muted, fontSize: 13)),
        ],
      ),
    );
  }

  Widget _emptyState() {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 28, horizontal: 12),
      child: Column(
        children: [
          Container(
            width: 72,
            height: 72,
            decoration: BoxDecoration(
              color: Ui.a(Ui.accent, 0.08),
              shape: BoxShape.circle,
            ),
            child: const Icon(Icons.verified_user_outlined, size: 32, color: Ui.accent),
          ),
          const SizedBox(height: 16),
          const Text('No scan yet',
              style: TextStyle(color: Ui.ink, fontSize: 17, fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          const Text(
            'Your verdict, risk score and the evidence behind it will appear here.',
            textAlign: TextAlign.center,
            style: TextStyle(color: Ui.muted, fontSize: 13.5, height: 1.4),
          ),
        ],
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// Hero header
// ---------------------------------------------------------------------------
class _Hero extends StatelessWidget {
  final Animation<double> sweep;
  final bool scanning;
  const _Hero({required this.sweep, required this.scanning});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      clipBehavior: Clip.antiAlias,
      decoration: const BoxDecoration(
        color: Ui.navy,
        borderRadius: BorderRadius.vertical(bottom: Radius.circular(32)),
      ),
      child: Stack(
        children: [
          Positioned.fill(
            child: AnimatedBuilder(
              animation: sweep,
              builder: (_, __) => CustomPaint(
                painter: _RadarPainter(t: sweep.value, scanning: scanning),
              ),
            ),
          ),
          SafeArea(
            bottom: false,
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 640),
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(20, 18, 20, 36),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Row(
                        children: [
                          Container(
                            width: 36,
                            height: 36,
                            decoration: BoxDecoration(
                              borderRadius: BorderRadius.circular(11),
                              gradient: const LinearGradient(
                                begin: Alignment.topLeft,
                                end: Alignment.bottomRight,
                                colors: [Ui.accent, Ui.accent2],
                              ),
                            ),
                            child: const Icon(Icons.shield_moon_rounded,
                                color: Colors.white, size: 20),
                          ),
                          const SizedBox(width: 10),
                          const Text('AITIP',
                              style: TextStyle(
                                color: Colors.white,
                                fontWeight: FontWeight.w800,
                                fontSize: 17,
                                letterSpacing: 1.4,
                              )),
                        ],
                      ),
                      const SizedBox(height: 34),
                      const Text(
                        'Know what’s safe\nbefore you open it.',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 31,
                          height: 1.1,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.8,
                        ),
                      ),
                      const SizedBox(height: 10),
                      ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 360),
                        child: Text(
                          'Scan links, messages, files and QR codes for risk.',
                          style: TextStyle(
                            color: Ui.a(Colors.white, 0.72),
                            fontSize: 14.5,
                            height: 1.4,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _RadarPainter extends CustomPainter {
  final double t;
  final bool scanning;
  _RadarPainter({required this.t, required this.scanning});

  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width * 0.88, size.height * 0.42);
    const maxR = 190.0;
    final ring = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1
      ..color = Ui.a(Colors.white, 0.08);

    for (final r in const [46.0, 92.0, 140.0, maxR]) {
      canvas.drawCircle(c, r, ring);
    }
    canvas.drawLine(Offset(c.dx - maxR, c.dy), Offset(c.dx + maxR, c.dy), ring);
    canvas.drawLine(Offset(c.dx, c.dy - maxR), Offset(c.dx, c.dy + maxR), ring);

    if (scanning) {
      final angle = t * 2 * math.pi;
      final sweep = Paint()
        ..shader = SweepGradient(
          colors: [Ui.a(Ui.accent2, 0), Ui.a(Ui.accent2, 0.55)],
          stops: const [0.55, 1.0],
          transform: GradientRotation(angle),
        ).createShader(Rect.fromCircle(center: c, radius: maxR));
      canvas.drawCircle(c, maxR, sweep);

      final edge = Paint()
        ..strokeWidth = 1.6
        ..color = Ui.a(Ui.accent2, 0.9);
      canvas.drawLine(
        c,
        Offset(c.dx + maxR * math.cos(angle), c.dy + maxR * math.sin(angle)),
        edge,
      );
    }
  }

  @override
  bool shouldRepaint(_RadarPainter old) => old.t != t || old.scanning != scanning;
}

// ---------------------------------------------------------------------------
// Small reusable widgets
// ---------------------------------------------------------------------------
class _GradientButton extends StatelessWidget {
  final VoidCallback? onPressed;
  final Widget icon;
  final String label;
  const _GradientButton({required this.onPressed, required this.icon, required this.label});

  @override
  Widget build(BuildContext context) {
    final enabled = onPressed != null;
    return Opacity(
      opacity: enabled ? 1 : 0.65,
      child: Material(
        type: MaterialType.transparency,
        child: Ink(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            gradient: const LinearGradient(colors: [Ui.accent, Ui.accent2]),
            boxShadow: enabled
                ? [BoxShadow(color: Ui.a(Ui.accent, 0.32), blurRadius: 20, offset: const Offset(0, 8))]
                : null,
          ),
          child: InkWell(
            borderRadius: BorderRadius.circular(16),
            onTap: onPressed,
            child: SizedBox(
              height: 56,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  icon,
                  const SizedBox(width: 10),
                  Flexible(
                    child: Text(
                      label,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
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

class _DashedRRectPainter extends CustomPainter {
  final Color color;
  final double radius;
  _DashedRRectPainter({required this.color, required this.radius});

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..color = color;
    final path = Path()
      ..addRRect(RRect.fromRectAndRadius(Offset.zero & size, Radius.circular(radius)));
    for (final m in path.computeMetrics()) {
      double d = 0;
      while (d < m.length) {
        canvas.drawPath(m.extractPath(d, math.min(d + 6, m.length)), paint);
        d += 11;
      }
    }
  }

  @override
  bool shouldRepaint(_DashedRRectPainter old) => old.color != color || old.radius != radius;
}

/// Fades and lifts its child in once, when a result arrives.
class _Entrance extends StatelessWidget {
  final Widget child;
  const _Entrance({required this.child});

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 420),
      curve: Curves.easeOutCubic,
      builder: (context, v, child) => Opacity(
        opacity: v,
        child: Transform.translate(offset: Offset(0, (1 - v) * 16), child: child),
      ),
      child: child,
    );
  }
}

// ---------------------------------------------------------------------------
// Result
// ---------------------------------------------------------------------------
class _RiskStyle {
  final Color color;
  final IconData icon;
  final String label;
  final String blurb;
  const _RiskStyle(this.color, this.icon, this.label, this.blurb);
}

const _highStyle = _RiskStyle(
    Ui.high, Icons.gpp_bad_rounded, 'High risk', 'Avoid opening or interacting with this.');
const _warnStyle = _RiskStyle(Ui.warn, Icons.gpp_maybe_rounded, 'Suspicious',
    'Proceed with caution and verify the source first.');
const _safeStyle = _RiskStyle(
    Ui.safe, Icons.verified_user_rounded, 'Safe', 'No significant threat signals were found.');

_RiskStyle _riskStyleFor(String classification, double pct) {
  final c = classification.toLowerCase();
  if (c.contains('malicious') || c.contains('phishing') || c.contains('malware')) {
    return _highStyle;
  }
  if (c.contains('suspicious')) return _warnStyle;
  if (c.contains('safe') || c.contains('benign') || c.contains('clean')) return _safeStyle;
  // Fallback: infer from the numeric score if the classification is unrecognised.
  if (pct >= 70) return _highStyle;
  if (pct >= 30) return _warnStyle;
  return _safeStyle;
}

class ResultCard extends StatefulWidget {
  final Map<String, dynamic> data;
  const ResultCard({super.key, required this.data});

  @override
  State<ResultCard> createState() => _ResultCardState();
}

class _ResultCardState extends State<ResultCard> {
  bool showAll = false;

  /// Scores arrive either as 0–1 or 0–100; show both as a 0–100 value.
  double _pct(num v) {
    final d = v.toDouble();
    return (d <= 1 ? d * 100 : d).clamp(0, 100).toDouble();
  }

  String _confidenceText(dynamic c) {
    if (c is num) {
      final d = c.toDouble();
      return d <= 1 ? '${(d * 100).round()}%' : '$c';
    }
    return '$c';
  }

  @override
  Widget build(BuildContext context) {
    final data = widget.data;
    final classification = '${data['classification'] ?? 'unknown'}';
    final riskRaw = data['risk_score'];
    final risk = riskRaw is num ? riskRaw : num.tryParse('$riskRaw') ?? 0;
    final pct = _pct(risk);
    final confidence = data['confidence'];
    final scanId = data['scan_id'];
    final evidence = (data['explanation'] as List?) ?? const [];
    final style = _riskStyleFor(classification, pct);
    final shown = showAll ? evidence : evidence.take(8).toList();
    final hasImpact = evidence.any((e) => e is Map && e['impact'] != null);

    return Container(
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: Ui.a(style.color, 0.28), width: 1.2),
        boxShadow: Ui.shadow,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Verdict
          Container(
            padding: const EdgeInsets.fromLTRB(20, 20, 20, 18),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: [Ui.a(style.color, 0.10), Colors.white],
              ),
            ),
            child: Row(
              children: [
                _Gauge(pct: pct, color: style.color),
                const SizedBox(width: 18),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(style.icon, color: style.color, size: 22),
                          const SizedBox(width: 6),
                          Flexible(
                            child: Text(
                              style.label,
                              style: TextStyle(
                                color: style.color,
                                fontWeight: FontWeight.w800,
                                fontSize: 21,
                                letterSpacing: -0.3,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        classification,
                        style: const TextStyle(
                          color: Ui.muted,
                          fontSize: 13,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(style.blurb,
                          style: const TextStyle(color: Ui.ink, fontSize: 13.5, height: 1.35)),
                    ],
                  ),
                ),
              ],
            ),
          ),

          // Meta
          if (confidence != null || scanId != null)
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 0, 20, 18),
              child: Row(
                children: [
                  if (confidence != null)
                    Expanded(
                      flex: 2,
                      child: _MetaTile(label: 'Confidence', value: _confidenceText(confidence)),
                    ),
                  if (confidence != null && scanId != null) const SizedBox(width: 10),
                  if (scanId != null)
                    Expanded(
                      flex: 3,
                      child: _MetaTile(
                        label: 'Scan ID',
                        value: '$scanId',
                        mono: true,
                        onCopy: () {
                          Clipboard.setData(ClipboardData(text: '$scanId'));
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                              content: Text('Scan ID copied'),
                              duration: Duration(seconds: 2),
                            ),
                          );
                        },
                      ),
                    ),
                ],
              ),
            ),

          // Evidence
          if (evidence.isNotEmpty) ...[
            const Divider(height: 1, color: Ui.line),
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 18, 20, 14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Text('Evidence',
                          style: TextStyle(
                              color: Ui.ink, fontWeight: FontWeight.w800, fontSize: 16)),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                        decoration: BoxDecoration(
                          color: Ui.field,
                          borderRadius: BorderRadius.circular(999),
                          border: Border.all(color: Ui.line),
                        ),
                        child: Text('${evidence.length}',
                            style: const TextStyle(
                                color: Ui.muted, fontSize: 12, fontWeight: FontWeight.w700)),
                      ),
                    ],
                  ),
                  if (hasImpact) ...[
                    const SizedBox(height: 4),
                    const Text('Red raises the risk, green lowers it, blue is context.',
                        style: TextStyle(color: Ui.muted, fontSize: 12.5)),
                  ],
                  const SizedBox(height: 14),
                  for (final e in shown) _evidenceRow(e, style),
                  if (evidence.length > 8)
                    Align(
                      alignment: Alignment.centerLeft,
                      child: TextButton(
                        onPressed: () => setState(() => showAll = !showAll),
                        child: Text(showAll ? 'Show less' : 'Show all ${evidence.length}'),
                      ),
                    ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _evidenceRow(dynamic e, _RiskStyle style) {
    String? feature;
    String detail;
    String? impact;
    if (e is Map) {
      feature = e['feature']?.toString();
      detail = (e['detail'] ?? '').toString();
      impact = e['impact']?.toString();
    } else {
      detail = '$e';
    }

    final (Color color, IconData icon) = switch (impact) {
      'risk+' => (Ui.high, Icons.arrow_upward_rounded),
      'risk-' => (Ui.safe, Icons.arrow_downward_rounded),
      'context' => (Ui.accent, Icons.info_outline_rounded),
      _ => (style.color, Icons.circle),
    };
    final plain = impact == null;
    final hasFeature = feature != null && feature.isNotEmpty;

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 26,
            height: 26,
            decoration: BoxDecoration(
              color: Ui.a(color, 0.12),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(icon, size: plain ? 7 : 15, color: color),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (hasFeature && detail.isNotEmpty) ...[
                  Text(feature,
                      style: const TextStyle(
                          color: Ui.ink, fontWeight: FontWeight.w700, fontSize: 13.5)),
                  const SizedBox(height: 2),
                  Text(detail,
                      style: const TextStyle(color: Ui.muted, fontSize: 13, height: 1.35)),
                ] else
                  Text(hasFeature ? feature : detail,
                      style: const TextStyle(color: Ui.ink, fontSize: 13.5, height: 1.35)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _MetaTile extends StatelessWidget {
  final String label;
  final String value;
  final bool mono;
  final VoidCallback? onCopy;
  const _MetaTile({required this.label, required this.value, this.mono = false, this.onCopy});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(14, 10, 8, 10),
      decoration: BoxDecoration(
        color: Ui.field,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: Ui.line),
      ),
      child: Row(
        children: [
          Flexible(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: const TextStyle(color: Ui.muted, fontSize: 11.5)),
                const SizedBox(height: 2),
                Text(
                  value,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    color: Ui.ink,
                    fontWeight: FontWeight.w700,
                    fontSize: mono ? 12.5 : 15,
                    fontFamily: mono ? 'monospace' : null,
                  ),
                ),
              ],
            ),
          ),
          if (onCopy != null)
            IconButton(
              tooltip: 'Copy',
              visualDensity: VisualDensity.compact,
              icon: const Icon(Icons.copy_rounded, size: 18, color: Ui.muted),
              onPressed: onCopy,
            )
          else
            const SizedBox(width: 6),
        ],
      ),
    );
  }
}

/// Circular risk gauge that animates to the score.
class _Gauge extends StatelessWidget {
  final double pct;
  final Color color;
  const _Gauge({required this.pct, required this.color});

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 96,
      height: 96,
      child: TweenAnimationBuilder<double>(
        tween: Tween(begin: 0, end: pct / 100),
        duration: const Duration(milliseconds: 900),
        curve: Curves.easeOutCubic,
        builder: (context, v, _) => CustomPaint(
          painter: _GaugePainter(value: v, color: color),
          child: Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  '${(v * 100).round()}',
                  style: TextStyle(
                    color: color,
                    fontSize: 30,
                    height: 1,
                    fontWeight: FontWeight.w800,
                    letterSpacing: -1,
                  ),
                ),
                const SizedBox(height: 2),
                const Text('risk score',
                    style: TextStyle(color: Ui.muted, fontSize: 10.5, fontWeight: FontWeight.w600)),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _GaugePainter extends CustomPainter {
  final double value;
  final Color color;
  _GaugePainter({required this.value, required this.color});

  @override
  void paint(Canvas canvas, Size size) {
    const stroke = 9.0;
    final rect = (Offset.zero & size).deflate(stroke / 2);
    final track = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..color = Ui.a(color, 0.14);
    final bar = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..strokeCap = StrokeCap.round
      ..color = color;
    canvas.drawArc(rect, 0, 2 * math.pi, false, track);
    if (value > 0) {
      canvas.drawArc(rect, -math.pi / 2, 2 * math.pi * value, false, bar);
    }
  }

  @override
  bool shouldRepaint(_GaugePainter old) => old.value != value || old.color != color;
}