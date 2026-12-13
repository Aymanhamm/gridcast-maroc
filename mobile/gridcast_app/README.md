# GridCast Maroc — application mobile (Flutter)

Client Android de l'API GridCast : choix d'une série, prévision J+1 sur 24 h (courbe et valeurs), version du modèle
servi, pod qui a répondu, et **alerte de pic** quand le pic dépasse la moyenne du jour d'un seuil réglable.

| Fichier | Rôle |
|---|---|
| `lib/api.dart` | client HTTP : `GET /forecast?city=&zone=[&date=]` avec l'en-tête `X-API-Key` ; les 7 séries |
| `lib/settings.dart` | URL de l'API, clé, seuil d'alerte (stockés sur l'appareil, `shared_preferences`) |
| `lib/main.dart` | écran de prévision et écran de réglages |
| `lib/load_chart.dart` | courbe 24 h (CustomPainter, sans dépendance de graphique) |
| `test/widget_test.dart` | tests : en-tête de clé, erreurs HTTP, affichage de la version et de l'alerte |

URL depuis l'émulateur Android : `http://10.0.2.2:8000` (API docker-compose) ou `http://10.0.2.2:8095` (Kubernetes).
Sans date, l'API renvoie J+1, c'est-à-dire le lendemain de la dernière mesure ; avec le simulateur, c'est le « demain » du rejeu.

```powershell
flutter test               # 3 tests
flutter run                # sur l'émulateur (guide 08)
flutter build apk --release
```

Lancement, configuration et construction de l'APK : [guide 08](../../docs/guide_manuel/08_flutter.md).
