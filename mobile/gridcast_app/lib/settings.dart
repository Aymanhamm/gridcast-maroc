// API URL, API key and peak alert threshold, stored on the device (shared_preferences).
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:shared_preferences/shared_preferences.dart';

class AppSettings {
  AppSettings({required this.baseUrl, required this.apiKey, required this.alertThresholdPct});

  /// Web: the API on this machine. Android emulator: 10.0.2.2 is the host machine (docker-compose API on
  /// port 8000; use :8095 for the Kubernetes NodePort).
  static String get defaultBaseUrl => kIsWeb ? 'http://localhost:8000' : 'http://10.0.2.2:8000';

  final String baseUrl;
  final String apiKey;

  /// Peak alert when the forecast peak exceeds the mean of the day by this percentage.
  final double alertThresholdPct;

  static Future<AppSettings> load() async {
    final p = await SharedPreferences.getInstance();
    return AppSettings(
      baseUrl: p.getString('baseUrl') ?? defaultBaseUrl,
      apiKey: p.getString('apiKey') ?? '',
      alertThresholdPct: p.getDouble('alertThresholdPct') ?? 40,
    );
  }

  Future<void> save() async {
    final p = await SharedPreferences.getInstance();
    await p.setString('baseUrl', baseUrl);
    await p.setString('apiKey', apiKey);
    await p.setDouble('alertThresholdPct', alertThresholdPct);
  }

  bool get isConfigured => baseUrl.isNotEmpty && apiKey.isNotEmpty;
}
