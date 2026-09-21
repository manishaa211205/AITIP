import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'services/api_service.dart';

void main() => runApp(const AitipApp());

class AitipApp extends StatelessWidget {
  const AitipApp({super.key});
  @override
  Widget build(BuildContext c) => MaterialApp(
        debugShowCheckedModeBanner: false,
        title: 'AITIP',
        theme: ThemeData(
          useMaterial3: true,
          colorSchemeSeed: const Color(0xFF4F46E5),
          scaffoldBackgroundColor: const Color(0xFFF6F7FB),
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
}

class Home extends StatefulWidget {
  const Home({super.key});
  @override
  State<Home> createState() => _HomeState();
}

class _HomeState extends State<Home> {
  final url = TextEditingController(text: 'http://verify-account.example/login');
  final msg = TextEditingController(text: 'URGENT verify your account now');

  ScanType type = ScanType.url;
  Map<String, dynamic>? result;
  bool busy = false;
  String? pickedFileName;

  Future<void> run(Future<Map<String, dynamic>> f) async {
    setState(() {
      busy = true;
      result = null;
    });
    try {
      final r = await f;
      if (mounted) setState(() => result = r);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            behavior: SnackBarBehavior.floating,
            backgroundColor: Colors.red.shade700,
            content: Text('Scan failed: $e'),
          ),
        );
      }
    } finally {
      if (mounted) setState(() => busy = false);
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

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Scaffold(
      body: CustomScrollView(
        slivers: [
          SliverAppBar(
            pinned: true,
            expandedHeight: 150,
            backgroundColor: cs.primary,
            flexibleSpace: FlexibleSpaceBar(
              titlePadding: const EdgeInsets.only(left: 20, bottom: 16),
              title: const Text('AITIP',
                  style: TextStyle(fontWeight: FontWeight.w700, letterSpacing: 0.5)),
              background: Container(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: [cs.primary, cs.primary.withOpacity(0.75)],
                  ),
                ),
                child: const Align(
                  alignment: Alignment.bottomRight,
                  child: Padding(
                    padding: EdgeInsets.only(right: 16, bottom: 46),
                    child: Icon(Icons.shield_moon_rounded, size: 56, color: Colors.white24),
                  ),
                ),
              ),
            ),
          ),
          SliverToBoxAdapter(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 32),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text('Threat Scanner',
                      style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700)),
                  const SizedBox(height: 4),
                  Text('Check links, messages, files and QR codes for risk.',
                      style: TextStyle(color: cs.onSurfaceVariant)),
                  const SizedBox(height: 20),
                  _typeSelector(cs),
                  const SizedBox(height: 16),
                  _inputCard(cs),
                  const SizedBox(height: 16),
                  FilledButton.icon(
                    onPressed: busy ? null : scan,
                    icon: busy
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Icon(Icons.search_rounded),
                    label: Text(busy ? 'Scanning…' : 'Run Scan'),
                    style: FilledButton.styleFrom(
                      minimumSize: const Size.fromHeight(52),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                    ),
                  ),
                  const SizedBox(height: 24),
                  if (result != null)
                    ResultCard(data: result!)
                  else if (!busy)
                    _emptyState(cs),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _typeSelector(ColorScheme cs) {
    return SizedBox(
      height: 44,
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        itemCount: ScanType.values.length,
        separatorBuilder: (_, __) => const SizedBox(width: 8),
        itemBuilder: (context, i) {
          final t = ScanType.values[i];
          final selected = t == type;
          return ChoiceChip(
            selected: selected,
            onSelected: busy ? null : (_) => setState(() => type = t),
            avatar: Icon(t.icon, size: 18, color: selected ? cs.onPrimary : cs.primary),
            label: Text(t.label),
            labelStyle: TextStyle(
              color: selected ? cs.onPrimary : cs.onSurface,
              fontWeight: FontWeight.w600,
            ),
            selectedColor: cs.primary,
            backgroundColor: Colors.white,
            side: BorderSide(color: cs.outlineVariant),
            shape: const StadiumBorder(),
          );
        },
      ),
    );
  }

  Widget _inputCard(ColorScheme cs) {
    return Card(
      elevation: 0,
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: cs.outlineVariant),
      ),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: switch (type) {
          ScanType.url => TextField(
              controller: url,
              decoration: const InputDecoration(
                labelText: 'URL',
                prefixIcon: Icon(Icons.link_rounded),
                border: OutlineInputBorder(),
              ),
            ),
          ScanType.message => TextField(
              controller: msg,
              maxLines: 4,
              decoration: const InputDecoration(
                labelText: 'Message / Email / SMS',
                alignLabelWithHint: true,
                prefixIcon: Icon(Icons.sms_rounded),
                border: OutlineInputBorder(),
              ),
            ),
          ScanType.file || ScanType.qr => _filePickArea(cs),
        },
      ),
    );
  }

  Widget _filePickArea(ColorScheme cs) {
    final isQr = type == ScanType.qr;
    return InkWell(
      borderRadius: BorderRadius.circular(12),
      onTap: busy ? null : () => pickAndScan(isQr),
      child: DottedArea(
        color: cs.outlineVariant,
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 28),
          child: Column(
            children: [
              Icon(isQr ? Icons.qr_code_scanner_rounded : Icons.upload_file_rounded,
                  size: 32, color: cs.primary),
              const SizedBox(height: 8),
              Text(
                pickedFileName ?? (isQr ? 'Tap to upload a QR image' : 'Tap to choose a file'),
                style: TextStyle(color: cs.onSurfaceVariant, fontWeight: FontWeight.w500),
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _emptyState(ColorScheme cs) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 40),
      child: Column(
        children: [
          Icon(Icons.verified_user_outlined, size: 48, color: cs.outline),
          const SizedBox(height: 12),
          Text('No scan yet', style: TextStyle(color: cs.onSurfaceVariant, fontSize: 16)),
          const SizedBox(height: 4),
          Text('Results will appear here', style: TextStyle(color: cs.outline, fontSize: 13)),
        ],
      ),
    );
  }
}

/// Simple dashed-border container (no extra package required).
class DottedArea extends StatelessWidget {
  final Widget child;
  final Color color;
  const DottedArea({super.key, required this.child, required this.color});
  @override
  Widget build(BuildContext context) => Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: color, width: 1.4),
          color: color.withOpacity(0.04),
        ),
        child: child,
      );
}

class _RiskStyle {
  final Color color;
  final IconData icon;
  final String label;
  const _RiskStyle(this.color, this.icon, this.label);
}

_RiskStyle _riskStyleFor(String classification, num? score) {
  final c = classification.toLowerCase();
  if (c.contains('malicious') || c.contains('phishing') || c.contains('malware')) {
    return const _RiskStyle(Color(0xFFDC2626), Icons.gpp_bad_rounded, 'High Risk');
  }
  if (c.contains('suspicious')) {
    return const _RiskStyle(Color(0xFFD97706), Icons.gpp_maybe_rounded, 'Suspicious');
  }
  if (c.contains('safe') || c.contains('benign') || c.contains('clean')) {
    return const _RiskStyle(Color(0xFF16A34A), Icons.verified_user_rounded, 'Safe');
  }
  // Fallback: infer from numeric score if classification text is unrecognized.
  final s = (score ?? 0).toDouble();
  if (s >= 70) return const _RiskStyle(Color(0xFFDC2626), Icons.gpp_bad_rounded, 'High Risk');
  if (s >= 30) return const _RiskStyle(Color(0xFFD97706), Icons.gpp_maybe_rounded, 'Suspicious');
  return const _RiskStyle(Color(0xFF16A34A), Icons.verified_user_rounded, 'Safe');
}

class ResultCard extends StatelessWidget {
  final Map<String, dynamic> data;
  const ResultCard({super.key, required this.data});

  @override
  Widget build(BuildContext c) {
    final classification = '${data['classification'] ?? 'unknown'}';
    final riskRaw = data['risk_score'];
    final risk = riskRaw is num ? riskRaw : num.tryParse('$riskRaw') ?? 0;
    final confidence = data['confidence'];
    final scanId = data['scan_id'];
    final evidence = (data['explanation'] as List?) ?? const [];
    final style = _riskStyleFor(classification, risk);

    return Card(
      elevation: 0,
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: BorderSide(color: style.color.withOpacity(0.3), width: 1.2),
      ),
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: style.color.withOpacity(0.12),
                    shape: BoxShape.circle,
                  ),
                  child: Icon(style.icon, color: style.color, size: 28),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(style.label,
                          style: TextStyle(
                              color: style.color, fontWeight: FontWeight.w700, fontSize: 18)),
                      Text(classification.toUpperCase(),
                          style: TextStyle(
                              color: Colors.grey.shade600,
                              fontSize: 12,
                              letterSpacing: 0.4)),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 18),
            Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          const Text('Risk score', style: TextStyle(fontSize: 12, color: Colors.grey)),
                          Text('$risk / 100',
                              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                        ],
                      ),
                      const SizedBox(height: 4),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(6),
                        child: LinearProgressIndicator(
                          value: (risk.toDouble().clamp(0, 100)) / 100,
                          minHeight: 8,
                          backgroundColor: style.color.withOpacity(0.12),
                          color: style.color,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            if (confidence != null) ...[
              const SizedBox(height: 10),
              Text('Confidence: $confidence',
                  style: TextStyle(color: Colors.grey.shade700, fontSize: 13)),
            ],
            if (scanId != null) ...[
              const SizedBox(height: 4),
              Text('Scan ID: $scanId',
                  style: TextStyle(color: Colors.grey.shade500, fontSize: 12, fontFamily: 'monospace')),
            ],
            if (evidence.isNotEmpty) ...[
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 14),
                child: Divider(height: 1),
              ),
              const Text('Evidence', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 14)),
              const SizedBox(height: 8),
              ...evidence.take(8).map((e) => Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(Icons.circle, size: 6, color: style.color),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text('${e is Map ? e['detail'] : e}',
                              style: const TextStyle(fontSize: 13.5, height: 1.35)),
                        ),
                      ],
                    ),
                  )),
            ],
          ],
        ),
      ),
    );
  }
}