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
| 8.6 | TEILWEISE | die fünf Attribute werden gesetzt; dass ein zweiter Spieler sie liest, braucht zwei Spieler |
| 8.7 | PASS | Ansage nach 1,2 s, bei gewöhnlichen Fängen keine. Nur mit einem Spieler geprüft |
| 8.8 | NICHT GEPRÜFT | braucht zwei Spieler |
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
55 Prüfpunkte (grid), Regel: 5 Lebewesen in Sicht (70 Studs), 8 bewegte Dinge in Sicht, 30 Studs bis zur nächsten Reaktion.

| Viertel | Punkte | erfüllt | Lebewesen (Mittel, min) | Bewegtes (Mittel, min) | weitester Weg zu einer Reaktion |
|---|---|---|---|---|---|
| Crater Lake | 9 | 7 | 11.0, 3 | 32.3, 16 | 24 |
| Spore Mountain | 12 | 10 | 13.0, 0 | 21.8, 6 | 19 |
| Springhead Falls | 2 | 2 | 19.5, 18 | 25.5, 21 | 17 |
| The Greatwood | 7 | 5 | 14.7, 1 | 42.6, 20 | 21 |
| Village | 11 | 11 | 19.0, 5 | 55.1, 32 | 27 |
| Windward Terraces | 14 | 13 | 12.1, 3 | 36.1, 17 | 20 |

Skriptzeit je Bild am PC: Ambient 0.13 ms (Spitze 0.7), Beasts 0.14 ms (Spitze 2.7), Critter 0.06 ms (Spitze 1.0), Distance 0.03 ms (Spitze 3.4), GroundCover 0.22 ms (Spitze 5.0), Reactive 0.05 ms (Spitze 0.8), Resident 0.01 ms (Spitze 1.0), Scene 0.15 ms (Spitze 1.8), Scenic 0.18 ms (Spitze 2.1), Shard 0.06 ms (Spitze 0.9), Townsfolk 0.02 ms (Spitze 1.9), Toy 0.02 ms (Spitze 0.2), Traffic 0.28 ms (Spitze 2.0), Wildlife 0.12 ms (Spitze 1.3). **Zusammen 1.46 ms** (Grenze 4 ms).

Unter der Regel: 
- (-120, -120) Spore Mountain: 0 Lebewesen (nah 19), 6 bewegt (nah 70)
- (-120, 0) Spore Mountain: 3 Lebewesen (nah 11)
- (60, -180) The Greatwood: 4 Lebewesen (nah 27)
- (60, -240) The Greatwood: 1 Lebewesen (nah 9)
- (120, -120) Crater Lake: 3 Lebewesen (nah 15)
- (120, 120) Crater Lake: 4 Lebewesen (nah 15)
- (180, 240) Windward Terraces: 3 Lebewesen (nah 20)
<!-- /liveliness -->
