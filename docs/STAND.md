# Stand

Zuletzt aktualisiert: 02.01.2027, 16:40, vom PC. Höchstens 60 Zeilen halten. Älteres: `docs/archiv/STAND-bis-v381.md` (nur bei Bedarf suchen, nicht ganz lesen).

## Gespeichert
- **Version 473** (02.01.2027): nur Gelände von **Crystal Hollow** (Ort bleibt zu, keine Modelle darin): Druse mit überhängenden Wänden um See, Lager und Ankunft. Kurzer Start ohne Fehler. Nicht geprüft: Wege mit Figur. Rückweg: 465 (erstes Gelände), 458. Zähler: 1223 Modelle, 136 Bilder.
- **Version 458** (02.01.2027): **Zeichensteine** an drei Plätzen der Wiese (`tools/sign_stones.py`), **Schutzanzug** in drei Stufen sichtbar (Stoff als Jacke und Hose, Teile an Armen, Beinen, Hals und Gürtel, `SuitController`), **Schiffsteile** an Scout, Ranger und Ring Cruiser. An Bord keine Sturmwarnung mehr. Geprüft: Anzug beim Laufen, Springen, Fangen und im Schiff, echt gekauft, Steine ohne und mit den Arten, Flug mit Sturm 19 von 19, Gefahren mit Anzug (hazard_b), Einheitstests 379.932. Rückweg: 450. Zähler: 1223 Modelle, 136 Bilder. Bilder: `docs/bilder/anzuege.jpg`, `schiffsteile.jpg`, `zeichensteine.jpg`.
- **Version 450** (02.01.2027): **Pink Dunes ist offen** (Rakete Stufe 1 mit Heat Shield). Gemeinsamer Spieltest: 26 Strecken gelaufen, sieben Fahrten, Anflug und Rückstart 17 von 17, Fangen auf allen Gründen und Plätzen, Hitze, Lava, Sturm, großer Spieltest ohne Fehler, Verlassen und Wiederkommen, Einheitstests 379.932. 60 Bilder/s am PC, schlimmster Blick 562.000 Dreiecke auf Stufe 3 (944.000 auf Stufe 21). Handy nachgestellt. Rückweg: 445. Zähler: 1201 Modelle, 130 Bilder. Bilder: `docs/bilder/dunes-anflug.jpg`, `dunes-handy.jpg`.
- **Version 445** (02.01.2027): Pink Dunes, Etappe 4: zwei Seilrutschen, zwei Surfbahnen mit Brett, Segelwagen um die Salzfläche, zwei Aufwinde (alle sieben mit Figur gefahren, `tools/dunes4/rides.py`), acht Roboter mit Runden (`tools/robots.py --site pompom_dunes`), Libellen, Fledermäuse, Käfer, Glühlichter, Klang der Dünen an. Summende Halle hat Licht, Schrift versteckter Schilder schwebt nicht mehr. Hitze, Lava, Sandsturm und vier Unterstände an echten Stellen geprüft (`server_plan.py hazard_dunes`), Einheitstests 379.932 ohne Fehler. Ort bleibt zu. Rückweg: 437. Zähler: 1201 Modelle, 130 Bilder. Bilder: `docs/bilder/dunes-etappe4.jpg`.
- **Version 437** (02.01.2027): Pink Dunes, Etappe 3: 23 Fanggründe (30 % der Lauffläche, kein Wegpunkt weiter als 60 Studs), Deckung und weicher Sand, sechs besondere Plätze (Oasis, Singing Bowl, Thorn Ring, versteckt Geode, Engine Room, Ember Cleft), zehn Arten als Heldenstücke mit Knochen. Mirajoo nur im goldenen Licht. Nachthimmel mit Sternen, Seewasser Tag und Nacht, Kristalle mit weichem Verlauf. Ganzer Fang auf jedem Grund und jedem Platz geprüft (`server_plan.py grounds:dunes_…`, `spots_dunes`), Einheitstests 379.799 ohne Fehler. Ort bleibt zu. Rückweg: 425. Zähler: 1201 Modelle, 130 Bilder. Bilder: `docs/bilder/dunes-etappe3.jpg`.
- **Version 425** (02.01.2027): Pink Dunes, Etappe 1 und 2: ganzer Ort im Stil der Probe. Rumpf mit begehbarem Maschinenraum, Hängebrücke, Canyon mit Amber Falls, Geode, Summende Halle, Ember Cleft mit Lava, Kaktuswald, Werkplätze, Landeplatz, ferne Tafelberge. Tag, goldenes Licht, Nacht und Wasser je Ort im Spielcode. Hitze auf den Flats (12 s) und auf dem Dünengipfel (8 s), Unterstände Maschinenraum und Steg. Alle 13 Wege hin und zurück gelaufen, Einheitstests 345.878 ohne Fehler. Ort bleibt zu (`open = false`). Rückweg: 416. Zähler: 1186 Modelle, 120 Bilder, alles privat. Bilder: `docs/bilder/dunes-etappe2.jpg`.
- **Version 410** (02.01.2027): gebündelter Einbau: Klang mit Musik, Fangsystem 2, Menüs und Schilder „Klare Sicht“, Sternkarte mit Ortsbildern, Gefahren, Lichtzeichen. Großer Spieltest bestanden, Gefahren 16 von 16, Einheitstests 345.878 ohne Fehler. Bilder: `docs/bilder/einbau-*.jpg`. Rückweg: 395. Zähler: 1060 Modelle, 120 Bilder, alles privat.
- **Version 395** (02.01.2027): Nachprüfung Bubble Meadow. Wasserrutsche vom Plattenweg aus nutzbar (schräge Trittstufe warf zurück), BL-02 landet auf dem Boden, Container, Mast und Landefeld mit Figur angelaufen, ZB-01/02 nachgefahren. Rückweg: 393.
- **Version 381** (02.01.2027, 01:44): Bubble Meadow abgeschlossen. Spieltest 83 von 83, Einheitstests 338.773 ohne Fehler. Rückweg: 374, 362. Zähler: 1041 Modelle, 115 Bilder, alles privat.

## Läuft
- **Crystal Hollow, Stilprobe Fassung 2**, wartet auf Freigabe. Ansehen: `hollow.py` bauen, `tools/paint/crystal_murk.py`, `model_preview.py stock`, `tools/hollow4/layout.py place`, `layout.py paint`, `sample.py light` und `shots`. Bilder: `docs/bilder/hollow-probe-*.jpg`, neben dem Zielbild `hollow-probe-vergleich.jpg`.
- **Pink Dunes fertig.** Ganz neu bauen: `tools/dunes4/voxels.py build`, `modules.py`, `layout.py place`, `grounds.py place`, dann mit `sync.py --run` `base.luau`, `hazards.luau`, `water.luau`, `far.luau`, `cover.luau`, `spots.luau`, `toys.luau`, zuletzt `life.py`. Ansehen: `sample.py shots` (Bauen) und `play.py` (Spiel). Offen, klein: `SightingZone` fehlt, darum dort keine Sichtungen. Zwei Spieler auf den Dünen und der Klang nach Gehör sind nicht geprüft.
- **Bubble Meadow nachgeprüft**, Gelände von Hand liegt in `world/patches/meadow_terrain.json` (`tools/terrain_patch.py`).
- **Anhalten, bis Jacob gespielt hat.** Nach jedem `build_world.py pompom_meadow` auch `tools/sign_stones.py` laufen lassen.
- **Eigene Threads:** Langzeitmotivation (`docs/WEITERSPIELEN.md`).

## Danach
**Crystal Hollow** nach der Freigabe ab Etappe 2, Plan `docs/welt/glimmer_hollow_fassung4.md`. Dann Frost Lake, Tiere im All. Vorlagen für alle 62 Arten: `docs/konzept-art/`.

## Offen auf Bubble Meadow (nur notiert)
- Landefeld wirkt von fern flach, Katapult kommt oft vor, Schmetterlinge und Blasen sehr schlicht, große Blätter von nah kantig, Felswände groß und leer.
- Grund des Lifts BL-01 liegt 1,9 unter Wasser, Zaunpfosten unter der Felsbrücke, Rückhand der Roboterlampen, Lampe 4 hat den unruhigsten Umriss, alte Bauskripte ohne Nutzen.
- Auf dem PC liegt `C:\shots` mit 8 Probebildern, Jacob weiß davon.

## Nicht geprüft
Anzug im Spiel an einer R6-Figur und an schlanken Figuren (nur im Stand angepasst), Anzug bei einem zweiten Spieler, ein großer Gesamtspieltest seit Version 450.
Echtes Handy, echter Controller (Sticks, Hinweise), echte Mitspieler übers Internet, Fangen im Weltraum mit allen Arten, Leistung auf schwachen Geräten.
