// GridCast API client: GET /forecast with the X-API-Key header.
import 'dart:convert';

import 'package:http/http.dart' as http;

/// One series served by the API (city + optional zone).
class SeriesRef {
  const SeriesRef(this.label, this.city, [this.zone]);
  final String label;
  final String city;
  final String? zone;

  /// series_id used by the API (`tetouan-quads`, `laayoune`, ...).
  String get id => zone == null ? city : '$city-$zone';
}

/// Days the API can forecast for one series (GET /models): enough history before, up to D+1.
class DateRange {
  DateRange(this.first, this.last);
  final DateTime first, last;

  bool contains(DateTime d) => !d.isBefore(first) && !d.isAfter(last);
}

/// The 7 series of params.yaml (city/zone names used by /forecast).
const List<SeriesRef> kSeries = [
  SeriesRef('Tétouan — Quads', 'tetouan', 'quads'),
  SeriesRef('Tétouan — Smir', 'tetouan', 'smir'),
  SeriesRef('Tétouan — Boussafou', 'tetouan', 'boussafou'),
  SeriesRef('Laâyoune', 'laayoune'),
  SeriesRef('Boujdour', 'boujdour'),
  SeriesRef('Foum El Oued', 'foum-el-oued'),
  SeriesRef('Marrakech', 'marrakech'),
];

class ForecastPoint {
  ForecastPoint(this.hour, this.value);
  final int hour;
  final double value;
}

class Forecast {
  Forecast({
    required this.seriesId,
    required this.date,
    required this.unit,
    required this.modelName,
    required this.modelVersion,
    required this.modelType,
    required this.weatherSource,
    required this.points,
    required this.peakHour,
    required this.peakValue,
    required this.servedBy,
  });

  factory Forecast.fromJson(Map<String, dynamic> j, {String servedBy = ''}) {
    final model = j['model'] as Map<String, dynamic>;
    final peak = j['peak'] as Map<String, dynamic>;
    return Forecast(
      seriesId: j['series_id'] as String,
      date: j['date'] as String,
      unit: j['unit'] as String,
      modelName: model['name'] as String,
      modelVersion: '${model['version']}',
      modelType: (model['model_type'] ?? '') as String,
      weatherSource: j['weather_source'] as String,
      points: [
        for (final p in j['forecast'] as List<dynamic>)
          ForecastPoint((p as Map<String, dynamic>)['hour'] as int, (p['value'] as num).toDouble()),
      ],
      peakHour: peak['hour'] as int,
      peakValue: (peak['value'] as num).toDouble(),
      servedBy: servedBy,
    );
  }

  final String seriesId, date, unit, modelName, modelVersion, modelType, weatherSource, servedBy;
  final List<ForecastPoint> points;
  final int peakHour;
  final double peakValue;
}

class ApiException implements Exception {
  ApiException(this.status, this.message);
  final int status;
  final String message;

  @override
  String toString() => status == 0 ? message : 'HTTP $status — $message';
}

class GridcastApi {
  GridcastApi({required this.baseUrl, required this.apiKey, http.Client? client})
      : _client = client ?? http.Client();

  final String baseUrl;
  final String apiKey;
  final http.Client _client;

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse(baseUrl.replaceAll(RegExp(r'/+$'), '')).replace(path: path, queryParameters: query);

  Future<http.Response> _get(Uri uri) async {
    final http.Response r;
    try {
      r = await _client.get(uri, headers: {'X-API-Key': apiKey}).timeout(const Duration(seconds: 15));
    } catch (e) {
      throw ApiException(0, 'API injoignable ($uri) : $e');
    }
    if (r.statusCode != 200) {
      final body = utf8.decode(r.bodyBytes);
      String detail = body;
      try {
        detail = '${(jsonDecode(body) as Map<String, dynamic>)['detail']}';
      } catch (_) {}
      throw ApiException(r.statusCode, detail);
    }
    return r;
  }

  /// Forecastable dates of every series, keyed by series_id (GET /models).
  Future<Map<String, DateRange>> dateRanges() async {
    final r = await _get(_uri('/models'));
    final out = <String, DateRange>{};
    for (final row in (jsonDecode(utf8.decode(r.bodyBytes)) as Map<String, dynamic>)['series'] as List<dynamic>) {
      final m = row as Map<String, dynamic>;
      if (m['first_date'] != null && m['last_date'] != null) {
        out[m['series_id'] as String] =
            DateRange(DateTime.parse(m['first_date'] as String), DateTime.parse(m['last_date'] as String));
      }
    }
    return out;
  }

  /// Forecast of `date` (YYYY-MM-DD); without date, the API returns D+1 (day after the last observed load).
  Future<Forecast> forecast(SeriesRef s, {String? date}) async {
    final r = await _get(_uri('/forecast', {
      'city': s.city,
      if (s.zone != null) 'zone': s.zone!,
      if (date != null && date.isNotEmpty) 'date': date,
    }));
    return Forecast.fromJson(jsonDecode(utf8.decode(r.bodyBytes)) as Map<String, dynamic>,
        servedBy: r.headers['x-served-by'] ?? '');
  }
}
