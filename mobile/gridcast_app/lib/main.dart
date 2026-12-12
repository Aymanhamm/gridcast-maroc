// GridCast Maroc — client Android et web : prévision J+1 (24 h) d'une série, version du modèle, alerte de pic.
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'api.dart';
import 'load_chart.dart';
import 'settings.dart';

typedef ApiFactory = GridcastApi Function(AppSettings s);

const _green = Color(0xFF0B6E4F);
const _dark = Color(0xFF0B3D2E);

void main() => runApp(const GridcastApp());

class GridcastApp extends StatelessWidget {
  const GridcastApp({super.key, this.apiFactory, this.initialSettings});

  /// Injected in tests (fake HTTP client).
  final ApiFactory? apiFactory;
  final AppSettings? initialSettings;

  @override
  Widget build(BuildContext context) {
    final scheme = ColorScheme.fromSeed(seedColor: _green, primary: _green);
    return MaterialApp(
      title: 'GridCast Maroc',
      debugShowCheckedModeBanner: false,
      locale: const Locale('fr'),
      supportedLocales: const [Locale('fr')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      theme: ThemeData(
        colorScheme: scheme,
        useMaterial3: true,
        scaffoldBackgroundColor: const Color(0xFFF3F6F4),
        cardTheme: const CardThemeData(elevation: 0, margin: EdgeInsets.zero, color: Colors.white),
        inputDecorationTheme: const InputDecorationTheme(border: OutlineInputBorder(), isDense: true),
      ),
      home: ForecastScreen(apiFactory: apiFactory, initialSettings: initialSettings),
    );
  }
}

// ---------- small helpers (no intl dependency) ----------
const _weekdays = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'];
const _months = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
  'novembre', 'décembre'];
String _two(int n) => n.toString().padLeft(2, '0');
String isoDate(DateTime d) => '${d.year}-${_two(d.month)}-${_two(d.day)}';
String shortDate(DateTime d) => '${_two(d.day)}/${_two(d.month)}/${d.year}';
String longDate(DateTime d) => '${_weekdays[d.weekday - 1]} ${d.day} ${_months[d.month - 1]} ${d.year}';

String weatherLabel(String source) => switch (source) {
      'history' => 'météo mesurée (historique)',
      'open-meteo-archive' => 'météo archivée Open-Meteo',
      'open-meteo-forecast' => 'prévision météo Open-Meteo',
      _ => source,
    };

/// Plain-language message for an API error, with what to do next.
String friendlyError(ApiException e, {DateRange? range}) {
  final span = range == null ? '' : ' Dates possibles : du ${shortDate(range.first)} au ${shortDate(range.last)}.';
  return switch (e.status) {
    0 => 'L\'API ne répond pas. Vérifie qu\'elle est lancée (make up) et l\'URL dans les réglages ⚙.',
    401 => 'Clé API absente ou invalide. Colle la clé dans les réglages ⚙.',
    404 => 'Série inconnue de l\'API.',
    422 => 'Pas assez de mesures avant cette date : le modèle a besoin des 8 jours précédents.$span',
    429 => 'Trop de requêtes en une minute. Attends un peu puis réessaie.',
    503 => 'Service momentanément indisponible (modèle en chargement ou météo injoignable). Réessaie.',
    _ => e.toString(),
  };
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
  DateTime? _date;                       // null = J+1
  Map<String, DateRange> _ranges = {};
  String? _rangesError;
  Forecast? _forecast;
  String? _error;
  bool _loading = false;

  DateRange? get _range => _ranges[_series.id];

  @override
  void initState() {
    super.initState();
    if (widget.initialSettings != null) {
      _settings = widget.initialSettings;
      _loadRanges();
    } else {
      AppSettings.load().then((s) {
        setState(() => _settings = s);
        _loadRanges();
      });
    }
  }

  GridcastApi _api(AppSettings s) =>
      (widget.apiFactory ?? (s) => GridcastApi(baseUrl: s.baseUrl, apiKey: s.apiKey))(s);

  Future<void> _loadRanges() async {
    final s = _settings;
    if (s == null || !s.isConfigured) return;
    try {
      final r = await _api(s).dateRanges();
      if (mounted) {
        setState(() {
          _ranges = r;
          _rangesError = null;
        });
      }
    } on ApiException catch (e) {
      if (mounted) setState(() => _rangesError = friendlyError(e));
    } catch (_) {
      // older API without dates: the date stays free
    }
  }

  Future<void> _load() async {
    final s = _settings;
    if (s == null || !s.isConfigured) {
      setState(() => _error = 'Configure l\'URL de l\'API et la clé dans les réglages ⚙.');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final f = await _api(s).forecast(_series, date: _date == null ? null : isoDate(_date!));
      setState(() => _forecast = f);
    } on ApiException catch (e) {
      setState(() {
        _forecast = null;
        _error = friendlyError(e, range: _range);
      });
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _pickDate() async {
    final r = _range;
    final now = DateTime.now();
    final first = r?.first ?? DateTime(2015), last = r?.last ?? DateTime(now.year + 1);
    var initial = _date ?? r?.last ?? now;
    if (initial.isBefore(first)) initial = first;
    if (initial.isAfter(last)) initial = last;
    final picked = await showDatePicker(
      context: context,
      firstDate: first,
      lastDate: last,
      initialDate: initial,
      helpText: 'Jour à prévoir',
    );
    if (picked != null) setState(() => _date = picked);
  }

  Future<void> _openSettings() async {
    final updated = await Navigator.of(context)
        .push<AppSettings>(MaterialPageRoute(builder: (_) => SettingsScreen(settings: _settings!)));
    if (updated != null) {
      await updated.save();
      setState(() => _settings = updated);
      _loadRanges();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: _dark,
        foregroundColor: Colors.white,
        titleSpacing: 16,
        title: const Row(children: [
          Icon(Icons.bolt, color: Color(0xFFF2A900)),
          SizedBox(width: 8),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('GridCast Maroc', style: TextStyle(fontWeight: FontWeight.w600)),
              Text('Prévision de la consommation électrique, heure par heure, pour le lendemain',
                  style: TextStyle(fontSize: 12, color: Colors.white70), overflow: TextOverflow.ellipsis),
            ]),
          ),
        ]),
        actions: [
          IconButton(
              key: const Key('settings'),
              tooltip: 'Réglages',
              icon: const Icon(Icons.settings),
              onPressed: _settings == null ? null : _openSettings),
        ],
      ),
      body: LayoutBuilder(builder: (context, c) {
        final wide = c.maxWidth >= 900;
        final controls = _controls(context);
        final results = _results(context);
        if (wide) {
          return Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            SizedBox(width: 380, child: ListView(padding: const EdgeInsets.all(20), children: [controls])),
            Expanded(child: ListView(padding: const EdgeInsets.fromLTRB(0, 20, 20, 20), children: results)),
          ]);
        }
        return ListView(
            padding: const EdgeInsets.all(16), children: [controls, const SizedBox(height: 16), ...results]);
      }),
    );
  }

  Widget _controls(BuildContext context) {
    final t = Theme.of(context).textTheme;
    final r = _range;
    final dateText = _date == null
        ? 'J+1 — lendemain de la dernière mesure${r == null ? '' : ' (${shortDate(r.last)})'}'
        : longDate(_date!);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text('Que veux-tu prévoir ?', style: t.titleMedium!.copyWith(fontWeight: FontWeight.w600)),
          const SizedBox(height: 16),
          DropdownButtonFormField<SeriesRef>(
            initialValue: _series,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Ville / zone', prefixIcon: Icon(Icons.location_on_outlined)),
            items: [
              for (final s in kSeries) DropdownMenuItem(value: s, child: Text(s.label, overflow: TextOverflow.ellipsis))
            ],
            onChanged: (s) => setState(() {
              _series = s ?? _series;
              final nr = _range;
              if (_date != null && nr != null && !nr.contains(_date!)) _date = null;
            }),
          ),
          const SizedBox(height: 16),
          InkWell(
            key: const Key('date'),
            onTap: _pickDate,
            borderRadius: BorderRadius.circular(4),
            child: InputDecorator(
              decoration: InputDecoration(
                labelText: 'Jour à prévoir',
                prefixIcon: const Icon(Icons.calendar_month_outlined),
                suffixIcon: _date == null
                    ? null
                    : IconButton(
                        tooltip: 'Revenir à J+1',
                        icon: const Icon(Icons.close),
                        onPressed: () => setState(() => _date = null)),
              ),
              child: Text(dateText),
            ),
          ),
          const SizedBox(height: 8),
          _rangeInfo(context),
          const SizedBox(height: 16),
          FilledButton.icon(
            key: const Key('forecast'),
            style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(48)),
            onPressed: _loading ? null : _load,
            icon: _loading
                ? const SizedBox(
                    width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.bolt),
            label: const Text('Prévoir'),
          ),
          if (_error != null) ...[
            const SizedBox(height: 16),
            _Banner(key: const Key('error'), icon: Icons.error_outline, text: _error!, error: true),
          ],
        ]),
      ),
    );
  }

  Widget _rangeInfo(BuildContext context) {
    final r = _range;
    final style = Theme.of(context).textTheme.bodySmall!.copyWith(color: Colors.black54);
    if (r == null) {
      return Text(
          _rangesError ??
              (_settings?.isConfigured ?? false
                  ? 'Chargement des dates disponibles…'
                  : 'Configure la clé API (⚙) pour voir les dates disponibles.'),
          style: style);
    }
    return Text(
      key: const Key('range'),
      'Dates disponibles : du ${shortDate(r.first)} au ${shortDate(r.last)}.\n'
      'Le modèle a besoin des 8 jours de mesures qui précèdent le jour prévu. '
      'En production, la dernière date avance chaque jour avec les nouvelles mesures.',
      style: style,
    );
  }

  List<Widget> _results(BuildContext context) {
    final f = _forecast;
    if (f == null) {
      return [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(32),
            child: Column(children: [
              Icon(Icons.show_chart, size: 56, color: _green.withValues(alpha: 0.5)),
              const SizedBox(height: 12),
              Text('Choisis une ville et un jour, puis « Prévoir ».',
                  textAlign: TextAlign.center, style: Theme.of(context).textTheme.titleMedium),
              const SizedBox(height: 8),
              const Text(
                'Tu obtiens les 24 valeurs horaires prévues, l\'heure du pic, et la version du modèle qui a '
                'répondu : chaque prévision est traçable jusqu\'à son entraînement dans MLflow.',
                textAlign: TextAlign.center,
                style: TextStyle(color: Colors.black54),
              ),
            ]),
          ),
        ),
      ];
    }
    final t = Theme.of(context).textTheme;
    final values = f.points.map((p) => p.value).toList();
    final mean = values.reduce((a, b) => a + b) / values.length;
    final minP = f.points.reduce((a, b) => a.value <= b.value ? a : b);
    final excessPct = mean == 0 ? 0.0 : 100 * (f.peakValue - mean) / mean;
    final threshold = _settings!.alertThresholdPct;
    final alert = excessPct > threshold;
    final label = kSeries.firstWhere((s) => s.id == f.seriesId, orElse: () => _series).label;
    String v(double x) => '${x.toStringAsFixed(1)} ${f.unit}';
    return [
      Text(label, style: t.headlineSmall!.copyWith(fontWeight: FontWeight.w600, color: _dark)),
      Text('Prévision pour le ${longDate(DateTime.parse(f.date))}', style: t.titleMedium),
      const SizedBox(height: 8),
      Wrap(spacing: 8, runSpacing: 8, children: [
        _Tag(Icons.memory, 'Modèle ${f.modelName} v${f.modelVersion} (${f.modelType})'),
        _Tag(Icons.cloud_outlined, weatherLabel(f.weatherSource)),
        if (f.servedBy.isNotEmpty) _Tag(Icons.dns_outlined, 'servi par ${f.servedBy}'),
      ]),
      const SizedBox(height: 16),
      _Banner(
        key: const Key('peak'),
        icon: alert ? Icons.warning_amber_rounded : Icons.check_circle_outline,
        error: alert,
        text: alert
            ? 'ALERTE pic : ${v(f.peakValue)} à ${f.peakHour} h, ${excessPct.toStringAsFixed(0)} % au-dessus de la '
                'moyenne (seuil ${threshold.toStringAsFixed(0)} %). Prévoir des moyens de production en plus.'
            : 'Pas d\'alerte : le pic dépasse la moyenne de ${excessPct.toStringAsFixed(0)} % '
                '(seuil ${threshold.toStringAsFixed(0)} %).',
      ),
      const SizedBox(height: 16),
      LayoutBuilder(builder: (context, c) {
        final cols = c.maxWidth >= 640 ? 4 : 2;
        final w = (c.maxWidth - 12 * (cols - 1)) / cols;
        return Wrap(spacing: 12, runSpacing: 12, children: [
          for (final k in [
            _Kpi('Pic', v(f.peakValue), 'à ${f.peakHour} h', const Color(0xFFC8553D)),
            _Kpi('Moyenne', v(mean), 'sur 24 h', _green),
            _Kpi('Creux', v(minP.value), 'à ${minP.hour} h', const Color(0xFF3A7CA5)),
            _Kpi('Pic / moyenne', '+${excessPct.toStringAsFixed(0)} %', 'seuil ${threshold.toStringAsFixed(0)} %',
                alert ? const Color(0xFFC8553D) : _green),
          ])
            SizedBox(width: w, child: k),
        ]);
      }),
      const SizedBox(height: 16),
      Card(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Consommation prévue heure par heure (${f.unit})', style: t.titleMedium),
            const SizedBox(height: 12),
            LoadChart(points: f.points, peakHour: f.peakHour),
          ]),
        ),
      ),
      const SizedBox(height: 16),
      Card(
        clipBehavior: Clip.antiAlias,
        child: ExpansionTile(
          title: const Text('Détail des 24 valeurs'),
          childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          children: [
            LayoutBuilder(builder: (context, c) {
              final cols = c.maxWidth >= 640 ? 6 : 3;
              final w = (c.maxWidth - 8 * (cols - 1)) / cols;
              return Wrap(spacing: 8, runSpacing: 8, children: [
                for (final p in f.points)
                  Container(
                    width: w,
                    padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 8),
                    decoration: BoxDecoration(
                      color: p.hour == f.peakHour ? const Color(0xFFF6DCD6) : const Color(0xFFE8F1EC),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text('${_two(p.hour)} h   ${p.value.toStringAsFixed(1)}'),
                  ),
              ]);
            }),
          ],
        ),
      ),
    ];
  }
}

class _Tag extends StatelessWidget {
  const _Tag(this.icon, this.text);
  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) => Chip(
        avatar: Icon(icon, size: 18, color: _green),
        label: Text(text),
        backgroundColor: Colors.white,
        side: const BorderSide(color: Color(0xFFD5DED9)),
        visualDensity: VisualDensity.compact,
      );
}

class _Banner extends StatelessWidget {
  const _Banner({super.key, required this.icon, required this.text, required this.error});
  final IconData icon;
  final String text;
  final bool error;

  @override
  Widget build(BuildContext context) {
    final fg = error ? const Color(0xFF9B2C1A) : _dark;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: error ? const Color(0xFFF6DCD6) : const Color(0xFFE0EFE7),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Icon(icon, color: fg),
        const SizedBox(width: 10),
        Expanded(child: Text(text, style: TextStyle(color: fg))),
      ]),
    );
  }
}

class _Kpi extends StatelessWidget {
  const _Kpi(this.title, this.value, this.sub, this.color);
  final String title, value, sub;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).textTheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(title, style: t.labelLarge!.copyWith(color: Colors.black54)),
          const SizedBox(height: 4),
          FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(value, style: t.headlineSmall!.copyWith(color: color, fontWeight: FontWeight.w700)),
          ),
          Text(sub, style: t.bodySmall!.copyWith(color: Colors.black54)),
        ]),
      ),
    );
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
  bool _showKey = false;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Réglages'), backgroundColor: _dark, foregroundColor: Colors.white),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 640),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              TextField(
                  key: const Key('url'),
                  controller: _url,
                  decoration: const InputDecoration(
                      labelText: 'URL de l\'API',
                      helperText: 'Web : localhost:8000 · émulateur : 10.0.2.2:8000 · Kubernetes : :8090')),
              const SizedBox(height: 20),
              TextField(
                  key: const Key('apikey'),
                  controller: _key,
                  obscureText: !_showKey,
                  decoration: InputDecoration(
                      labelText: 'Clé API (X-API-Key)',
                      helperText: 'Stockée uniquement sur cet appareil',
                      suffixIcon: IconButton(
                          icon: Icon(_showKey ? Icons.visibility_off : Icons.visibility),
                          onPressed: () => setState(() => _showKey = !_showKey)))),
              const SizedBox(height: 20),
              TextField(
                  key: const Key('threshold'),
                  controller: _threshold,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(
                      labelText: 'Seuil d\'alerte de pic (%)',
                      helperText: 'Alerte si le pic dépasse la moyenne du jour de plus de ce pourcentage')),
              const SizedBox(height: 24),
              FilledButton(
                key: const Key('save'),
                style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(48)),
                onPressed: () => Navigator.of(context).pop(AppSettings(
                  baseUrl: _url.text.trim(),
                  apiKey: _key.text.trim(),
                  alertThresholdPct: double.tryParse(_threshold.text.trim()) ?? widget.settings.alertThresholdPct,
                )),
                child: const Text('Enregistrer'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
