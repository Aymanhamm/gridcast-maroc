// GridCast Maroc — client mobile : prévision J+1 (24 h) d'une série, avec version du modèle et alerte de pic.
import 'package:flutter/material.dart';

import 'api.dart';
import 'load_chart.dart';
import 'settings.dart';

typedef ApiFactory = GridcastApi Function(AppSettings s);

void main() => runApp(const GridcastApp());

class GridcastApp extends StatelessWidget {
  const GridcastApp({super.key, this.apiFactory, this.initialSettings});

  /// Injected in tests (fake HTTP client).
  final ApiFactory? apiFactory;
  final AppSettings? initialSettings;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'GridCast Maroc',
      theme: ThemeData(colorSchemeSeed: const Color(0xFF0B6E4F), useMaterial3: true),
      home: ForecastScreen(apiFactory: apiFactory, initialSettings: initialSettings),
    );
  }
}

class ForecastScreen extends StatefulWidget {
  const ForecastScreen({super.key, this.apiFactory, this.initialSettings});
  final ApiFactory? apiFactory;
  final AppSettings? initialSettings;

  @override
  State<ForecastScreen> createState() => _ForecastScreenState();
}

class _ForecastScreenState extends State<ForecastScreen> {
  AppSettings? _settings;
  SeriesRef _series = kSeries[3];
  final _date = TextEditingController();
  Forecast? _forecast;
  String? _error;
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    if (widget.initialSettings != null) {
      _settings = widget.initialSettings;
    } else {
      AppSettings.load().then((s) => setState(() => _settings = s));
    }
  }

  GridcastApi _api(AppSettings s) =>
      (widget.apiFactory ?? (s) => GridcastApi(baseUrl: s.baseUrl, apiKey: s.apiKey))(s);

  Future<void> _load() async {
    final s = _settings;
    if (s == null || !s.isConfigured) {
      setState(() => _error = 'Configure l\'URL de l\'API et la clé (icône ⚙).');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final f = await _api(s).forecast(_series, date: _date.text.trim());
      setState(() => _forecast = f);
    } on ApiException catch (e) {
      setState(() {
        _forecast = null;
        _error = e.toString();
      });
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _openSettings() async {
    final updated = await Navigator.of(context)
        .push<AppSettings>(MaterialPageRoute(builder: (_) => SettingsScreen(settings: _settings!)));
    if (updated != null) {
      await updated.save();
      setState(() => _settings = updated);
    }
  }

  @override
  Widget build(BuildContext context) {
    final f = _forecast;
    return Scaffold(
      appBar: AppBar(
        title: const Text('GridCast Maroc'),
        actions: [
          IconButton(
              key: const Key('settings'),
              icon: const Icon(Icons.settings),
              onPressed: _settings == null ? null : _openSettings),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          DropdownButtonFormField<SeriesRef>(
            initialValue: _series,
            decoration: const InputDecoration(labelText: 'Série'),
            items: [for (final s in kSeries) DropdownMenuItem(value: s, child: Text(s.label))],
            onChanged: (s) => setState(() => _series = s ?? _series),
          ),
          TextField(
            key: const Key('date'),
            controller: _date,
            decoration: const InputDecoration(
                labelText: 'Date (AAAA-MM-JJ)', helperText: 'Vide = J+1 (lendemain de la dernière mesure)'),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            key: const Key('forecast'),
            onPressed: _loading ? null : _load,
            icon: _loading
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.bolt),
            label: const Text('Prévoir'),
          ),
          if (_error != null)
            Padding(
              padding: const EdgeInsets.only(top: 16),
              child: Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
            ),
          if (f != null) ..._result(f),
        ],
      ),
    );
  }

  List<Widget> _result(Forecast f) {
    final mean = f.points.map((p) => p.value).reduce((a, b) => a + b) / f.points.length;
    final excessPct = mean == 0 ? 0.0 : 100 * (f.peakValue - mean) / mean;
    final alert = excessPct > _settings!.alertThresholdPct;
    return [
      const SizedBox(height: 16),
      Text('${f.seriesId} — ${f.date}', style: Theme.of(context).textTheme.titleLarge),
      Text('Modèle ${f.modelName} v${f.modelVersion} (${f.modelType}) · météo : ${f.weatherSource}'
          '${f.servedBy.isEmpty ? '' : ' · ${f.servedBy}'}'),
      const SizedBox(height: 8),
      Card(
        key: const Key('peak'),
        color: alert ? Theme.of(context).colorScheme.errorContainer : null,
        child: ListTile(
          leading: Icon(alert ? Icons.warning_amber : Icons.trending_up),
          title: Text('Pic : ${f.peakValue.toStringAsFixed(1)} ${f.unit} à ${f.peakHour} h'),
          subtitle: Text('${excessPct.toStringAsFixed(0)} % au-dessus de la moyenne du jour'
              '${alert ? ' — ALERTE (seuil ${_settings!.alertThresholdPct.toStringAsFixed(0)} %)' : ''}'),
        ),
      ),
      const SizedBox(height: 8),
      LoadChart(points: f.points, peakHour: f.peakHour),
      const SizedBox(height: 8),
      for (final p in f.points)
        Text('${p.hour.toString().padLeft(2, '0')} h  ${p.value.toStringAsFixed(1)} ${f.unit}',
            style: const TextStyle(fontFamily: 'monospace')),
    ];
  }
}

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key, required this.settings});
  final AppSettings settings;

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late final _url = TextEditingController(text: widget.settings.baseUrl);
  late final _key = TextEditingController(text: widget.settings.apiKey);
  late final _threshold = TextEditingController(text: widget.settings.alertThresholdPct.toStringAsFixed(0));

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Réglages')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(
              key: const Key('url'),
              controller: _url,
              decoration: const InputDecoration(
                  labelText: 'URL de l\'API', helperText: 'Web : http://localhost:8000 · émulateur : http://10.0.2.2:8000 (:8090 = kind)')),
          TextField(
              key: const Key('apikey'),
              controller: _key,
              obscureText: true,
              decoration: const InputDecoration(labelText: 'Clé API (X-API-Key)')),
          TextField(
              key: const Key('threshold'),
              controller: _threshold,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Seuil d\'alerte de pic (% au-dessus de la moyenne)')),
          const SizedBox(height: 16),
          FilledButton(
            key: const Key('save'),
            onPressed: () => Navigator.of(context).pop(AppSettings(
              baseUrl: _url.text.trim(),
              apiKey: _key.text.trim(),
              alertThresholdPct: double.tryParse(_threshold.text.trim()) ?? widget.settings.alertThresholdPct,
            )),
            child: const Text('Enregistrer'),
          ),
        ],
      ),
    );
  }
}
