import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:gridcast_app/api.dart';
import 'package:gridcast_app/main.dart';
import 'package:gridcast_app/settings.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

Map<String, dynamic> _body({double peak = 900}) => {
      'series_id': 'laayoune',
      'city': 'laayoune',
      'zone': 'total',
      'unit': 'A',
      'date': '2024-05-20',
      'model': {'name': 'load-laayoune', 'version': '3', 'alias': 'champion', 'model_type': 'ridge'},
      'weather_source': 'history',
      'forecast': [
        for (var h = 0; h < 24; h++) {'timestamp': '2024-05-20T$h:00:00', 'hour': h, 'value': h == 21 ? peak : 500.0}
      ],
      'peak': {'timestamp': '2024-05-20T21:00:00', 'hour': 21, 'value': peak},
    };

void main() {
  final settings = AppSettings(baseUrl: 'http://api.test', apiKey: 'k', alertThresholdPct: 40);

  test('client sends the key and parses the forecast', () async {
    late http.Request seen;
    final api = GridcastApi(
      baseUrl: 'http://api.test/',
      apiKey: 'secret',
      client: MockClient((r) async {
        seen = r;
        return http.Response(jsonEncode(_body()), 200, headers: {'x-served-by': 'pod-a'});
      }),
    );
    final f = await api.forecast(kSeries[0]);
    expect(seen.headers['X-API-Key'], 'secret');
    expect(seen.url.queryParameters, {'city': 'tetouan', 'zone': 'quads'});   // no date: API returns D+1
    expect(f.points.length, 24);
    expect(f.modelVersion, '3');
    expect(f.peakHour, 21);
    expect(f.servedBy, 'pod-a');
  });

  test('API errors carry the status and detail', () async {
    final api = GridcastApi(
        baseUrl: 'http://api.test',
        apiKey: 'bad',
        client: MockClient((_) async => http.Response('{"detail":"Missing or invalid API key"}', 401)));
    expect(() => api.forecast(kSeries[3]),
        throwsA(isA<ApiException>().having((e) => e.status, 'status', 401)));
  });

  testWidgets('forecast screen shows the model version and the peak alert', (tester) async {
    await tester.pumpWidget(GridcastApp(
      initialSettings: settings,
      apiFactory: (s) => GridcastApi(
          baseUrl: s.baseUrl,
          apiKey: s.apiKey,
          client: MockClient((_) async => http.Response(jsonEncode(_body(peak: 900)), 200))),
    ));
    await tester.tap(find.byKey(const Key('forecast')));
    await tester.pumpAndSettle();
    expect(find.textContaining('load-laayoune v3'), findsOneWidget);
    expect(find.textContaining('ALERTE'), findsOneWidget);   // 900 vs mean ~517: +74 % > 40 %
  });
}
