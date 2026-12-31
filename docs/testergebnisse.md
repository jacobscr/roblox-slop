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
