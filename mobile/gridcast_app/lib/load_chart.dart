// 24-hour load curve with the peak highlighted (CustomPainter: no chart dependency).
import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'api.dart';

class LoadChart extends StatelessWidget {
  const LoadChart({super.key, required this.points, required this.peakHour});
  final List<ForecastPoint> points;
  final int peakHour;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return SizedBox(
      height: 260,
      child: CustomPaint(
        size: Size.infinite,
        painter: _LoadPainter(points, peakHour, scheme.primary, const Color(0xFFC8553D), const Color(0xFFE3E8E5),
            Theme.of(context).textTheme.bodySmall!.copyWith(color: Colors.black54)),
      ),
    );
  }
}

class _LoadPainter extends CustomPainter {
  _LoadPainter(this.points, this.peakHour, this.line, this.peak, this.grid, this.text);
  final List<ForecastPoint> points;
  final int peakHour;
  final Color line, peak, grid;
  final TextStyle text;

  @override
  void paint(Canvas canvas, Size size) {
    if (points.length < 2) return;
    const left = 48.0, bottom = 22.0, top = 22.0;
    final w = size.width - left - 8, h = size.height - bottom - top;
    final values = points.map((p) => p.value);
    final rawLo = values.reduce(math.min), rawHi = values.reduce(math.max);
    final pad = (rawHi - rawLo).abs() < 1e-9 ? 1.0 : (rawHi - rawLo) * 0.08;
    final lo = rawLo - pad, hi = rawHi + pad, span = hi - lo;
    Offset at(int i) =>
        Offset(left + w * i / (points.length - 1), top + h - h * (points[i].value - lo) / span);

    final gridPaint = Paint()
      ..color = grid
      ..strokeWidth = 1;
    for (var k = 0; k <= 4; k++) {
      final f = k / 4, y = top + h - h * f;
      canvas.drawLine(Offset(left, y), Offset(left + w, y), gridPaint);
      _label(canvas, (lo + span * f).toStringAsFixed(0), Offset(0, y - 7));
    }
    for (var hour = 0; hour < 24; hour += 3) {
      final x = left + w * hour / 23;
      _label(canvas, '${hour}h', Offset(x - 8, top + h + 5));
    }

    final linePath = Path()..moveTo(at(0).dx, at(0).dy);
    for (var i = 1; i < points.length; i++) {
      linePath.lineTo(at(i).dx, at(i).dy);
    }
    final area = Path.from(linePath)
      ..lineTo(at(points.length - 1).dx, top + h)
      ..lineTo(at(0).dx, top + h)
      ..close();
    canvas.drawPath(
        area,
        Paint()
          ..shader = LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [line.withValues(alpha: 0.28), line.withValues(alpha: 0.02)],
          ).createShader(Rect.fromLTWH(left, top, w, h)));
    canvas.drawPath(
        linePath,
        Paint()
          ..color = line
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.5
          ..strokeJoin = StrokeJoin.round);

    final pi = points.indexWhere((p) => p.hour == peakHour);
    if (pi >= 0) {
      final p = at(pi);
      canvas.drawLine(Offset(p.dx, top), Offset(p.dx, top + h),
          Paint()
            ..color = peak.withValues(alpha: 0.35)
            ..strokeWidth = 1);
      canvas.drawCircle(p, 6, Paint()..color = Colors.white);
      canvas.drawCircle(p, 4.5, Paint()..color = peak);
      final tp = TextPainter(
          text: TextSpan(
              text: 'pic ${points[pi].value.toStringAsFixed(0)} · ${peakHour}h',
              style: text.copyWith(color: peak, fontWeight: FontWeight.w700)),
          textDirection: TextDirection.ltr)
        ..layout();
      final x = (p.dx - tp.width / 2).clamp(left, left + w - tp.width);
      tp.paint(canvas, Offset(x, math.max(0, p.dy - tp.height - 8)));
    }
  }

  void _label(Canvas canvas, String s, Offset o) {
    final tp = TextPainter(text: TextSpan(text: s, style: text), textDirection: TextDirection.ltr)..layout();
    tp.paint(canvas, o);
  }

  @override
  bool shouldRepaint(covariant _LoadPainter old) => old.points != points || old.peakHour != peakHour;
}
