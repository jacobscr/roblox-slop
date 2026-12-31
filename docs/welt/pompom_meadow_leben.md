# Bubble Meadow: Wo etwas los ist

Gehört zu `pompom_meadow_gross.md`. Alle Punkte sind relativ zum Ortsursprung: x nach Osten, z nach Süden, y = Boden. Blick 0° schaut nach −z.
Es läuft nur auf dem Bildschirm des Spielers, ist nie fangbar und hat keinen Wert. Einbau: `docs/integration/scenes-traffic.md`.
**Noch nicht in Roblox gelaufen.** Geprüft ist nur gerechnet, siehe unten.

| Was | Menge |
|---|---|
| Szenen | 58: Dorf 6, Felder 18, See 9, Wald 10, Pilzhügel 8, Wasserfälle 7. 57 davon gibt es Tag und Nacht, `fields_maze_parade` nur am Tag |
| Zonen für kleine Tiere | 87, dazu alle 40 s ein Schwarm Sternspatzen in 82 bis 98 Studs Höhe |
| Verkehr | 2 Bubble Trams mit 6 Halten, Besucherrakete alle 60 bis 150 s, 13 Fahrzeuge |

Jede Szene steht nur, wenn ein Spieler näher als etwa 120 Studs ist. Es spielen höchstens 60 Aliens zugleich. Wer dazukommt, wird begrüßt. Manche Szenen schenken für 20 Sekunden einen Hut aus Blasen, Blumen oder Schaum. Wer springt, dem hüpfen sie nach.

## Die Viertel

Requisiten sind reine Deko, ohne Kollision, wenn sie kleiner als 4 Studs sind. „aus 5.7“ heißt: steht schon in der Blaupause.

### 1. Pip Village: 6 Szenen

| Szene (id) | Mitte, Blick | Blaupause | Am Tag | In der Nacht | Requisite |
|---|---|---|---|---|---|
| `village_band` | (−13, 0, 0), 180° | 2.1 | 4 machen Musik in einer Reihe, reihum ein Solo (Tröte, Trommel, Kappe) | 4 machen Musik in einer Reihe, reihum ein Solo (Laterne, Trommel, Tröte) | Musikpavillon `Bandstand`: runde Bühne Ø 12, Höhe höchstens 0,6, Dach ab 8 Studs Höhe, Front nach Süden |
| `village_juice` | (44, 0, 78), 45° | 2.1 | 5 stehen an, vorn freut sich einer, dann geht er nach hinten (Kappe, Blume) | 3 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | Saftwagen `JuiceCart` 5 × 6 × 3 vor dem ersten der Schlange, also bei (41, 0, 75) |
| `village_picnic` | (56, 0, 23), 0° | 2.1 | 4 sitzen zusammen, ab und zu springt einer vor Freude (Blume, Kappe) | 4 sitzen und schauen in die Sterne | Decke Ø 6, 0,1 hoch, Korb in der Mitte |
| `village_clock` | (−17, 0, −50), 90° | 2.1 | 5 sitzen zusammen, ab und zu springt einer vor Freude (Partyhut) | 5 schlafen als warmer Haufen | nichts, sie sitzen vor der Bubble Clock |
| `village_tag` | (−46, 0, 74), 0° | 2.1 | 3 spielen Fangen | 4 tanzen hüpfend im Kreis (Laterne) | nichts |
| `village_wreaths` | (−22, 0, 132), 0° | 2.1, am Südtor | 5 sitzen zusammen, ab und zu springt einer vor Freude (Blume) | 4 tanzen hüpfend im Kreis (Laterne) | Korb mit Blüten Ø 2 in der Mitte |

**Kleine Tiere:** Schmetterlinge (Tag): (−14, 0, 34) r 13 × 5; (60, 0, 30) r 14 × 4. Glühwürmchen (Nacht): (20, 0, 20) r 34 × 9; (−50, 0, −10) r 28 × 7. Pollenbäusche (immer): (10, 5, −44) r 26 × 5. Bodenhüpfer (Tag): (−6, 0, 108) r 18 × 5; (46, 0, −52) r 16 × 4. Blasenschwarm (immer): (−32, 2, −46) r 7. Springfische (immer): (62, −0.9, −22) r 9 × 2.

**Verkehr:** Tram-Halt „Village Stop“ bei (−95.5, 0, 0); Lieferbot `delivery_bot` von (24, 0, 59), hält bei (24, 0, 59), (12, 0, 4), (79, 0, 16), (60, 0, 62); Heißluftballon `village_balloon` von (−60, 26, 60), fährt ohne Halt.

### 2. Pinwheel Fields: 18 Szenen

| Szene (id) | Mitte, Blick | Blaupause | Am Tag | In der Nacht | Requisite |
|---|---|---|---|---|---|
| `fields_maze` | (110, −3, 205), 0° | 2.2, 8.1 | 5 spielen Verstecken, eines sucht | 5 tanzen hüpfend im Kreis (Laterne) | Hecken nur außerhalb von 7 Studs, oder als Verstecke 5 Büsche im Kreis mit Radius 6 |
| `fields_maze_parade` | (110, −3, 205), 0° | 2.2, 8.1 | 4 ziehen als Polonaise umher (Blume, Tröte) | nicht da | freier Ring Radius 12,5 bis 15,5 im Labyrinth |
| `fields_painters` | (26, 6, 217), 0° | 2.2 | 4 sitzen zusammen, ab und zu springt einer vor Freude (Pinsel) | 3 sitzen und schauen in die Sterne | 4 Staffeleien 2 × 3, 2 Studs vor den Malern, ein Bild vom Windrad |
| `fields_picnic` | (34, 3, 262), 0° | 5.7 Picnic | 5 sitzen zusammen, ab und zu springt einer vor Freude (Partyhut, Blume) | 5 schlafen als warmer Haufen | Decke aus 5.7 |
| `fields_snails` | (−165, 0, 118), 0° | 5.7 SnailRace | 5 sitzen zusammen, ab und zu springt einer vor Freude (Kappe, Tröte) | 4 schlafen als warmer Haufen | Schneckenbahn aus 5.7, innen Radius 5,5 |
| `fields_kite_run` | (−222, 11, 222), 0° | 2.2, Feldhügel West | 4 spielen Fangen | 5 sitzen und schauen in die Sterne | nichts, die Hügelkuppe frei lassen |
| `fields_harp` | (−262, 0, 262), 0° | 5.7 WindHarp | 5 tanzen hüpfend im Kreis (Blume) | 4 tanzen hüpfend im Kreis (Laterne) | Harfe aus 5.7 in der Mitte, Radius höchstens 4 |
| `fields_drumhop` | (190, 0, 138), 0° | 2.2, zwischen den Ostbahnen | 4 springen der Reihe nach hoch, jedes zweite Mal mit Drehung | 3 springen der Reihe nach hoch, jedes zweite Mal mit Drehung (Laterne) | 4 flache Trampolin-Trommeln Ø 3,4, 0,4 hoch, im Kreis mit Radius 4,5 |
| `fields_tulip_slide` | (206, 22, 214), 0° | 5.6 SL-03 | 4 rutschen hinunter und schweben in einer Blase wieder hinauf (Partyhut) | 3 schweben in Blasen auf und ab (Laterne) | Rutsche SL-03 |
| `fields_kites` | (132, 0, 282), 0° | 5.7 KitePole | 5 springen der Reihe nach hoch, jedes zweite Mal mit Drehung | 5 sitzen und schauen in die Sterne | Drachenmast aus 5.7 |
| `fields_southwest` | (−172, 0, 268), 0° | 5.7 PetalGate | 5 ziehen als Polonaise umher (Blume) | 5 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | nichts, Blütentor aus 5.7 |
| `fields_bells` | (−70, 0, 130), 0° | 5.7 BellFlowers | 5 tanzen hüpfend im Kreis (Tröte) | 4 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | Glockenblumen aus 5.7 innerhalb von Radius 4 |
| `fields_cloud_bench` | (−78, 0, 280), 180° | 5.7 Bank am Wolkenrand | 5 sitzen zusammen, ab und zu springt einer vor Freude (Kappe) | 5 sitzen und schauen in die Sterne | Bank aus 5.7, vor der Gruppe |
| `fields_hopscotch` | (58, 0, 160), 0° | 2.2, zwischen Rundweg und FieldLane | 4 springen der Reihe nach hoch, jedes zweite Mal mit Drehung | 4 schlafen als warmer Haufen | Hüpfkästchen, Ø 9, nur Farbe |
| `fields_east_games` | (271, 0, 146), 0° | 2.2, Ostrand | 4 spielen Fangen | 4 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | nichts |
| `fields_southeast_parade` | (252, 0.3, 256), 0° | 2.2, Südostecke | 6 ziehen als Polonaise umher (Tröte, Trommel, Blume) | 5 sitzen und schauen in die Sterne | Blumenbeet Radius 6 in der Mitte |
| `fields_foam_bath` | (−252, 0, 122), 0° | 5.7 BubbleBath | 5 sitzen zusammen, ab und zu springt einer vor Freude (Schwimmring, Blume) | 5 schweben in Blasen auf und ab (Laterne) | Wanne aus 5.7, Radius höchstens 6 |
| `fields_pinwheel_shop` | (−66, 0, 226), 0° | 2.2, an der SouthLane | 5 stehen an, vorn freut sich einer, dann geht er nach hinten (Blume, Kappe) | 4 schlafen als warmer Haufen | Stand mit Windrädern 6 × 6 × 3 bei (−66, 0, 222) |

**Kleine Tiere:** Schmetterlinge (Tag): (−72, 0, 152) r 24 × 6; (34, 0, 176) r 26 × 6; (172, 0, 166) r 26 × 6; (−80, 1, 240) r 24 × 6; (−215, 0, 135) r 26 × 5; (250, 2, 190) r 24 × 5. Bodenhüpfer (Tag): (100, 0, 146) r 20 × 6; (−28, 0, 246) r 22 × 6; (232, 0, 132) r 20 × 5; (−145, 0, 165) r 18 × 5; (190, 3, 262) r 22 × 5. Glühwürmchen (Nacht): (20, 0, 180) r 50 × 14; (190, 0, 160) r 50 × 12; (−90, 2, 225) r 50 × 14; (−225, 0, 150) r 40 × 10; (66, 0, 150) r 12 × 5. Blasenschwarm (immer): (110, 0, 205) r 24. Pollenbäusche (immer): (70, 1, 228) r 22 × 5; (0, 5, 246) r 16 × 4; (136, 0, 184) r 14 × 4; (198, 1, 116) r 12 × 4.

**Verkehr:** Tram-Halt „Pinwheel Stop“ bei (−28, 0, 150); Schneckenwagen `fields_cart` von (8, 0, 160), hält bei (20, 0, 188), (215, 0, 160), (150, 0, 112); Heißluftballon `fields_balloon` von (−40, 24, 200), fährt ohne Halt (entfällt bei schwachen Geräten und „calm“); Schneckenwagen `fields_mail` von (−106, 6, 196), hält bei (−92, 1, 244), (25, 8, 240), (0, 0, 152); Schneckenwagen `west_cart` von (−134, 0, 138), hält bei (−134, 0, 138), (−272, 0, 66).

### 3. Sugar Lake: 9 Szenen

| Szene (id) | Mitte, Blick | Blaupause | Am Tag | In der Nacht | Requisite |
|---|---|---|---|---|---|
| `lake_race` | (178, −6, 38), 0° | 2.3, Sandbank S | 4 schwimmen um die Wette (Schwimmring, Kappe) | 4 schwimmen im Kreis, dann springen alle zugleich (Laterne) | 6 Bojen am Ring um die Sandbank, Radius 16 (x) und 12 (z) |
| `lake_ballet` | (238, −6, −84), 0° | 2.3, Seemitte | 6 schwimmen im Kreis, dann springen alle zugleich (Blume) | 5 schwimmen im Kreis, dann springen alle zugleich (Laterne) | nichts |
| `lake_tea` | (148, −5.7, −30), 0° | 2.3, neben der Pearl Bridge | 4 sitzen zusammen, ab und zu springt einer vor Freude (Blume, Schwimmring) | 4 sitzen und schauen in die Sterne | 4 Seerosenblätter Ø 3,4 im Kreis mit Radius 4,2, Oberkante y −5,7, in der Mitte eines mit Kanne |
| `lake_sandcastle` | (124, 0, 62), 0° | 2.3, Seeufer West | 4 sitzen zusammen, ab und zu springt einer vor Freude (Kappe, Blume) | 4 schlafen als warmer Haufen | Sandburg Ø 5, höchstens 4 hoch |
| `lake_beach_dance` | (124, 0, −84), 0° | 2.3, Westufer Nord | 5 tanzen hüpfend im Kreis (Schwimmring, Blume) | 4 tanzen hüpfend im Kreis (Laterne) | Ghettoblaster-Muschel 2 × 2 in der Mitte |
| `lake_lighthouse` | (222, 3, −25), 0° | 2.3 Shell Lighthouse | 5 ziehen als Polonaise umher (Kappe) | 5 sitzen und schauen in die Sterne | freier Ring Radius 11 bis 13 um den Leuchtturm |
| `lake_divers` | (214, −6, 74), 0° | 2.3, Südufer | 5 springen aus dem Wasser und tauchen | 3 schweben in Blasen auf und ab (Laterne) | nichts |
| `lake_sandbank` | (262, −5.2, 52), 0° | 2.3, Sandbank SO | 5 tanzen hüpfend im Kreis (Schwimmring) | 5 schlafen als warmer Haufen | nichts |
| `lake_reed_band` | (140, 0, 98), 30° | 2.3, Südufer am Schilf | 3 machen Musik in einer Reihe, reihum ein Solo (Tröte, Trommel) | 4 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | nichts, 3 Trittsteine als Bühne möglich |

**Kleine Tiere:** Springfische (immer): (142, −6, −10) r 14 × 4; (175, −6, −72) r 18 × 4; (178, −6, 74) r 18 × 4; (262, −6, 10) r 18 × 3. Blasenschwarm (immer): (200, −6, 14) r 26; (262, −6, −70) r 24. Schmetterlinge (Tag): (112, 0, 34) r 14 × 5; (215, 0, 108) r 26 × 6. Bodenhüpfer (Tag): (116, 0, −42) r 14 × 4. Glühwürmchen (Nacht): (116, 0, 10) r 40 × 12; (215, 0, 108) r 36 × 9; (222, 3, −25) r 20 × 7.

**Verkehr:** Tram-Halt „Lake Stop“ bei (104.7, 0, −11); Boot `lake_boat` von (180, −6, −2), hält bei (258, −6, 8), (214, −6, −112).

### 4. Pompom Forest: 10 Szenen

| Szene (id) | Mitte, Blick | Blaupause | Am Tag | In der Nacht | Requisite |
|---|---|---|---|---|---|
| `forest_canopy_conga` | (−34, 34, −182), 0° | 5.6 Kronenweg | 5 ziehen als Polonaise umher (Blume, Trommel) | 4 ziehen als Polonaise umher (Laterne) | Kronenweg aus 5.6, Breite mindestens 6 |
| `forest_campfire` | (−14, 20, −248), 0° | 2.4, Lichtung am Stumpf | 5 tanzen hüpfend im Kreis | 6 sitzen zusammen, ab und zu springt einer vor Freude (Partyhut) | Lagerfeuer Ø 3 aus leuchtenden Kugeln, keine echte Flamme |
| `forest_hide` | (−140, 10, −206), 0° | 2.4, Schleife im Westwald | 5 spielen Verstecken, eines sucht | 4 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | 4 Büsche, Höhe 3, im Kreis mit Radius 9 |
| `forest_moss_nap` | (−258, 0, −258), 0° | 5.7 MossBeds | 5 schlafen als warmer Haufen | 5 sitzen und schauen in die Sterne | Moosbetten aus 5.7 |
| `forest_rainbow` | (36, 0, −168), 0° | 5.7, neben dem RainbowTree | 6 tanzen hüpfend im Kreis (Blume, Partyhut) | 4 tanzen hüpfend im Kreis (Laterne) | Kreis mit Radius 7 frei lassen |
| `forest_log` | (62, 0, −276), 90° | 5.7 HumLog | 4 ziehen als Polonaise umher | 3 schlafen als warmer Haufen | Baumstamm aus 5.7, begehbar |
| `forest_yarn` | (−18, 0, −116), 0° | 2.4, unter Baumhaus 3 | 4 sitzen zusammen, ab und zu springt einer vor Freude (Kappe) | 5 schlafen als warmer Haufen | 3 Wollknäuel Ø 1,5 bis 2,5 in der Mitte |
| `forest_hammock` | (−238, 0, −132), 0° | 5.7 Hammock | 5 spielen Fangen | 5 sitzen und schauen in die Sterne | Hängematte aus 5.7 |
| `forest_gate_hide` | (−88, 0, −118), 0° | 2.4, Westrand des Dorfs | 5 spielen Verstecken, eines sucht | 5 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | 4 Büsche, Höhe 3, im Kreis mit Radius 8 |
| `forest_swing` | (−134, 10, −266), 0° | 5.7 SwingTwo | 4 spielen Fangen | 5 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | Schaukel aus 5.7 |

**Kleine Tiere:** Pollenbäusche (immer): (−76, 14, −205) r 28 × 6; (20, 14, −222) r 28 × 6; (−160, 10, −222) r 24 × 6; (0, 8, −160) r 22 × 5; (−150, 10, −180) r 12 × 4; (−114, 11, −222) r 16 × 4. Bodenhüpfer (Tag): (−120, 10, −190) r 20 × 6; (−196, 6, −206) r 18 × 5; (28, 0, −118) r 18 × 5. Schmetterlinge (Tag): (−210, 4, −172) r 22 × 5; (−96, 0, −140) r 22 × 5. Glühwürmchen (Nacht): (−130, 10, −210) r 55 × 16; (−10, 16, −215) r 45 × 14; (−240, 0, −160) r 36 × 9.

**Verkehr:** Tram-Halt „Forest Stop“ bei (−31, 20, −222); Schneckenwagen `forest_cart` von (−104, 10, −182), hält bei (−190, 10, −180), (−130, 10, −248); Lieferbot `tree_porter` von (−8, 18, −204), hält bei (−8, 18, −204), (44, 0, −62) (entfällt bei schwachen Geräten und „calm“).

### 5. Mushroom Hill: 8 Szenen

| Szene (id) | Mitte, Blick | Blaupause | Am Tag | In der Nacht | Requisite |
|---|---|---|---|---|---|
| `hill_trampolines` | (−146, 22, −16), 0° | 2.5, zweite Stufe | 5 springen der Reihe nach hoch, jedes zweite Mal mit Drehung | 4 springen der Reihe nach hoch, jedes zweite Mal mit Drehung (Laterne) | 5 kleine Hüpfkappen Ø 3,4, 0,4 hoch, im Kreis mit Radius 4,6 |
| `hill_drums` | (−140, 10, 34), −120° | 5.7 DrumCaps | 5 tanzen hüpfend im Kreis (Trommel) | 4 sitzen zusammen, ab und zu springt einer vor Freude (Trommel, Laterne) | Trommelpilze aus 5.7 innerhalb von Radius 4 |
| `hill_cap_slide` | (−187, 54.4, −46), 0° | 5.6 SL-01 | 5 rutschen hinunter und schweben in einer Blase wieder hinauf (Kappe, Partyhut) | 3 rutschen hinunter und schweben in einer Blase wieder hinauf (Laterne) | Rutsche SL-01 |
| `hill_top` | (−206, 54, −42), 0° | 2.5 Big Cap | 5 tanzen hüpfend im Kreis (Blume, Tröte) | 5 sitzen und schauen in die Sterne | Kuppe frei lassen |
| `hill_mushroom_hide` | (−180, 10, −86), 0° | 2.5, Nordkante | 4 spielen Verstecken, eines sucht | 4 schlafen als warmer Haufen | 3 Pilze, Höhe 3, im Kreis mit Radius 7,5 |
| `hill_bubble_blowers` | (−262, 9, 34), 0° | 2.5, Westterrasse | 5 schweben in Blasen auf und ab | 5 schweben in Blasen auf und ab (Laterne) | Seifenschale Ø 3 in der Mitte |
| `hill_west_step` | (−232, 22, −58), 0° | 2.5, zweite Stufe West | 4 springen der Reihe nach hoch, jedes zweite Mal mit Drehung | 4 sitzen und schauen in die Sterne | 4 kleine Hüpfkappen Ø 3 im Kreis mit Radius 3,8 |
| `hill_cloud_watch` | (−283, 0, −78), 90° | 5.7 Fernrohr West | 5 sitzen zusammen, ab und zu springt einer vor Freude (Kappe) | 5 sitzen und schauen in die Sterne | Fernrohr aus 5.7 |

**Kleine Tiere:** Pollenbäusche (immer): (−150, 10, 36) r 20 × 5; (−214, 34, −22) r 20 × 6; (−254, 22, −24) r 14 × 5; (−124, 6, −60) r 18 × 5; (−112, 1, 48) r 10 × 4; (−206, 23, 28) r 12 × 4. Schmetterlinge (Tag): (−112, 0, 78) r 18 × 5; (−200, 16, 34) r 24 × 5; (−268, 0, −90) r 20 × 5. Bodenhüpfer (Tag): (−108, 0, −30) r 14 × 4; (−266, 6, 4) r 14 × 4; (−270, 0, 74) r 16 × 4. Blasenschwarm (immer): (−110, 2, −96) r 14; (−116, 1, 104) r 12. Glühwürmchen (Nacht): (−190, 26, −20) r 50 × 15; (−112, 0, 40) r 40 × 11; (−265, 2, −80) r 34 × 8.

**Verkehr:** Tram-Halt „Mushroom Stop“ bei (−109, 0, −80); Heißluftballon `hill_balloon` von (−206, 72, −92), fährt ohne Halt; Lieferbot `hill_porter` von (−96, 0, 10), hält bei (−96, 0, 10), (−160, 10, 50), (−257, 22, −30).

### 6. Bubble Falls: 7 Szenen

| Szene (id) | Mitte, Blick | Blaupause | Am Tag | In der Nacht | Requisite |
|---|---|---|---|---|---|
| `falls_bath` | (205, −6, −153), 0° | 2.6, Fallbecken | 6 springen aus dem Wasser und tauchen (Schwimmring) | 4 springen aus dem Wasser und tauchen (Laterne) | nichts, die Trittsteine des BeachPath liegen daneben |
| `falls_wet_slide` | (136, 41.4, −212), 0° | 5.6 SL-02 | 4 rutschen hinunter und schweben in einer Blase wieder hinauf (Schwimmring) | 3 schweben in Blasen auf und ab (Laterne) | Rutsche SL-02 |
| `falls_shells` | (146, 0, −128), 0° | 2.6, Strand | 4 stehen an, vorn freut sich einer, dann geht er nach hinten (Kappe) | 4 sitzen zusammen, ab und zu springt einer vor Freude (Laterne) | Muschelstand 5 × 5 × 3 bei (146, 0, −132) |
| `falls_choir` | (202, −2, −230), 180° | 2.6, Bubble Grotto | 4 machen Musik in einer Reihe, reihum ein Solo (Laterne) | 5 machen Musik in einer Reihe, reihum ein Solo (Laterne) | 5 Sitzsteine im flachen Bogen, Abstand 2,8 |
| `falls_cliff_party` | (222, 36, −264), 0° | 2.6, Klippe am Bach | 6 tanzen hüpfend im Kreis (Partyhut) | 5 sitzen und schauen in die Sterne | nichts |
| `falls_cliff_bubbles` | (150, 36, −262), 0° | 2.6, Oberkante West | 5 schweben in Blasen auf und ab | 4 schweben in Blasen auf und ab (Laterne) | nichts |
| `falls_lookout` | (272, 36, −212), −90° | 5.7 Fernrohr Nordost | 4 sitzen zusammen, ab und zu springt einer vor Freude (Kappe) | 4 sitzen und schauen in die Sterne | Fernrohr aus 5.7 |

**Kleine Tiere:** Blasenschwarm (immer): (205, −6, −164) r 20; (205, −2, −212) r 18. Springfische (immer): (208, −6, −140) r 14 × 4; (252, −6, −122) r 18 × 4. Schmetterlinge (Tag): (100, 30, −246) r 26 × 6; (196, 36, −236) r 28 × 6; (126, 0, −140) r 16 × 5. Pollenbäusche (immer): (62, 26, −242) r 12 × 4; (112, 34, −246) r 10 × 4. Bodenhüpfer (Tag): (62, 24, −242) r 16 × 5; (246, 36, −248) r 20 × 5. Glühwürmchen (Nacht): (140, 0, −142) r 34 × 10; (200, 36, −244) r 50 × 14; (205, −2, −212) r 20 × 7.

**Verkehr:** Tram-Halt „Falls Stop“ bei (95, 0, −138); Heißluftballon `falls_balloon` von (110, 56, −216), fährt ohne Halt (entfällt bei schwachen Geräten und „calm“); Lieferbot `falls_porter` von (0, 20, −224), hält bei (0, 20, −224), (170, 36, −232).

## Verkehr am ganzen Ort

- **Bubble Tram:** fährt den Candy Loop rechts der Mitte (2,4 Studs). Tempo 18, eine Runde rund 109 Sekunden mit 6 Halten zu je 6 Sekunden. Weil zwei fahren, kommt etwa alle 55 Sekunden eine. Am Tag und in der Nacht gleich, nachts leuchten die Laternen.
- **Requisit je Halt (6-mal):** Schild `TramStop`, 1 × 7 × 1, mit Blase oben, 7 Studs rechts vom Weg in Fahrtrichtung. Dazu eine Bank 4 × 1,5 × 1,5. Der Streifen zwischen Weg und Schild bleibt frei.
- **Besucherrakete:** landet auf dem Landeplatz bei (−55, 1, 12.6), hinter der Rakete des Spielers. Sie steht 26 Sekunden. Zwei oder drei Gäste mit Glashelm steigen aus, gehen ins Dorf (Bubble Clock, Pavillon, Kiosk, Startplatz) und fliegen mit der nächsten Rakete zurück. Sie kommen von den anderen Planeten und machen neugierig.
- **Requisit:** Bodenring Ø 7 in CREAM als Parkplatz bei (−55, 1, 12.6). In 5 Studs Umkreis darf dort nichts stehen, auch nicht über dem Platz.

## Probe: Läuft man irgendwo 5 Sekunden ins Leere?

Gerechnet mit Tempo 16. „Neu“ zählt, wenn der Rand einer Szene, einer Tierzone, einer wilden Zone, eines Bewohners, einer Fangstelle, eines Halts oder eines Spielzeugs näher als 18 Studs kommt. Fahrzeuge und Gäste zählen nicht mit, sie kommen obendrauf.

| Weg | Dauer | Neues am Tag | größte Lücke Tag | Neues in der Nacht | größte Lücke Nacht |
|---|---|---|---|---|---|
| Main | 8.0 s | 8 | 2.3 s bei (14, −38) | 6 | 2.3 s bei (14, −38) |
| KioskArm | 1.4 s | 2 | 1.4 s am Ende | 2 | 1.4 s am Ende |
| PadArm | 3.6 s | 5 | 1.4 s am Ende | 4 | 1.4 s am Ende |
| PondArm | 2.2 s | 5 | 1.0 s bei (31, −11) | 6 | 1.0 s bei (31, −11) |
| BookArm | 2.1 s | 3 | 0.8 s bei (38, 62) | 3 | 1.2 s am Ende |
| NookArm | 4.9 s | 4 | 2.5 s bei (−24, −24) | 6 | 2.4 s am Ende |
| CandyLoop | 68.4 s | 40 | 4.7 s am Ende | 36 | 4.8 s bei (87, 129) |
| SouthGate | 4.5 s | 4 | 2.9 s bei (2, 124) | 3 | 2.4 s bei (3, 116) |
| WestGate | 3.9 s | 2 | 3.2 s bei (−85, 19) | 4 | 2.5 s bei (−83, 22) |
| TreeRound | 12.3 s | 10 | 3.0 s bei (18, −126) | 9 | 3.9 s bei (18, −126) |
| EastGate | 5.8 s | 7 | 1.6 s bei (88, 2) | 8 | 1.6 s bei (88, 2) |
| KioskGate | 4.4 s | 2 | 4.4 s am Ende | 3 | 4.4 s am Ende |
| MushroomClimb | 19.8 s | 11 | 3.9 s bei (−235, 11) | 12 | 4.5 s bei (−243, 5) |
| FallsClimb | 14.6 s | 14 | 2.8 s bei (130, −246) | 13 | 3.3 s bei (86, −242) |
| BeachPath | 5.3 s | 6 | 2.2 s bei (169, −159) | 5 | 2.2 s bei (169, −159) |
| PinwheelArm | 2.1 s | 3 | 1.5 s bei (−103, 188) | 3 | 1.5 s bei (−103, 188) |
| FieldLane | 28.1 s | 16 | 4.4 s bei (44, 180) | 15 | 4.4 s bei (44, 180) |
| SouthLane | 16.8 s | 13 | 3.1 s bei (17, 242) | 13 | 3.0 s bei (−73, 255) |
| ForestLane | 16.9 s | 11 | 4.5 s am Ende | 10 | 4.5 s am Ende |
| WestTrail | 11.2 s | 7 | 3.6 s bei (−228, 114) | 5 | 4.4 s am Ende |
| NorthWestTrail | 8.3 s | 6 | 3.8 s bei (−245, −157) | 6 | 3.8 s bei (−245, −157) |
| FallsRim | 7.3 s | 9 | 3.3 s bei (264, −235) | 9 | 3.8 s bei (264, −235) |
| PearlBridge | 6.1 s | 6 | 2.0 s bei (167, −14) | 8 | 2.0 s bei (167, −14) |
| BeachStones | 4.3 s | 5 | 3.0 s bei (232, −165) | 6 | 3.0 s bei (232, −165) |

**Ergebnis:** Nirgends mehr als 5 Sekunden ohne etwas Neues. An allen 100 Rasterpunkten (alle 60 Studs) gibt es im Umkreis von 70 Studs mindestens fünf Lebewesen, am Tag und in der Nacht.

**Was diese Rechnung nicht sagt:** Sie kennt nur Abstände, keine Sicht. Bäume, Hügel und Hecken können etwas verdecken. Das zeigt erst der Playtest.

**Dünne Stellen, ehrlich:**
- Candy Loop zwischen Lake Stop und Pinwheel Stop, bei (87, 129), nachts: 4,8 s. Tagsüber ist es das Ende des Loops mit 4,7 s.
- Ende der ForestLane (4,5 s), Ende des KioskGate (4,4 s) und FieldLane bei (44, 180) (4,4 s).
- MushroomClimb bei (−243, 5), nachts: 4,5 s. Der Aufstieg lebt dort vor allem von Glühwürmchen.
- WestTrail, nachts am Ende: 4,4 s. Der Weg ist schmal und liegt am Rand, dort kommt außer `west_cart` kein Verkehr vorbei.
- Auf schwachen Geräten und mit „calm“ spielen nur 24 statt 60 Aliens. Die Lücken sind dort größer, das ist nicht gerechnet.

**Was beim Bauen zu beachten ist:** Das Ziel des Hüpfpilzes `BM-06` bei (−50, −218) liegt genau auf der Spur der Tram. Es stößt nichts zusammen, sieht aber unschön aus. Bitte das Ziel 5 Studs nach Norden oder Süden legen.

## Übertragbar auf Pink Dunes, Crystal Hollow, Frost Lake

Neue Orte brauchen nur Daten in `Config/Scenes`, `Critters` und `Traffic`, keinen neuen Code. Sechs Ideen je Ort:

**Pink Dunes**
1. Sandoo und Pebbo rodeln auf Brettern die große Düne hinunter (`ride`).
2. Palmoo verteilt an der Oase Kokossaft, die anderen stehen an (`queue`).
3. Breezlo spielt Fangen im Wind um die Drachenmasten (`tag`).
4. Eine Karawane zieht mit Trommeln und Tröten zwischen den Zelten umher (`line`).
5. Boldozy schläft auf warmen Steinen, nachts schauen alle in die Sterne (`sleep`, `sit`).
6. Sandoo versteckt sich hinter Sandhaufen, Pebbo sucht (`hide`).

**Crystal Hollow**
1. Prizzle und Glintle bilden einen Chor, jeder steht auf einem klingenden Kristall (`stage`).
2. Fungloo hüpft auf leuchtenden Pilzkappen (`jump`).
3. Flapsi schwebt in Blasen durch den großen Schacht (`drift`).
4. Chimbo zieht eine Laternen-Parade durch den Tunnel (`line`).
5. Glintle spielt Verstecken zwischen den Kristallen (`hide`).
6. In den warmen Quellen baden alle mit Schwimmring (`splash`).

**Frost Lake**
1. Chillop und Glissy laufen um die Wette über das Eis (`race`).
2. Plungo springt im Eisloch-Ballett aus dem Wasser (`swim`).
3. Flurrbo baut mit Freunden einen Schneemann (`sit` um die Figur).
4. Mittsy steht am Kakao-Stand an (`queue`).
5. Eine Rutsche aus Eis, unten landet man im Schnee (`ride`).
6. Nachts sitzen alle eng beieinander und schauen ins Polarlicht (`sit`).
