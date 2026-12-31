# Stand

Zuletzt aktualisiert: 31.12.2026, 18:10 (Wien), vom Kopf.

## Fertig
- Recherche: Fisch und Fangmechanik, UI-Regeln, KI-Arbeitsweise, @momentumcash, Geräte-Inventar (`docs/recherche/`).
- Konzept v1 (`docs/KONZEPT.md`) und technischer Plan (`docs/TECHNIK.md`).

## Läuft gerade
| Etappe | Wer | Ergebnis |
|---|---|---|
| 1. Fundament in Studio: Sync, Tests von `src/shared`, LihFolk-Module, Ports, AlienBuilder mit Galerie | Opus auf Jacobs PC | Place „Speichertest“ |

## Geschrieben, aber noch nie ausgeführt (in Studio prüfen!)
- `src/shared/` (Config, Logic, Types, Net, Signal, Tests), `tools/run_tests.luau`, `tools/pacing_sim.py` (Python, gelaufen).
- `src/server/` (Main, 12 Dienste, ProfileOps, WorldMap, DebugService). Es fehlen noch `Ports/DataPort`, `Ports/NetPort`.
- `src/client/` (Main, State, Controller, Util). Es fehlen noch `Net.luau` und `UI/**`.
- Baupläne `docs/welt/*.md` (Zahlen gerechnet, nichts gebaut).

## Danach
- 2. Zusammenführen in Studio: alles einspielen, Strict-Fehler beheben, `docs/test-plan-server.md` abarbeiten, Kiosk-Nähe (TECHNIK 12) einbauen.
- 3. Bubble Meadow nach Bauplan bauen, erster kompletter Durchlauf: landen, fangen, verkaufen, aufrüsten, speichern.
- 4. UI mit dem LihFolk-Kit: HUD, Fang-Anzeige, Enthüllungskarte, Rucksack, Kiosk, Buch, Sternkarte, Toasts, Pip.
- 5. Die drei anderen Landeplätze, Reisen, Tag/Nacht, Wetter.
- 6. Feinschliff: Ton, Effekte, Spielgefühl der drei häufigsten Aktionen, Handy-Ansicht, Leistung. Screenshots.

## Wartet auf Jacob
- Upload-Ordner in Studio freigeben und Uploads zustimmen (Entscheidungskarte im Thread).

## Nicht geprüft
- Alle Zahlen des Minispiels und der Wirtschaft sind simuliert, nicht mit Menschen getestet.
- Kein Luau-Code aus der Cloud ist bisher gelaufen.
