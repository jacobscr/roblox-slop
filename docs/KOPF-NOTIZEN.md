# Notizen des Kopfes (für eine Übergabe an Opus)

Stand 31.12.2026, etwa 21:45 (Wien).

## Wie gearbeitet wird
- Der Kopf (Cloud, Branch `claude/project-thread-n47l67`) entscheidet Konzept und Verträge, lässt Opus-Unteragenten in der Cloud entwerfen
  (nur neue Dateien, nie Vertragsdateien parallel zum PC ändern) und führt die Branches zusammen.
- Gebaut und getestet wird nur von der Sitzung auf Jacobs PC (Branch `claude/project-thread-m9ctyg`, Studio, Place Speichertest). Sie bekommt Aufträge
  als Etappen. Ihre Berichte nennen: im Playtest belegt, Noten mit Mängellisten, Vertragsänderungen, nicht geprüft, Commit.
- Jacob schreibt vom Handy, will Bilder und wenig Rückfragen. Uploads auf sein Konto nur mit seinem eigenen Ja (Karte). Schutzsperren nie umgehen.

## Jacobs Entscheidungen
- Kein Kampf, Aliens niedlich (außer den mythischen), so benutzerfreundlich wie möglich, zwei Planeten, das ganze System.
- Assets selbst bauen, genau und gut (kein Pack-Upload). Erlaubt: 21 Bilder für Bubble Meadow, dazu bis zu 100 weitere selbst gemachte Bilder
  (Himmel der drei anderen Orte, Menüsymbole, Bodenbilder).
- 21:02: Orte so groß und umfangreich wie eine Fisch-Insel, es muss mehr passieren (KONZEPT 12).

## Laufende Etappen auf dem PC
- 3a: Minispiel nachschärfen, restliche Oberfläche, Systeme belegen.
- 4: Bubble Meadow groß (4.1 Graubau mit Bildern für Jacob, 4.2 neue Systeme einbauen, 4.3 Viertel für Viertel, 4.4 ganzer Ort).

## Danach
- 5: Jacob die große Wiese zeigen. Wenn sie passt: Pink Dunes, Crystal Hollow, Frost Lake groß nach `docs/welt/ausbau-andere-orte.md`.
  Die kleinen Entwürfe (`world/*.luau`, `docs/welt/ENTWURF-HINWEISE.md`) werden der Kern. Detail-Baupläne je Ort zuerst in der Cloud entwerfen lassen.
- 6: Reisen, Tag und Nacht, Wetter auf allen Orten, Töne und Musik, Leistung auf echten Handys, zwei Spieler gleichzeitig, Gamepad.
- Offen für Jacob: einmal selbst spielen (Gefühl des Fangens), Blick in die Skriptanalyse am PC.

## Stand 31.12.2026, 23:55 (Kopf)
- **Jacobs Richtung seit 22:30:** Welt nicht flach und überall etwas los; Weltraum als Meer mit freiem Flug und Landung wie No Man's Sky; viel mehr Opus parallel;
  Modelle selbst modellieren; **kein Niedlichkeits-Kitsch** („die ganzen assets sind nicht gut“). Verbindlich: `docs/STIL.md` (Fassung 2), KONZEPT §12 (Fassung 3) und §13.
- **Läuft auf dem PC:** Stilprobe (150 × 150, Blender-Modelle, zwei Farbfassungen, Bilder `stilprobe-*.jpg`). Danach grauer Flugtest nach `docs/integration/flight.md` §5.
  Ausrollen auf Bubble Meadow erst nach Jacobs Ja zum Stil.
- **Offene Karte an Jacob:** bis zu 200 selbst gemachte 3D-Modelle privat hochladen (Weg: `tools/upload_models.py`, EditableMesh, kein Upload-Ordner). Ohne sein Ja nichts hochladen.
  Antwort wörtlich an den PC weitergeben.
- **Cloud-Welle 2 liegt im Repo, nie in Studio gelaufen:** `world/Meadow3Plan.luau` und `world/Relief3.luau` (Lage und Höhen, gebaut wird mit `world/Landforms.luau` vom PC),
  `world/meadow3/*` und `world/space/*` (nur Maßvorlagen, alter Stil), Weltraum-Daten und Flug-Code, Fassung-3-Baupläne für Dunes, Hollow, Lake (Namen noch zu zuckrig).
- **Beim Koordinator angefragt:** zwei eigene Threads (Weltraum-Systeme fertig schreiben; Stilbibel für Kreaturen und Welten). Deren Branches mergen.
- **Lehre:** Ein Agent-Aufruf blockiert den Kopf rund 30 Minuten, Jacob schreibt in der Zeit ins Leere. Große Wellen nur starten, wenn gerade nichts auf Antwort wartet,
  sonst eigene Threads über den Koordinator. Graubau und Zwischenstände im alten Stil nicht mehr als Vorschau zeigen.

## Nachtrag 01.01.2027, 00:20 (Kopf)
- Eingemergt: `docs/stil/kreaturen.md`, `docs/stil/welten.md` (Thread B, Branch ql17io) und der Weltraum-Code (Thread A, Branch y7hmuu): Einstieg
  `docs/integration/weltraum-reihenfolge.md`, Änderungen an bestehenden Dateien als `docs/integration/weltraum.patch`. Nichts davon lief in Studio.
- Jacob: „du darfst immer hochladen“ (Regel in CLAUDE.md). Karte 200 Modelle: Ja.
- Offen für den PC zu klären: Aliens als getrennte Teile oder ein Netz mit Knochen (Upload-Zahl).

## Stand 01.01.2027, 20:35
- **Mehr Fable (Jacob, 20:32: „verwende mehr fable auch in den subagents“).** Karte 20:33: „Ja, Fable auf dem PC nutzen“ (Kartentext: PC und Helfer laufen ab jetzt mit Fable, kann Nutzungsguthaben verbrauchen). Gerät startet Helfer fürs Modellieren, Texturen und Prüfen mit Fable, Kleinkram bleibt bei Opus. Zeichen-Threads ebenso.
- Heldenstücke: Anleitung `docs/stil/heldenstuecke.md`, Vorlagen in `docs/konzept-art/` (Tiere: TIERE.md, Werkzeuge: README.md). Pilot gebaut (Tuftle, Solmellow, Can Lamp, Heliograph). Übrige Tiere und Werkzeuge im Bau. Threads zeichnen Pink Dunes, Crystal Hollow und Frost Lake, Starsea.
- Fanggründe (KONZEPT 14) laufen im Place, 39 Flächen, Version 321 gespeichert.
- Offen von Jacob: Arm mit Beamer beim Laufen unnatürlich (18:48), neue Tragehaltung geschrieben, Test steht aus.
- Gerät bekommt Jacobs Thread-Nachrichten teils Stunden verspätet. Alte nicht mehr beantworten lassen.
- **Fable nur, wo wirklich nötig (Jacob, 20:41: „ja nimm dable wenn dus wirklich brauchst“).** Ersetzt „mehr Fable“. Fable für Tiere ab selten, Werkzeugstufen 3 bis 5, neue Raketen, Stücke unter Ziel nach zwei Opus-Runden und deren Schlussprüfer. Sonst Opus.
- Jacob, 20:40 („das passt“): Hopper ist das Startschiff, sein jetziges Schiff wird Stufe 1 (Scout).
- **Alles auf Opus (Jacob, 22:59: „alles jetzt auf opus“).** Ersetzt alle Fable-Regeln oben. Kopf, Gerät, Helfer, Prüfer und Threads laufen mit Opus. Fable erst wieder, wenn Jacob es ausdrücklich sagt.
- Zeichnungen fertig: Bubble Meadow, Pink Dunes, Starsea, Werkzeuge. In Arbeit: Crystal Hollow und Frost Lake.

## 02.01.2027, 00:42: Nach Bubble Meadow ist Schluss
- Jacob wörtlich: „okay dann stop wenn du fertig mit bubble meadow bist“. Pink Dunes und alles Weitere nicht anfangen, bis er es neu sagt. Gilt vor allen älteren Plänen in diesem Repo.
- Noch offen für Bubble Meadow: Fundstücke aus der Bildprüfung (Schiff im Landefeld bei Stufe 0, breite Raketen nahe an Bäumen, Schulterkamera mit Rucksack, Hinweis am Rand des Fanggrunds), schwache Technikteile,
  Tests (zwei Spieler, Bahn, Leistung, Handy, Gamepad), Kritikerrunde, letzter Spieltest, speichern, melden.
- Der Test zum Fangen im All ist nicht mehr dabei. Jacob kennt Version 362 mit Bildern.
- 01:29, Jacob wörtlich: „jetzt fertig machen und nur noch deine ausstehenden aufgaben beenden. sieht schon echt super aus“. Nichts Neues mehr, nur echte Fehler beheben, Ideen nur notieren.

## 02.01.2027, kurz vor 2 Uhr: Bubble Meadow abgeschlossen, Version 381
- Gestoppt, der PC arbeitet nicht mehr. Weiter erst, wenn Jacob es sagt. Stand und offene Liste: `docs/STAND.md`, Abschnitt „Abschluss Bubble Meadow“.
- Beim Weitermachen zuerst: Geländeänderung am Aussichtssteg aus `local/hero/zip/` auf dem PC in `highland.py` übernehmen, sonst überschreibt ein Neubau sie.
- Dann: Sternkarte bietet Pink Dunes im alten Stand an, Fangen im All ungetestet.
- Bilder `abschluss-dorfbruecke`, `-landefeld`, `-wasserfaelle` stammen von kurz vor den letzten Korrekturen, nur `-aussicht` zeigt den Endstand.
- Am Aussichtssteg sind die Bodenarten auf etwa 30 mal 36 Studs neu gesetzt (nach Bauplan, angesehen), nicht punktgenau wie vorher. Alter Boden: Version 374.

## 02.01.2027, 02:32: Weiter mit Pink Dunes
- Jacob nach dem Spielen von Version 381: Umgebung „sieht richtig gut aus“, für die nächsten Planeten alles Gelernte umsetzen. Der Stopp nach Bubble Meadow ist damit aufgehoben.
- Gültiger Plan: `docs/welt/pompom_dunes_fassung4.md`. Zuerst Stilprobe um (55, 10).
- Drei eigene Threads arbeiten parallel: Fangsystem, Flugton und Klang, Vorschaubilder der Sternkarte. Sie schreiben Code und Dateien auf ihren Branches, der Kopf mergt, nur der PC schreibt in Studio.
- 02:34, Jacob: alles Gute dokumentieren, Opus wo nötig, Sonnet für Einfaches. Umgesetzt: `docs/REZEPTE.md`, kurzer `STAND.md`, Archiv, neue Leseregel in `CLAUDE.md`.
