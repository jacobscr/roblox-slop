# Testergebnisse Server

Playtest in Studio (Speichertest) am 31.12.2026, ausgeführt mit `python tools/server_plan.py`. Schritte: [test-plan-server.md](test-plan-server.md).

| Schritt | Ergebnis | Anmerkung |
|---|---|---|
| 1.1 | PASS |  |
| 1.2 | PASS | neu beigetreten, Alien und 123 Stardust noch da |
| 1.3 | PASS |  |
| 1.4 | PASS |  |
| 2.1 | PASS |  |
| 2.2 | PASS |  |
| 2.3 | PASS |  |
| 2.4 | PASS |  |
| 2.5 | PASS |  |
| 2.6 | PASS |  |
| 2.7 | PASS |  |
| 2.8 | PASS |  |
| 2.9 | PASS |  |
| 2.10 | PASS |  |
| 2.11 | PASS |  |
| 2.12 | PASS | erst 3,8 s, dann 14,2 s Lockzeit |
| 2.13 | PASS | erster Lauf FAIL: der echte Client hatte durch Auto-Fang aus 1.3 schon einen Fang offen. Test wartet jetzt darauf, danach grün. Am Server nichts geändert |
| 2.14 | PASS |  |
| 2.15 | PASS |  |
| 3.1 | PASS |  |
| 3.2 | PASS |  |
| 3.3 | PASS |  |
| 3.4 | PASS |  |
| 3.5 | PASS |  |
| 3.6 | PASS |  |
| 3.7 | PASS |  |
| 3.8 | PASS |  |
| 4.0 | PASS | neu: Verkaufen und Kaufen abseits des Kiosks antwortet `far` |
| 4.1 | PASS |  |
| 4.2 | PASS |  |
| 4.3 | PASS |  |
| 4.4 | PASS |  |
| 4.5 | PASS |  |
| 4.6 | PASS |  |
| 4.7 | PASS |  |
| 4.8 | PASS |  |
| 4.9 | PASS |  |
| 4.10 | PASS |  |
| 4.11 | PASS |  |
| 4.12 | PASS | neu: 40 Aufrufe gleichzeitig, nichts doppelt |
| 5.1 | PASS |  |
| 5.2 | PASS |  |
| 5.3 | PASS |  |
| 5.4 | PASS |  |
| 5.5 | PASS |  |
| 5.6 | PASS |  |
| 5.7 | PASS |  |
| 5.8 | PASS | Konsole zeigt nur die Kick-Meldung |
| 5.9 | PASS |  |
| 6.1 | PASS |  |
| 6.2 | PASS (geteilt) | Quote 1 zu 8 und „ohne Wetter keiner“ prüft `Roll.spec` mit vielen Ziehungen. Im Playtest: eine Wetter-Variante landet im Profil und zählt doppelt (8 → 16). Die 40 echten Fänge aus dem Plan liefen nicht |
| 6.3 | PASS |  |
| 7.1 | PASS |  |
| 7.2 | PASS |  |
| 7.3 | PASS |  |
| 7.4 | PASS |  |
| 7.5 | PASS |  |
| 7.6 | PASS |  |
| 7.7 | PASS |  |
| 7.8 | PASS |  |
| 8.1 | PASS |  |
| 8.2 | PASS |  |
| 8.3 | PASS |  |
| 8.4 | PASS |  |
| 8.5 | PASS |  |
| 8.6 | PASS | 01.01.2027 mit zwei Spielern (`tools/two_players.py`): der zweite liest alle fünf und sieht den Begleiter laufen |
| 8.7 | PASS | Ansage nach 1,2 s, bei gewöhnlichen Fängen keine. Nur mit einem Spieler geprüft |
| 8.8 | PASS (Anzeige) | 01.01.2027 mit zwei Spielern: Freundes-Glück 0,1 daneben, 0 bei 70 Studs, gelesen am Client. Den Wert des Servers nur im Code geprüft |
| 9.1 | PASS | keine Fehler, keine `[StarPals]`-Warnung; die Net-Zeilen kommen von den absichtlich falschen Aufrufen |
| 9.2 | PASS | rund 50 s statt 5 Minuten: 7 Fänge, Zahlen stimmen überein |
| 9.3 | PASS | Testprofile liegen unter eigenem Schlüssel, Helfer entfernt |

## Ganze Fänge über den echten Client

`python tools/server_plan.py feel:<seltenheiten>`: Knopf und Halten simuliert, das nächste Alien über `debug("next")` festgelegt, Beamer-Stufe wie im Spielverlauf.

| Fall | Beamer | Ergebnis | Strahl-Zeit |
|---|---|---|---|
| Common | 0 | PASS, perfekt | 3,6 s |
| Uncommon | 0 | PASS, perfekt | 4,2 s |
| Rare | 1 | PASS, perfekt | 4,6 s |
| Epic | 2 | PASS, perfekt | 6,5 s |
| Legendary | 3 | PASS, perfekt | 7,0 s |
| Mythic | 5 | PASS, perfekt | 8,3 s |
| Flucht (Legendary, dauernd gehalten) | 0 | PASS, flieht | 8,3 s |

**Offene Frage zur Balance:** Laut Konzept muss man ab „Episch“ loslassen. Gerechnet reicht Dauerhalten bei Episch schon mit Beamer 0 in rund 63 % der Fälle und ab Beamer 1 immer, bei Legendär ab Beamer 3 fast immer. Loslassen ist nur schneller. Nichts geändert.

## Etappe 3a: Systeme und Menüs (31.12.2026)

`python tools/server_plan.py systems1 systems1b systems2 systems3` und `python tools/menu_input.py`, ein Spieler, nach den letzten größeren
Änderungen an den Menüs noch einmal gelaufen (`systems1b` nur davor). Unit-Tests: 10.308 bestanden, 0 Fehler.

| Test | Ergebnis | Gemessen |
|---|---|---|
| Rakete kaufen, danach fliegen | PASS | ohne Geld `poor`; nach dem Kauf 50 übrig |
| Flug zu Pink Dunes und zurück | PASS | hin 8,9 s, zurück 2,8 s. Hin so lang, weil dem Gerüst die Landeplattform fehlt und der Vorhang bis zur Zeitgrenze darauf wartet |
| Tag und Nacht | PASS | Licht wechselt (Umgebungslicht 0,66/0,59/0,63 → 0,36/0,42/0,59) |
| Nachtaktive Art | PASS | Noctulip tags 0 %, nachts 4,0 % |
| Bubble Rain, Glück | PASS | Glück 0 → 0,35, Hummbo 10,4 % → 13,0 % |
| Wettervariante, echt gewürfelt | PASS | erster Fang im Regen war eine Variante, Wert 43 (ein einziger Fall, die Quote prüft `Roll.spec`) |
| Auftrag | PASS | zu früh `locked`, dann 300, zweites Mal `claimed` |
| Geschenk | PASS | 100 und ein Speedy Snack, danach 598 s Wartezeit, zweites Mal `locked` |
| Buch-Belohnung | PASS | Fangstelle 300, Ort 1.000 und Glück +5 %, unvollständig `locked` |
| Begleiter | PASS | läuft in 5,2 Studs Abstand, normal 2,2 Studs hoch, Giant 4,0 |
| Ansage | PASS | eigener legendärer Fang: Chatzeile, kein Banner (die große Karte ist schon da). Banner über die Vorschau geprüft |
| Schnellfang | PASS | Auftauchen bis Ergebnis: fünfter Fang 2,7 s, sechster 0,9 s; seltene Arten nie |
| Auto-Fang | PASS | bei 24 Fängen abgelehnt, ab 25 drei Fänge in 35 s, bei Epic ruft er und wartet |
| Tasten 1 bis 4, Q, Klicks auf alle vier Knöpfe | PASS | |
| Fokus in Buch, Bag, Aufgaben, Einstellungen | PASS | bleibt im Fenster; mit Pfeiltasten geprüft, dazu Belohnung mit Enter abgeholt |
| Begleiter wählen, Schalter, „Less motion“, Abflug aus der Karte | PASS | |

**Nicht geprüft:** ein echtes Gamepad (Studio meldet simulierte Pad-Tasten als Tastatur: Öffnen mit Steuerkreuz und Schließen mit B sind offen),
Kumpel-Bonus und Banner mit einem echten zweiten Spieler, echtes Handy, Musik (es gibt noch kein Lied).

## Etappe 4.1: Graubau, Laufzeiten (31.12.2026)

`python tools/walk.py`, Testfiguren mit 16 Studs/s auf dem Server, kein echter Spieler.

| Strecke | Plan | Gemessen |
|---|---|---|
| Candy Loop, ganze Runde | 68 s | 68,4 s |
| Spawn → Pinwheel Field (Rand der Fangstelle) | 13,8 s | 12,4 s |
| Spawn → Eingang der Grotte | 25 s | 24,5 s |
| Spawn → Mushroom Ring | 28 s | 26,9 s |
| Kiosk → Leuchtturm | 17 s | 15,6 s |
| Südrand → Nordrand | 38 s (Luftlinie) | 37,8 s |

Alle Wege aus `MeadowPlan.PATHS` außer den fünf Trittstein-Wegen, dazu Perlenbrücke, Trittsteine vor dem Fall, Grotte und die zwei Hängebrücken: nie
hängen geblieben, kein Sprung nötig. Zwölf Randproben: jedes Mal gestoppt.

## Lebendigkeits-Regel, gemessen (tools/liveliness.py)
<!-- liveliness -->
54 Prüfpunkte (grid), Regel: 8 bewegte Dinge aus 3 Arten in 70 Studs, 30 Studs bis zur nächsten Reaktion.
Mitgezählt, obwohl dort Fels, ein Baum oder ein Haus steht: 15 (-240, -240, -180, -60, -120, -120, -60, 0, 0, -120, 0, -60, 60, 240, 60, 60, 60, -240, 120, -180, 120, 120, 180, 180, 180, -180, 240, -120, 240, 0).

| Viertel | Punkte | erfüllt | bewegt (Mittel, min) | davon in Sicht | Kleintiere | Partikel | Natur | Verkehr | Roboter | weitester Weg zu einer Reaktion |
|---|---|---|---|---|---|---|---|---|---|---|
| Crater Lake | 9 | 9 | 31.2, 8 | 15.3 | 16.0 | 4.0 | 10.0 | 0.6 | 0.7 | 28 |
| Spore Mountain | 10 | 9 | 25.8, 16 | 15.8 | 15.0 | 2.1 | 6.9 | 0.8 | 1.0 | 31 |
| Springhead Falls | 2 | 2 | 26.5, 25 | 23.0 | 11.5 | 11.0 | 2.0 | 1.0 | 1.0 | 19 |
| The Greatwood | 7 | 7 | 31.1, 18 | 21.7 | 18.7 | 1.6 | 9.9 | 0.6 | 0.4 | 28 |
| Village | 11 | 11 | 28.2, 12 | 22.7 | 10.4 | 2.3 | 12.5 | 1.4 | 1.7 | 29 |
| Windward Terraces | 15 | 15 | 31.2, 13 | 18.5 | 19.2 | 1.7 | 9.5 | 0.4 | 0.4 | 25 |

Skriptzeit je Bild am PC: Ambient 0.10 ms (Spitze 2.5), Beasts 0.00 ms (Spitze 0.2), Critter 0.04 ms (Spitze 0.8), Distance 0.03 ms (Spitze 4.0), GroundCover 0.19 ms (Spitze 6.7), Reactive 0.04 ms (Spitze 1.0), Resident 0.01 ms (Spitze 1.0), Scenic 0.17 ms (Spitze 2.6), Shard 0.06 ms (Spitze 2.5), Townsfolk 0.02 ms (Spitze 1.7), Toy 0.03 ms (Spitze 0.7), Traffic 0.25 ms (Spitze 2.1). **Zusammen 0.94 ms** (Grenze 4 ms).

Beim Messen: 51 bis 60 Bilder/s, 0 bis 9 Roboter geladen.

Unter der Regel: 
- (-120, 0) Spore Mountain: 31.1 Studs bis ShardPoint (5 geladen, 60 B/s)
<!-- /liveliness -->

## Offene Tests nachgeholt (01.01.2027, neue Karte)

| Was | Ergebnis | Befehl |
|---|---|---|
| Sichtung, Sternschnuppen, Verstecke, Robo-Käufer | alle bestanden | `server_plan.py events:sighting,meteor events:hidden,bots` |
| Wildtiere (jede 15. Gruppe), Splitter, 5 goldene Kapseln, Aufträge der Bewohner | alle bestanden | `server_plan.py living:wild living:shards,capsules living:residents` |
| 13 Dampfkatapulte, 5 Luftschächte, 3 Rutschen, 3 Seilrutschen | 24 von 24 | `server_plan.py toys:launch toys:lift,slide,zip` |
| Bahn, ganze Runde, 7 Halte, 124 s | bestanden nach Korrektur der Strecke | `server_plan.py tram` |
| Handy: Galaxy A06 nachgestellt (705 x 338), Grafikstufe 3, 20 Bildschirme samt Flug | 20 von 20 nach vier Korrekturen | `flight_test.py ORDNER space_p`, vorher Gerät in Studio einstellen |
| Zwei Spieler in einem Server | 16 von 16 nach einer Korrektur (gleicher Sitz in der Bahn) | `two_players.py` |

Die 60 Bilder/s am nachgestellten Handy kommen vom PC. Ein echtes Handy ist damit nicht gemessen.

## Alles zum Mitfahren (02.01.2027, Version 393)

| Was | Ergebnis |
|---|---|
| Seilrutschen ZB-01 bis ZB-03 | 30 von 30 Fahrten bis ans Ziel, danach die Enden von ZB-01 und ZB-02 noch 3 bis 5 Studs verschoben |
| Katapult LP-02 (neuer Platz) | 3 von 3 |
| Rutschen SL-01, SL-02, SL-04 | 3 von 3, SL-02 auch zu Fuß von der Felsbrücke |
| Hochpuster BL-01, 03, 04, 06 | bestanden |
| Hochpuster BL-02 | fährt und landet sicher auf 13,1; der Plan nennt 16, darum meldet der Test einen Fehler |
| Bahn | ganze Runde, 7 Halte, 124 s, nichts im Weg, Ausstieg am Boden |

Nicht geprüft: zweiter Spieler, Nacht, Abspringen von der Seilrutsche, Container/Mast/Landefeld mit echter Figur.
