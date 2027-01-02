# Klang: Rezept

Alles Hörbare kommt von hier. Code: `Config/Sounds` (Aufnahmen), `Config/Soundscape` (was wo klingt), `Logic/FlightAudio`, `Logic/Soundscape`, `Logic/Playlist`, `Logic/HazardAudio` (Gefahren), dazu vier Controller. Einbau und Tests: `docs/integration/klang.md`.

## Grundsätze
- **Nie ganz still.** Jeder Ort hat ein leises Bett, darüber nahe Quellen, selten ein einzelner Ruf.
- **Jeder Ton hat einen Grund im Bild.** Fall, Bach, Windrad, Höhle stehen mit Koordinaten in den Daten. Wer etwas verschiebt, verschiebt es dort mit.
- **Fremd, aber nicht gruselig:** irdische Tiere laufen mit Tempo 0,5 bis 0,8. Musik selten und ruhig, 80 bis 200 Sekunden Pause.
- **Handy mitdenken:** Unter 250 Hz hört man dort nichts. Jedes wichtige Geräusch braucht einen Anteil zwischen 300 und 4000 Hz.

## Neuen Ton finden
1. `python3 tools/sound_find.py search "cave drips:10" "@calm ambient:120"`: nur die zwei lizenzierten Bibliotheken (Pro Sound Effects, APM). Kein Upload, kostenlos. Nichts von anderen Konten, dort liegen viele Töne aus fremden Spielen.
2. `python3 tools/sound_find.py measure ID ID`. Gut für eine Schleife: `wobble` unter 3, `head` und `tail` nahe 0, über 25 Sekunden. Leiser als −45 LUFS geht nicht laut genug.
3. In `Config/Sounds` eintragen: ID, gemessene LUFS, Anfang, Ende, Naht. Danach bedeutet Lautstärke 1 bei jeder Aufnahme dasselbe (−20 LUFS).
4. In `Config/Soundscape` einen Platz geben. Richtwerte: Bett 0,1 bis 0,4, Quelle aus der Nähe 0,4 bis 0,8, Ruf 0,05 bis 0,2.

## Neuer Ort
`beds` (überall), `calls` (ab und zu, aus einer Richtung), `zones` (Viertel und Höhlen: `keep` = wie viel vom Ort bleibt, `indoor` = Hall), `points` (feste Quellen, mehrere Punkte = Fluss, der mitläuft).
Solange der Ort noch nicht nach Plan steht: `isReady = false`, dann klingen nur Bett und Rufe. Etwa 30 Zeilen je Ort reichen.

## Prüfen ohne Studio
| Befehl | zeigt |
|---|---|
| `lune run tools/sound_places.luau meadow list` | was an jedem Halt spielt und wie laut |
| `lune run tools/sound_places.luau meadow \| python3 tools/sound_preview.py X.mp3` | Hörprobe und Pegel je Sekunde: ruhiger Ort −38 bis −32 dB, Fall und Sturm −27 bis −22, unter −45 ist ein Loch |
| `lune run tools/sound_flight.luau 0 \| …` | dasselbe für einen Flug |
| `lune run tools/sound_hazards.luau sandstorm \| …` | Sturm, auch `static_storm`, `blizzard`, `water`, `hull` |
| `lune run tools/test_flight_sound_lune.luau`, `test_soundscape_lune.luau`, `test_hazard_sound_lune.luau` | die echten Controller: keine Lücke, Neustart nach Abbruch, nichts sammelt sich an |

## Gelernt
- Ein einzelner Startton ist kein Flugton. Alles, was länger als ein paar Sekunden dauert, ist eine Schleife, die sich selbst wieder startet (`Util/SoundLoop`).
- `Looping` eines Players knackt bei Aufnahmen mit Ein- und Ausblende. Zwei Player, die sich abwechseln, nicht.
- Die Entfernung rechnet unsere Logik, die Engine nur die Richtung. So stimmen Test, Hörprobe und Spiel überein.
- Höhlen brauchen eine flache Form, sonst hallt die Wiese darüber.
- Freie Schritte in guter Qualität gibt es dort nicht. Es bleibt bei den Schritten von Roblox, dazu Rascheln im Gras und Waten im Wasser.
