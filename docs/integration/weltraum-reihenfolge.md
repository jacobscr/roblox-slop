# Weltraum einbauen: die eine Reihenfolge

Stand 31.12.2026. Diese Datei ersetzt die Reihenfolgen in `flight.md` (Abschnitt 5) und `space-data.md` (Kopf und Abschnitt 2). Bei Widerspruch gilt sie.
Weltbau (`flight.md` 4, `space-data.md` 3) und Testlisten (`flight.md` 6, `space-data.md` 5) gelten weiter.

**Seit dem 01.01.2027 eingebaut und im Playtest geprüft** (`flight_test.py ORDNER space_c space_d space_e space_r`, alle grün; offen ist nur Schritt 11). Davor geprüft ohne Studio: Typprüfung und Tests in Lune (Abschnitt 6).

## 1. Kurz
Alle Änderungen an bestehenden Dateien liegen fertig als Patch bei, von einer Probekopie erzeugt und mit den Tests geprüft:

```
git apply --3way docs/integration/weltraum.patch
```

Er ändert 35 Dateien. Von Hand muss aus `flight.md` und `space-data.md` nichts mehr kopiert werden.
Ohne den Patch liegen die neuen Dateien nur da: Nichts lädt sie. `SpaceRules.spec` und ein Block in `Space.spec` sind bis dahin rot.

## 2. Reihenfolge
1. Branch mergen. Dann `weltraum.patch` anwenden, als **ein** Commit. Teile davon einzeln einzubauen lohnt nicht, die Dienste prüfen beim Start, ob ihre Haken da sind.
2. Ohne Studio: `lune run tools/run_specs_lune.luau` und `lune run tools/test_space_service_lune.luau`. Beides grün.
3. Sync, dann `tools/run_tests.luau` in Studio. Alles grün.
4. **Alter Spielstand:** im Playtest am Boden fangen, verkaufen, kaufen, reisen. Es muss sich verhalten wie vorher.
5. Grauer Flugtest: `flight_grey` aus `flight.md` 5 im Edit-Modus, von Hand fliegen und landen, dann die Skripte F und X aus `flight.md` 6.
6. Zonen, Tore, Splitter und Kapseln prüfen. Dafür muss nichts gebaut werden: Fehlen die Marken in `World.starsea`, legt `SpaceService` sie beim Start aus `SpaceZones` unsichtbar an.
7. Welt bauen: Raketen, Planeten mit **Radius 420** (`SpaceZones.globeRadius`), Station mit sechs Pads, Pads an den Orten. `FlightGrey` löschen.
   Pads brauchen echten Boden, darum legt der Server sie nicht selbst an: Tag `LandingPad`, `SiteId = "starsea"`, `PadId = "station_1"` bis `"station_6"`.
8. Fangen im All, Gezeiten, Schwärme, Rennen, Luma, Komet, Wurmlöcher, Fotos (Abschnitt 5).
9. Modelle für Schwarm, Komet, Wal, Ringe (Abschnitt 4). Bis dahin stehen schlichte Ersatzteile da.
10. Zwei Clients, dann Handy 844 × 390, Leistung.
11. **Ganz zum Schluss**, wenn die Raketen für alle fliegen: `git apply --3way docs/integration/weltraum-unvisited.patch`. Danach führt die Sternkarte nur noch zu Orten, an denen man selbst gelandet ist.
    Wer schon mehrere Orte kannte, muss sie einmal neu anfliegen.

## 3. Wo die beiden Anleitungen sich widersprachen
| Punkt | Entscheidung |
|---|---|
| `State.getSite()` | Nur die Fassung aus `flight.md`: `FlightController` ruft `State.setInSpace(on)`, dann antwortet `getSite()` mit `"starsea"`. Die Positionsrechnung im Client aus `space-data.md` 2.1 entfällt |
| Ort auf dem Server | `WorldMap.placeOf` aus `space-data.md` 2.1 bleibt. `profile.site` ist im All weiter der letzte Landeplatz. Auch `SightingService.playersAt` fragt jetzt `placeOf`, sonst zählen Piloten im All als Besucher am Boden |
| Planetenradius | **420** überall. 700 und 800 in `world/space/Globes.luau` gelten nicht. Tor-Säulen höchstens 160 hoch |
| `here` im `TravelService` | über `placeOf`, statt eigener Abstandsrechnung aus `flight.md` 2.2. `Travel.Go("starsea")` ist gesperrt, ins All kommt man nur mit dem Schiff |
| `unvisited` | eigener Patch, letzter Schritt |
| Splitter neu senden | `SpaceService` merkt den Ortswechsel über `placeOf`. Kein Haken an `FlightService.entered` |
| Reichweite im All | `ShardService.setReachCheck`: Es zählt die geflogene Strecke der letzten 1,5 s, nicht nur der Punkt, plus 0,25 s Fahrt, weil der Server das Schiff bis 0,2 s verspätet kennt |
| Kiosk im All | `isAtKiosk` rechnet mit `SpaceRules.kioskAt`, ohne Tag und ohne Modell |
| Glück im Lost Moon | `HiddenSpotService` bleibt. `SpaceRules.extraLuck` zieht dessen Anteil ab, so stapelt nichts |
| Fund des Lost Moon | über `HiddenSpotService.discovered`. Der Zähler für Captain Wick kommt über `setDiscoveredCount` |
| Zonenbanner | nur noch `SpaceBanner`. `FlightHud` behält `showBanner`, sein eigenes Zonenbanner ist weg |
| Texte | nüchterne Fassung nach `docs/STIL.md`. Die Liste in `space-data.md` 1.9 und die Zeile `greeting` in `SpaceZones` werden nicht benutzt |

**Zusätzlich im Patch, bei der Durchsicht gefunden:**
- Eine an der Station gekaufte Rakete wirkt sofort im Flug (Tempo, Reichweite, Zonen). Das Modell wechselt erst beim nächsten Einsteigen.
- Die Fang-Pille (`CatchHud`) steht im Flug über den Zahlen des Schiffs statt darauf. Landefelder zeigt `FlightHud` im All erst ab 500 Studs.

## 4. Neue Dateien
| Datei | Aufgabe |
|---|---|
| `shared/Logic/SpaceRules` | reine Regeln: geflogene Strecke, Rennen, Medaillen, Kometenstaub, Luma, Kioske, Liste der Marken |
| `server/Services/SpaceService` | Glück und Chancen, Rennen, Staub, Luma, Fotos, Wurmlöcher, Lost Moon, Marken |
| `client/Controllers/SpaceController` | was um das Schiff los ist, Ansagen an den Server, dieselben Glücksregeln für die Anzeige |
| `client/Controllers/SpaceSceneController` | macht Schwarm, Komet, Wal, Ringe, Fotorahmen, Wurmloch und Bojen sichtbar |
| `client/UI/SpaceBanner`, `TideClock`, `SpaceMarkers`, `SpaceHud`, `BookStarsea` | Zonenbanner, Gezeiten-Uhr, Marken am Rand, Aktionsknopf mit Rennanzeige, Buchteil Starsea |
| `shared/Tests/SpaceRules.spec` | Tests der Regeln |
| `tools/run_specs_lune`, `lune_modules`, `test_space_service_lune` | alle Specs und der `SpaceService` ohne Studio ([Lune](https://lune-org.github.io/docs) 0.10.5) |

**Modelle für `SpaceSceneController`:** Ordner `ReplicatedStorage.StarPalsSpaceScene` mit Models namens `Shoal`, `Comet`, `Whale`, `Ring`, `RingStart`, `PhotoFrame`, `Wormhole`, `Buoy`.
Je Zone eigene mit `Shoal_<zonen-id>` und `Buoy_<zonen-id>`. Vorne ist −Z, Pivot in der Mitte, alles verankert und ohne Kollision.
Attribut `Radius` (Studs) an Schwarm, Ring und Wurmloch, dann passt der Code die Größe an. Was fehlt, ersetzt er durch einfache Teile.
Das Ganze wird mit `PivotTo` bewegt. Einzelne Teile bewegen sich nicht, die Attribute `Spin`, `Sway` und `Scroll` liest noch niemand.
`world/space` ist alter Stil und nur Maßvorlage. Farben und Aussehen stehen in `docs/stil/welten.md`, Abschnitt 6.

**Bedienung:** Aktion im Flug ist am PC **E**, am Gamepad der rechte Stick, am Handy ein Knopf über den Zahlen.

## 5. Im Playtest prüfen (zusätzlich zu `space-data.md` 5)
Uhr stellen mit `workspace:SetAttribute("SP_DebugTimeOffset", sekunden)`, Tag mit `SP_DebugDayOffset`.
1. Banner je Zone einmal, nicht während eines Fangs. Gesperrte Zone nennt die richtige Rakete. Lost Moon heißt „???“, bis er gefunden ist, auch bei vollem Beutel zeigt kein Zeichen hin.
2. Gezeiten-Uhr statt Tag-Nacht-Pille, Blatt öffnet und schließt. Zurück am Boden ist die alte Pille wieder da.
3. Schwarm: Marke, Lichter und +25 % am selben Ort. Zwei Clients sehen dasselbe.
4. Rennen startet am ersten Ring, Anzeige und Server zählen gleich. Wegfliegen beendet es. Medaille wird je Tag einmal bezahlt.
5. Mit jeder Rakete bei vollem Tempo: Splitter, Kapseln, Ringe und Wurmloch reagieren ohne „zu weit weg“.
6. Wurmloch: zweites Ende entdecken wirft nicht sofort zurück. Danach führt jeder Einflug hinüber, die Gegend lädt rechtzeitig.
7. An Station und Boje: Knopf erst, wenn das Schiff in Reichweite zum Stehen kommt. Verkauf klappt. An der Boje gibt es keine Ausrüstung.
8. Rakete an der Station kaufen und sofort in die neue Zone fliegen.
9. Handy: Knopf, Zahlen, Pille „Beutel voll“ und Marken überdecken sich nicht.
10. Buch, Reiter Starsea: fünf Reiter passen, Rennen, Fotos und Wurmlöcher stehen unten.
11. Spiel im Schweif des Kometen verlassen: Der Staub ist nach dem Wiederkommen da.

## 6. Was geprüft ist und was nicht
**Geprüft ohne Studio:** alle 15 Specs, 68 Prüfungen am echten `SpaceService` mit nachgebauten Nachbardiensten, Typprüfung mit `luau-lsp` ohne neue Fehler, Patch lässt sich sauber anwenden.
**Nicht geprüft:** alles, was man sieht und fühlt. Oberfläche, Ersatzmodelle, Eingabe, Streaming beim Wurmloch, Bildrate, Zusammenspiel mit dem echten Flug. `FlightService` und `FlightController` liefen selbst noch nie.

**Bekannt und so gelassen:**
- Lumas Glück und ihre Pause stehen nicht im Spielstand. Wer neu beitritt, verliert das Restglück und kann wieder füttern (kostet ein Leckerli). Auch die Staubgrenze je Komet beginnt neu.
- Rennzeiten sind auf etwa 0,2 s genau, weil der Server das Schiff nur so oft sieht.
- `Strings.luau` enthält den Schlüssel `book.found` doppelt, schon vor dieser Arbeit.
- Neue Namen und Farben aus `docs/stil/welten.md` (Rust Nebula, Boulder Drift und andere) sind noch nicht in `SpaceZones`. Der neue Code liest alle Namen und Zonenfarben von dort.
