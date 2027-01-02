# Rezepte: was gut geworden ist und wie man es wiederholt

Kurzfassung für alle, die bauen (Stand Version 381). **Diese Datei reicht für den Anfang.** Andere Dateien nur öffnen, wenn hier darauf verwiesen wird, und dann nur den genannten Abschnitt.
Jacobs Urteil: „sieht schon echt super aus“, „die umgebung hat es in sich“. Was hier steht, hat im Spiel funktioniert. Neues Gelerntes hier in **eine** Zeile schreiben, den alten Satz ersetzen statt anhängen.

## 1. Tokens sparen
- **Modell:** Opus für Gelände, Modellieren, Spielsysteme, Fehlersuche, Kritik, Planung. Sonnet für einfache Arbeit: Skripte laufen lassen und Ergebnis melden, Hochladen, Bestücken, Bildbögen, ID-Listen, Texte nachziehen, kleine klare Änderungen. Scheitert Sonnet einmal, übernimmt Opus.
- **Auftrag an Helfer:** Ziel, zwei bis vier Dateien mit Abschnitt, Ergebnisform, Grenze. Nie „lies docs/“. Antwort höchstens 15 Zeilen.
- **Ausgaben in eine Datei**, davon nur Zusammenfassung und FAIL-Zeilen lesen. Zahl der Ergebnisse gegen die erwartete Zahl prüfen.
- **Bilder als ein Bogen** (`tools/contact.py`), nicht einzeln. Erst klein ansehen, nur Auffälliges groß.
- **Nur Betroffenes neu prüfen.** Großer Spieltest und Einheitstests einmal vor dem Speichern.
- Vorhandenes wiederverwenden: Blender-Helfer (Abschnitt 3), `world/`-Bausteine (Abschnitt 2), fertige IDs (`world/model_ids.json`).
- Eine Kritikerrunde je Viertel, nicht je Modell. Ausnahme: Heldenstücke.

## 2. Gelände und Umgebung
Reihenfolge: **Plan in Zahlen → Relief ohne Studio prüfen → Gelände → Wasser → Ferne und Licht → Wege ablaufen → große Modelle → Bewuchs → Fanggründe → Leben.**

| Schritt | Womit | Was es gut macht |
|---|---|---|
| Plan | `world/<Ort>Plan.luau`, Prüfer wie `tools/dunes3_check.py` | Höhenunterschied ab 140 Studs, Wege bis 32°, ein Riese je Viertel |
| Fels und Boden | `world/Highland.luau` (`Spec`), Farben nur in `world/Look.luau` | Gesteinsschichten mit Überhang, Bodenart folgt Hang, Höhe, Wasser und Wald |
| Fluss | `Highland.river` | waagrechte Strecken mit Schwellen statt schräger Wasserfläche, dunkler Uferrand (`highland.py shores`) |
| Wasserfall | `tools/falls.py` | Stränge folgen dem gemessenen Fels von Sims zu Sims |
| Wandkanten | Modelle aus `geology.py`, Geröllfuß | Terrain gibt die Masse, Modelle geben die Kante |
| Höhlen | `caves.py`, `caves3.py`, `cave_walls.py` | jede Höhle mit eigenem Modell, hinter der Verkleidung 5 Studs Luft, **an jeder Öffnung ein dicker Felsrahmen bis ins Gelände** (`STIL.md`, Höhleneingänge) |
| Ferne | `backdrop.py`, `horizon.py`, `far_stone.py` | drei Schichten und Wolkenmeer, Dichtegitter mit harten Kanten |
| Klang | `Config/Soundscape`, `docs/stil/klang.md` | neuer Ort in etwa 30 Zeilen Daten, Hörprobe ohne Studio |
| Bewuchs | `world/Growth.luau`, danach `world/Tidy.luau` | Gruppen mit Grund, 1 groß, 3 mittel, 7 klein, daneben eine Lücke; Ruheliste `quiet` für Wege und Eingänge |
| Bauten setzen | `world/Place.luau`, Listen über `tools/places.py` | Modelle stoßen nie selbst, nur ihre unsichtbaren Kästen aus `world/anchors/` |
| Ganzer neuer Ort | `tools/dunes4/relief.py`, `voxels.py`, `sample.py` | Landform als eine Python-Datei, Karte und Zahlen in Sekunden ohne Studio, Gelände in 4 Sekunden geschrieben, Modelle holen ihre Höhe aus demselben Relief |
| Wände, die umschließen | `tools/hollow4/land.py` (`SHELL`), `voxels.py`, `layout.py shell` | Terrain hängt über, darauf Wandstücke aus dünnen schrägen Platten (`hollow.py beds`), eines je Himmelsrichtung, damit alle gleich fallen |
| Fanggründe | `tools/grounds.py`, `cover.py`, `tools/dunes4/grounds.py` | Flächen wachsen aus dem Gelände, Aussehen und Regel aus derselben Datei. Besondere Plätze zuerst sperren, dann Flächen wachsen lassen |
| Lebendigkeit | `world/Lively.luau`, `tools/liveliness.py` | Bewegung nur im Client, je Punkt gemessen |

**Was das Bild trägt:** eine Entstehungsgeschichte für den Fels, Dunst erst ab Entfernung (`haze` und `glare` bleiben 0), flache Sonne, ein Riese hinter jeder Biegung, drei Ebenen übereinander, viel Natur und wenige Gegenstände.
**Immer wieder falsch gewesen:** Steg unter dem Wasserspiegel, breites Modell über der Kante, Gras durch Platten, Seil endet in der Luft, Bewuchs auf der Strecke. **Vor** dem Setzen `placement.py fit` (Überschneidung, Abstand, Weg, freier Zugang), danach einmal `check`.
Gelände nur mit `WriteVoxelChannels` ändern. `highland.py build` räumt den ganzen Ort ab, danach Bewuchs, Ufer und Code neu. Handarbeit am Gelände sofort mit `tools/terrain_patch.py save NAME` sichern.

## 3. Modelle in Blender
- Befehl: `blender -b --factory-startup --python tools/model/DATEI.py -- ORDNER namen`. 1 Einheit = 1 Stud, vorn ist −Y, Ursprung Boden Mitte, ein Mesh = ein Material, höchstens 20.000 Dreiecke, besser unter 10.000.
- **Ablauf, der gut wurde:** drei Sätze, was es ist und was der Umriss tut → graue Rohform aus Spielerhöhe und von fern → Einzelheiten in drei Größen → Farbe, Abnutzung, Kontaktschatten → von sechs Seiten (`all_round.py`) → im Spiel → erst dann hochladen.
- **Helfer statt neu schreiben:**

| Brauche ich | Datei |
|---|---|
| verschmolzene Formen, Export | `kit.py` |
| Fels, Schiefer, Sandstein | `geology.py`, `sinter.py`, `far_stone.py` |
| Bäume, Pflanzen, hohe Deckung | `trees.py`, `flora2.py`, `cover.py` |
| Technik im Baukasten-Stil | `outpost.py`, `toys2.py`, `tram_car2.py`, `landing2.py`, `rockets.py` |
| Häuser und Arbeitsplätze | `quarter_village.py`, `stage6_*.py` (Auftrag: `AUFTRAG6.md`) |
| Roboter | `robots.py` |
| Tiere und Ausrüstung | `hero.py`, `hero_drawn.py`, `hero_flock.py`, `hero_pack*.py`, `hero_scanner*.py`, `hero_beamer.py` |
| Landschaftsbild eines Orts ohne Studio | `postcards.py`, `postcard_kit.py` (`docs/stil/vorschaubilder.md`) |
| Fernfassung, weniger Dreiecke | `far_build.py`, `leaner.py` |

- **Technik** wirkt durch sichtbare Teile: Rippen, Nieten, Fugen, Streben, Tanks, Leitern. Weiß und Grau, Orange sparsam, Ruß und Kratzer.
- **Ein Arbeitsplatz ist ein Modell:** eine Person, eine Arbeit, ein großes Teil, zwei mittlere, wenige kleine. Steht einmal auf der Karte.
- **Kristall** ist matt, nicht Neon: `SurfaceAppearance` mit grauem Bild (`tools/paint/crystal_murk.py`) und zweitem Bild nur für Risse und Kanten (`EmissiveMaskContent`). Farbe über `SurfaceAppearance.Color`, Eckfarben gehen darunter verloren. Fuß aus aufgebrochenem Schiefer.
- **Große Wandstücke** bekommen eine Fernfassung (`leaner.py` auf ein Fünftel, Name `…_far`): ab 65 Studs kein Unterschied zu sehen, 130.000 Dreiecke je Blick gespart.
- **Dunkler gemalter Himmel** nimmt im Spiel Licht weg: Umgebungslicht dort höher als in der Bauansicht, Nacht immer mit `play.py` ansehen.
- **Holz** braucht eigene Maserung als Textur, Harz und Bernstein sind glatter dunkler Kunststoff, Leuchtteile winzig.

## 4. Heldenstücke (alles, was man fängt, kauft, ausrüstet)
Genauer Ablauf und Fehlerliste: `docs/stil/heldenstuecke.md`. Kurz: Maße aus dem Zeichenskript (`tools/concept/species/<id>.py`) übernehmen → Rohform → Umriss in Schwarz gegen die Vorlage (`hero_outline.py`) → gemalte Textur → Haltungen Ruhe, neugierig, scheu, Schritt → Blatt → `heroes.py put`, im Spiel ansehen, `upload`.
Ziel: Umriss 7, Ausführung 7,5. Nach sechs erfolglosen Versuchen an einer Haltung aufhören und die beste behalten.
**Technik und Kleidung aus der Zeichnung bauen (gut und billig):** Form einmal in `tools/concept/*.mjs`, dann `to_json.mjs` → `tools/model/from_concept.py` → Bilder. Vorlage und Modell sind dieselbe Form, nichts wird doppelt gebaut. Kleidung: Stoff als gemalte Jacke und Hose (liegt genau am Körper, kein Durchstecken), nur Abstehendes als Teil, je Achse auf das Körperteil gestreckt.
Ausrüstung in Bewegung prüfen (`walk_film.py`) und von genau hinten ansehen, auch zusammengelegt.

## 5. Roboter
Acht Bauarten in `robots.py`, Arbeit und Weg in `Config/Robots`, `Townsfolk`, `Residents`. Gut wurden sie, weil jeder eine Arbeit, ein Werkzeug und zwei Orte hat, die zusammengehören. Füße suchen den Boden einzeln. Prüfen mit `tools/robots.py` (folgt jedem eine Runde). Vertrag: `docs/integration/robots.md`.

## 6. Studio: vom Modell zum gespeicherten Stand
1. `list_roblox_studios`, PlaceId prüfen, sehen, ob Jacob gerade spielt.
2. Vorschau: `model_preview.py stock ORDNER`. Gibt es nur beim Bearbeiten, im Spieltest nicht.
3. Hochladen: `upload_models.py ORDNER namen`, neue Fassung eines stehenden Modells: `swap_mesh.py`. Zähler in `docs/assets.md`.
4. Code: `sync.py`. Geänderte Listen im Weltbau über `require(modul:Clone())` laden.
5. `placement.py stock ORDNER` und `export`, für jede Stelle `placement.py fit NAME X Z YAW --near 20`, erst bei „ok“ setzen. Am Ende `export` und `check`.
6. Ansehen im laufenden Spiel: `tour.py ORDNER 48 --play`, dazu Nacht.
7. Spieltest `server_plan.py`, Einheitstests `sync.py --test`, bei Bedarf `walk.py`, `two_players.py`, `flight_test.py`, `menu_input.py`, `pad_keys.py`.
8. `save_place`, Version und Ergebnis in `docs/STAND.md`, pushen.

Zeichnet Studio kein 3D mehr: Place schließen und öffnen. Nie große Ordner löschen, ohne vorher und nachher zu zählen.

## 6a. Alles, was man benutzt
Mit einer echten Figur vom Zugang bis zum Ende fahren, gehend, rennend und springend, nicht nur die Startfläche auslösen. Dabei aus der Spielerkamera ansehen: Sieht man, wo es losgeht? Steht man am Ende frei?

**Menüs und Anzeigen:** nur aus `UI/Kit`, erst ohne Studio ansehen (`tools/ui/preview.luau`, `tools/ui/shot.js`, Sekunden statt Spieltest), dann einmal in Studio. Einzelheiten: `docs/client-api.md`, Abschnitt 10.
- **Fahrten an einem neuen Ort** (`tools/dunes4/toys.luau`): Strecke in Studio mit `Blockcast` suchen lassen, Abstand zum Boden ausgeben, dann mit `rides.py` jede Fahrt mit Figur fahren (`--slow` für Bilder). Ein Model läuft mit: Gurt, Brett, Segelwagen.
- **Roboter** (`tools/dunes4/life.py`): nur die Haltepunkte nennen, den Weg sucht das Skript auf dem echten Boden. Danach `tools/robots.py --site ORT`.
- **Spieltest für einen neuen Ort, in dieser Reihenfolge:** `walk.py dunes`, `rides.py`, `hazard_dunes`, `perf:dunes`, `flight_test.py … space_s`, `play.py --phone`, `spots_dunes`, `grounds:dunes_…`, Teile 1 bis 8 (Teil 1 zuerst, er braucht ein frisches Profil).

## 7. Grenzen, die gehalten haben
600.000 Dreiecke je Blick auf Stufe 3, 60 Bilder je Sekunde am PC, 7 bis 14 echte Lampen gleichzeitig, Fernfassung für alles über 25 Studs, kleine Dinge in der Ferne aus.
Wegbreite, Abstände und Regeln zum Setzen: `docs/STIL.md`, Abschnitt Platzierung.

## 8. Was noch nicht gut ist
Landefeld von fern flach, Katapult zu oft gleich, Falter und Blasen schlicht, große Blätter von nah kantig, große Felswände leer. Am nächsten Ort gleich besser machen.
