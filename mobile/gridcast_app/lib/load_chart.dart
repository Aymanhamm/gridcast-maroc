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
      height: 200,
      child: CustomPaint(
        size: Size.infinite,
        painter: _LoadPainter(points, peakHour, scheme.primary, scheme.error, scheme.outlineVariant,
            Theme.of(context).textTheme.bodySmall!),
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
    if (points.isEmpty) return;
    const left = 44.0, bottom = 20.0;
    final w = size.width - left, h = size.height - bottom;
    final values = points.map((p) => p.value);
    final lo = values.reduce(math.min), hi = values.reduce(math.max);
    final span = (hi - lo).abs() < 1e-9 ? 1.0 : hi - lo;
    Offset at(int i) => Offset(left + w * i / (points.length - 1), h - h * (points[i].value - lo) / span);

    final gridPaint = Paint()
      ..color = grid
      ..strokeWidth = 1;
    for (final f in [0.0, 0.5, 1.0]) {
      final y = h - h * f;
      canvas.drawLine(Offset(left, y), Offset(size.width, y), gridPaint);
      _label(canvas, (lo + span * f).toStringAsFixed(0), Offset(0, y - 7));
    }
    for (final hour in [0, 6, 12, 18, 23]) {
      _label(canvas, '${hour}h', Offset(left + w * hour / 23 - 8, h + 4));
    }

    final path = Path()..moveTo(at(0).dx, at(0).dy);
    for (var i = 1; i < points.length; i++) {
      path.lineTo(at(i).dx, at(i).dy);
    }
    canvas.drawPath(
        path,
        Paint()
          ..color = line
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.5);
    final pi = points.indexWhere((p) => p.hour == peakHour);
    if (pi >= 0) canvas.drawCircle(at(pi), 5, Paint()..color = peak);
  }

  void _label(Canvas canvas, String s, Offset o) {
    final tp = TextPainter(text: TextSpan(text: s, style: text), textDirection: TextDirection.ltr)..layout();
    tp.paint(canvas, o);
  }

  @override
  bool shouldRepaint(covariant _LoadPainter old) => old.points != points || old.peakHour != peakHour;
}
