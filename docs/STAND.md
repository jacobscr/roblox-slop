# Stand

Zuletzt aktualisiert: 31.12.2026, 18:35 (Wien), von Jacobs PC (Etappe 1).

## Fertig
- Recherche: Fisch und Fangmechanik, UI-Regeln, KI-Arbeitsweise, @momentumcash, Geräte-Inventar (`docs/recherche/`).
- Konzept v1 (`docs/KONZEPT.md`) und technischer Plan (`docs/TECHNIK.md`).

## Etappe 1: Fundament in Studio (fertig bis auf zwei Punkte)
- **Einspielen:** `python tools/sync.py` (`--test`, `--only`, `--run`). HTTP und Netzwerk bleiben in Studio aus.
- **Tests in Studio:** `src/shared` 10.518 Prüfungen grün, LihFolk-Tests 40 von 40 grün.
- **Place:** Alte Testobjekte liegen in `ServerStorage.Archive`. `Workspace.World` und `Workspace.Dev` stehen. Roblox hat von sich aus keinen
  Fallschaden (Sturz aus 300 Studs: volle Gesundheit).
- **Ports und `client/Net`:** im Playtest geprüft (laden, speichern, neu laden, falsche Eingaben, zu viele Aufrufe). `Data.Request` beantwortet jetzt
  `DataService`, neue Profile kommen aus `Defaults.profile()`.
- **AlienBuilder:** alle 42 Aliens, höchstens 28 Teile (Galerie: 17 bis 27). Alle fünf Bewegungen, Blinzeln, `stop` und Löschen liefen im Playtest. 40 bewegte Aliens kosten
  1,4 ms pro Bild auf Jacobs PC. Galerie: `tools/gallery.luau`, Bilder in `docs/bilder/`.
- **Kritik der Galerie (vier Runden, jedes Mal ein neuer Prüfer):** 7,9 / 8,5 / 8,4 / 8,3. Ziel 8,5 also **nicht sicher erreicht**.
  Danach noch kleine Korrekturen (Lunafin, Tuftle, Wangen), die niemand mehr bewertet hat.
  Was bremst: Ellipsoide lassen sich nicht weich verbinden (Kanten), fast alle Gesichter ähneln sich, viele Aliens sind blau, Kleines verschwindet bei 64 px.
- **Vergleich `GenerationService` (ein Alien):** 17 Sekunden, 3.866 Dreiecke, glatter Körper, aber leeres Gesicht und ein einziges Teil (kein Blinzeln,
  keine Farbvarianten). Ergebnis nur als Bild behalten (`docs/bilder/vergleich-generiert.jpg`).

**Offen aus Etappe 1:** Strict-Fehler im Fenster „Skriptanalyse“ (braucht Bildschirm-Übernahme, Jacob war nicht da). Uploads (Ordner nicht freigegeben).

**In Studio liegen bisher nur** `src/shared`, `src/server/Ports`, `src/client/Net` und ein kleines `Main`. Dienste und Client-Logik kommen mit Etappe 2.

## Geschrieben, aber noch nie ausgeführt (in Studio prüfen!)
- `src/server/` (Main, 12 Dienste, ProfileOps, WorldMap, DebugService).
- `src/client/` (Main, State, Controller, Util). Es fehlt noch `UI/**`.
- Baupläne `docs/welt/*.md` (Zahlen gerechnet, nichts gebaut).

## Danach
- 2. Zusammenführen in Studio: alles einspielen, Strict-Fehler beheben, `docs/test-plan-server.md` abarbeiten, Kiosk-Nähe (TECHNIK 12) einbauen.
- 3. Bubble Meadow nach Bauplan bauen, erster kompletter Durchlauf: landen, fangen, verkaufen, aufrüsten, speichern.
- 4. UI mit dem LihFolk-Kit: HUD, Fang-Anzeige, Enthüllungskarte, Rucksack, Kiosk, Buch, Sternkarte, Toasts, Pip.
- 5. Die drei anderen Landeplätze, Reisen, Tag/Nacht, Wetter.
- 6. Feinschliff: Ton, Effekte, Spielgefühl der drei häufigsten Aktionen, Handy-Ansicht, Leistung. Screenshots.

## Wartet auf Jacob
- Uploads sind erlaubt (Karte vom 31.12., 18:19). Es fehlt die Ordnerfreigabe, die nur Jacob selbst klicken kann: Studio-Startseite > Background agents >
  Permissions > Ordner `D:\LihFolk\LihFolk Asset Pack`.
- Kurze Bildschirm-Übernahme für die Skriptanalyse in Studio.

## Nicht geprüft
- Alle Zahlen des Minispiels und der Wirtschaft sind simuliert, nicht mit Menschen getestet.
- `src/server/Services` und die Client-Logik sind noch nie gelaufen.
- Zwei Spieler gleichzeitig, Sitzungssperre und Ladefehler. LihFolk-UI nur geladen, nicht angesehen.
- Aliens auf einem Handy (Leistung, Aussehen), in echter Spielbeleuchtung und als Wettervariante.
