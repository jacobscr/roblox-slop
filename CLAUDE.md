# roblox-slop – Regeln für alle Claude-Sitzungen

Dieses Repo gehört Jacob. Aktuelles Projekt: **Star Pals** (Arbeitstitel), ein Fisch-artiges Sammelspiel im Weltraum.

## Zuerst lesen, mehr nicht
1. `docs/STAND.md` – was fertig ist und was läuft. Nach jeder Etappe aktualisieren, höchstens 60 Zeilen.
2. `docs/REZEPTE.md` – wie wir bauen, was gut geworden ist, welches Werkzeug wofür. **Gilt für jede Arbeit an Welt, Modellen und Studio.**
3. Nur das Thema, das du anfasst: Spiel `docs/KONZEPT.md`, Fangen `docs/FANGSYSTEM.md`, Klang `docs/stil/klang.md`, Aussehen `docs/STIL.md`, Code und Verträge `docs/TECHNIK.md` und `docs/integration/`, Fangtiere und Ausrüstung `docs/stil/heldenstuecke.md`, Orte `docs/welt/`.
   Erst mit `grep -n '^#'` die Abschnitte ansehen, dann nur den passenden lesen. `docs/recherche/`, `docs/archiv/` und `docs/WORKFLOW-LEHREN.md` nur durchsuchen.

## Modelle und Tokens (Jacob, 02.01.2027, 02:34: „ab jetzt mit opus arbeiten wo du es brauchst. bei einfachen tasks sonnet“)
- **Opus**, wo es nötig ist: Gelände, Modellieren, Spielsysteme, Fehlersuche, Kritik, Planung. **Sonnet** für einfache Aufgaben: Skripte laufen lassen, hochladen, Bildbögen, Listen, kleine klare Änderungen. Kein Fable.
- **Sparsam** (Jacob, 02.01.2027, 03:02: „mach calmer, mach auch Sonnet Threads, mach nicht zu viel … Opus Mittel“): Aufwand mittel, höchstens zwei Helfer zugleich, eine Prüfrunde je Etappe, danach nur nachprüfen, was sich geändert hat. Keine Verschönerungsrunden ohne Auftrag.
- Was gut geworden ist, wird dokumentiert („alle dinge die du gut gemacht hast sollen dokumentiert werden damit es auch tokensparender wird“): eine Zeile in `docs/REZEPTE.md`, alten Satz ersetzen statt anhängen.

## Feste Regeln
- Mit Jacob Deutsch, kurz und einfach. Im Spiel und im Code Englisch.
- Gebaut wird im Place **Speichertest** (PlaceId 87060657048024). Vor jedem Schreibzugriff `list_roblox_studios` und die PlaceId prüfen.
  Andere offene Places nie anfassen.
- Nach jeder Etappe `save_place`. Nie veröffentlichen. Nie während eines Playtests speichern.
- Immer nur ein Agent schreibt in Studio oder macht einen Playtest. Code entwerfen dürfen mehrere parallel.
- Kein Kampf im Spiel. Keine Robux-Käufe in v1.
- Stil nach `docs/STIL.md` (Fassung 2): glaubwürdiger fremder Planet, kein Niedlichkeits-Kitsch, echte Modelle aus Blender, keine Gesichter auf Landschaft.
  Aliens sympathisch, aber als echte Tierarten, die mythischen mächtig und etwas unheimlich. Erst Stilprobe, dann ausrollen.
- **Technik im Baukasten-Stil (Jacob, 01.01.2027, 17:12: „Ich finde den Kerbal Space Program Stil auch klasse … vor allem in den Raumschiffen … aber auch, wenn es geht, woanders“):**
  Alles Gebaute sichtbar aus Teilen gesteckt, weiß, grau, Orange als Warnfarbe, ehrliche Mechanik, Gebrauchsspuren. Nur die Bauweise übernehmen, keine fremden Teile oder Figuren. `docs/STIL.md`, Abschnitt Technik.
- **Heldenstücke (Jacob, 01.01.2027, 17:40: „modelliere alles was der spieler aquiren kann danach“):** Alles, was man fängt, kauft oder ausrüstet, wird nach `docs/stil/heldenstuecke.md` gebaut:
  erst Steckbrief und gezeichnete Vorlage, dann Rohform mit Umriss-Test in Schwarz, dann Einzelheiten, zuletzt Farbe. Die Datei samt Fehlerliste vor jedem Bau lesen.
- **Platzierung, ab jetzt immer (Jacob, 01.01.2027):** Jedes Objekt braucht einen Grund, warum es genau dort steht. Nichts nur zum Füllen. Nichts auf Wegen.
  Nichts steckt im Gelände oder schwebt. Lieber viele verschiedene Modelle, jedes selten, als wenige sehr oft. Einzelheiten und Prüfung: `docs/STIL.md`, Abschnitt Platzierung.
- **Erst denken, dann bauen (Jacob, 01.01.2027: „bitte überleg mehr, wenn du was platzierst, wenn du was baust“):** Jedes Modell und jede Stelle vor der
  Lieferung von allen Seiten ansehen (vorn, hinten, seitlich, oben, unten, nah, fern, Tag und Nacht) und so prüfen, wie ein Spieler hinkommt und hinschaut.
  Schilder: Schrift nur vorn, mittig, nichts scheint durch, kein Pfosten durch die Schrift. Fehler, die Jacob findet, als Regel und als Prüfschritt festhalten.
- **Vorbilder und Recherche (Jacob, 01.01.2027):** Zwischendurch jederzeit recherchieren, damit es gut aussieht. Einfluss bei etablierten Spielen suchen
  (No Man's Sky, Fisch und andere): Aufbau und Logik übernehmen, keine fremden Modelle, Namen oder Figuren nachbauen. Siehe `docs/recherche/vorbilder.md` (entsteht).
- Vor jedem System: LihFolk-Vault durchsuchen (`vault.py`) und `get_best_practices` fragen. Fertige LihFolk-Module nutzen, wo es passt,
  aber erst in Studio testen (sie sind laut Skill ungetestet).
- **LihFolk-Asset-Pack wird nicht gebraucht (Jacob, 01.01.2027, 13:53: „du machst das schon richtig gut mit dem 3D-Modellieren“).** Modelle selbst bauen, keine weiteren Pack-Uploads.
- **Viele Fanggründe wie das Wasser in Fisch (Jacob, 01.01.2027: „Nicht überall, aber halt schon wirklich viel wie bei Fisch“):** Gefangen wird in vielen großen Flächen aus Deckung (hohes Gras, Schilf, Farn, Geröll), nicht nur an einzelnen Stellen und nicht auf jedem Fleck. System: `docs/KONZEPT.md`, Abschnitt 14.
- LihFolk-Code, Vault-Texte und Pack-Dateien nie ins Git (Lizenz, das Repo ist öffentlich). Nur eigene Adapter und Asset-IDs.
- Uploads auf Jacobs Roblox-Konto: Jacob schrieb am 31.12.2026, 23:51 wörtlich „du darfst immer hochladen“ (davor Karten: 100 Bilder, 200 Modelle).
  Lesart des Kopfes: selbst gemachte Bilder und Modelle für dieses Spiel dürfen ohne neue Frage hochgeladen werden. Weiter gilt: nur privat, nur fertige
  Fassungen, bei neuem Weg zuerst ein Testmodell, jede ID mit Zähler in `docs/assets.md`. Nicht gedeckt: LihFolk-Dateien, Veröffentlichen des Place,
  alles Öffentliche, Käufe. „Enable Mesh / Image APIs“ und den Upload-Ordner in Studio nicht anfassen, Sperren nie umgehen.
- Der Server entscheidet alles mit Wert. Dem Client nie trauen. Eine Stelle für Remotes.
- Nichts als fertig melden, was nicht im Playtest lief. Ungeprüftes ausdrücklich nennen.
- Jede Lieferung geht durch das Qualitätstor in `docs/TECHNIK.md`, Abschnitt 8.
- Fehler im Ablauf in `docs/WORKFLOW-LEHREN.md` festhalten, damit sie nicht wieder passieren.

## Git
Jede Sitzung pusht nur auf ihren eigenen Branch. Der Kopf arbeitet auf `claude/project-thread-n47l67` und führt die Arbeit zusammen.
Vor Arbeitsbeginn den Branch des Kopfes holen und mergen. Kleine, häufige Commits.
