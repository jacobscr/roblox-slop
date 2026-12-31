# Weltraum-Konzept: die Starsea

Stand 31.12.2026. Ausarbeitung zu `docs/KONZEPT.md`, Abschnitt 13. Alle Zahlen stehen in `src/shared/Config/SpaceZones.luau` und `SpaceAliens.luau`.
Einbau: `docs/integration/space-data.md`. **Noch nichts davon lief in Studio.** Die Wirtschaft ist nur simuliert, nicht mit Menschen getestet.

## 1. Kurz gesagt
Der Weltraum ist das Meer des Spiels. Man fliegt mit der eigenen Rakete hinein, überall kann man fangen, und in jedem Gebiet leben andere Aliens.
Dazwischen treiben Schwärme, zieht ein Wal vorbei, leuchtet eine Station. Man kann nicht kämpfen, nicht abstürzen, nicht stranden.

Drei Sätze, an denen sich jede Entscheidung misst:
1. Ein Kind mit einem Handy und einem Daumen kommt überall hin und immer nach Hause.
2. Nach höchstens 10 Sekunden Flug passiert etwas Neues.
3. All und Land bringen gleich viel. Man fliegt, weil man Lust hat, nicht weil man muss.

## 2. Was wir von Fisch übernehmen
**[B]** = steht in der Quelle (Fan-Seiten, nicht selbst gespielt). **[V]** = unsere Folgerung.

| Fisch | Beleg | Bei uns |
|---|---|---|
| Offenes Meer ist ein eigener Fangbestand. Es füllt das Wasser zwischen den Inseln und hat keine festen Ränder. 20 Arten im Buch, dazu geheime. | [B 1, 2] | „Open Space“ mit eigenem Bestand, überall zwischen den Zonen |
| Fischschwärme („Fish Abundance“) erhöhen die Chance auf bestimmte Arten. Mit 11 % kommt stattdessen eine Haijagd. | [B 3] | Schwärme: eine Art ist doppelt so häufig, dazu +25 % Glück |
| Strudel mit Lichtsäule: nur dort gibt es einen bestimmten Fisch. „Lucky Pool“: +55 % Glück. | [B 3] | Lichtsäule für Schwärme. Keine Art hängt an einem Schwarm |
| Megalodon-Jagd: Ansage an alle, roter Kreis, rote Wolken, sichtbar auf dem Radar. Laut einer Quelle 15 Minuten. | [B 3, 4] | Komet: Ansage an alle, von weitem zu sehen, 4 Minuten |
| Walwanderung: Die Tiere ziehen auf einer Strecke durchs Meer, man fährt mit. Ansage an alle, höchstens 15 Minuten. | [B 5] | Sternwal Luma. Sie ist immer da und wird nicht gefangen |
| Boote von 25 bis 260 Studs pro Sekunde, Ruderboot 25, Jetski 180, Kraken-Boot 260. | [B 6] | Raketen von 90 bis 240. Die erste ist viel schneller als ein Ruderboot |
| Fern der Küste verliert man leicht die Richtung. Wetter wechselt oft. | [B 1] | Heimstrahl, Knopf „Fly home“, eine Uhr für alle |

Reisezeiten zwischen Inseln fanden wir in keiner Quelle. Unsere Zeiten sind eigene Werte **[V]**.

**Bewusst anders [V]:** Schwärme leeren sich nie, niemand nimmt anderen etwas weg. Es gibt keine Gebiete, in denen einem etwas passiert.
Keine Art ist an Wetter gesperrt, nur das mythische Wesen. Kein Kauf hilft beim Warten.

Quellen:
1. [Hablamos de Gamers: The Ocean](https://hablamosdegamers.com/en/guides/the-ocean-location-in-fisch-all-about-roblox)
2. [Deltia's Gaming: Open Ocean Bestiary](https://deltiasgaming.com/?p=199019)
3. [Sportskeeda: Fisch Events](https://www.sportskeeda.com/roblox-news/fisch-events-guide-explained)
4. [Sportskeeda: Megalodon](https://www.sportskeeda.com/roblox-news/roblox-fisch-megalodon-event-guide)
5. [GINX: Whale Migration](https://www.ginx.tv/en/fisch-whale-migration)
6. [Of Zen and Computing: Boote](https://www.ofzenandcomputing.com/fisch-boat-tier-list/)

## 3. Die Karte
Mitte der Starsea in der Welt: (1500, 7000, 1500), Radius 4.500 Studs. Alle Angaben unten sind relativ zu dieser Mitte (x, Höhe, z).

```
 z                        (von oben)
-2600            Cotton Nebula
-1600  POMPOM                                  Aurora Veil (oben)
       Orbit   Lantern Harbour
 -700                        Comet Trail
    0  Pebble Garden
 1100                     (Lost Moon, tief unten)
 1500                                        GLIMMER, Orbit
 3300                       The Quiet Deep (unten)
       x: -2200   -1000        300           2100   2500
```

Pompom hängt bei (-2200, 0, -1600), Glimmer bei (2100, 200, 1500). Beide Kugeln haben 420 Studs Radius. Von Mitte zu Mitte sind es 5.300 Studs.

### Zonen
Flugzeit = vom Tor der Bubble Meadow bis zur Mitte der Zone, im normalen Tempo. Schub macht es kürzer. Fett ist die Rakete, die man dafür braucht.

| Zone | Spot-ID | Mitte | Radius | Rakete | 0 | 1 | 2 | 3 |
|---|---|---|---|---|---|---|---|---|
| Pompom Orbit | `space_orbit_pompom` | (-2200, 0, -1600) | 800 | 0 | **da** | da | da | da |
| Lantern Harbour | `space_harbour` | (-1100, 150, -1040) | 380 | 0 | **7 s** | 5 s | 4 s | 3 s |
| Cotton Nebula | `space_nebula` | (-900, 300, -2600) | 480 | 1 | | **11 s** | 8 s | 6 s |
| Pebble Garden | `space_asteroids` | (-2300, -200, 50) | 450 | 1 | | **12 s** | 9 s | 7 s |
| Comet Trail | `space_comet` | (300, 400, -700) | 480 | 2 | | | **12 s** | 9 s |
| Glimmer Orbit | `space_orbit_glimmer` | (2100, 200, 1500) | 800 | 2 | | | **26 s** | 20 s |
| Lost Moon (versteckt) | `space_lost_moon` | (100, -1100, 1100) | 240 | 2 | | | **18 s** | 14 s |
| Aurora Veil | `space_aurora` | (2500, 600, -1700) | 550 | 3 | | | | **18 s** |
| The Quiet Deep | `space_deep` | (300, -500, 3300) | 650 | 3 | | | | **21 s** |
| Open Space | `space_open` | überall sonst | 4.500 | 0 | überall in Reichweite | | | |

Keine Zone berührt eine andere. Jede Zone liegt ganz in der Reichweite der Rakete, die sie verlangt. Beides prüft der Test.

### Wie die Zonen aussehen und sich anfühlen
- **Pompom Orbit:** Rosa Planet füllt das halbe Bild. Zuckerwatte-Ringe, Seifenblasen, die Lichtsäulen der Landeplätze. Ton: Spieluhr. Gefühl: zu Hause.
- **Lantern Harbour:** Hafen aus warmem Holz und Messing, hunderte Papierlaternen, kleine Raketen legen an. Ton: Akkordeon und Tassen. Gefühl: Jahrmarkt am Abend.
- **Cotton Nebula:** Wolken wie Watte in Rosa und Pfirsich. Man fliegt durch, sie federn auseinander und leuchten nach. Ton: weich gedämpft.
- **Pebble Garden:** Runde Brocken mit Moos, Blumen und kleinen Fenstern. Anstoßen federt sanft zurück. Ton: Holzklötze. Gefühl: Spielplatz.
- **Comet Trail:** Goldene Funkenspur, der man wie einer Straße folgt. Kleine Kometen überholen einen. Gefühl: Tempo.
- **Glimmer Orbit:** Violette Kristallsplitter, die beim Vorbeiflug klingen. Der Planet leuchtet von innen.
- **Aurora Veil:** Grüne und magentafarbene Lichtvorhänge, 800 Studs hoch, mit Lücken zum Durchfliegen. Ton: leiser Chor.
- **The Quiet Deep:** Dunkles Pflaumenblau, wenige große Sterne, riesige sanfte Umrisse in der Ferne. Fast still. Kein Schreck, nur Staunen.
- **Lost Moon:** Ein cremeweißer Mond mit schlafendem Gesicht, ganz tief unten. Ein einziges Licht brennt.
- **Open Space:** Violett, nicht schwarz. Immer sind mindestens zwei Ziele zu sehen: ein Planet, ein Leuchten, eine Laterne.

Der Bau der Modelle liegt beim Modell-Agenten. Wichtig ist: **Jede Zone hat eine eigene Hauptfarbe** (`color` in `SpaceZones`), die man von weitem sieht.

## 4. Die Bewohner der Starsea
20 neue Arten: 6 gewöhnlich, 4 ungewöhnlich, 4 selten, 3 episch, 2 legendär, 1 mythisch. Alle schweben. Mehr warme als blaue Farben, weil die Galerie zu blau war.

| Art | Stufe | Idee | Zonen | Lieblingsgezeit |
|---|---|---|---|---|
| Twinkip | gewöhnlich | gelber Stern mit Schal | Pompom, Hafen, offen | Solar Wind |
| Moofin | gewöhnlich | rosa Wattekuh mit Flossen | Pompom, Hafen, offen, Nebel, Asteroiden | Nebula Bloom |
| Crumbit | gewöhnlich | kleiner Asteroid mit Ohren | offen, Nebel, Asteroiden, Lost Moon | Solar Wind |
| Zippet | gewöhnlich | flinker Funke mit Ohren | offen, Kometen, Glimmer | Comet Pass |
| Glimsy | gewöhnlich | Fliederschnecke | Glimmer, Aurora, Tiefe | Nebula Bloom |
| Snoozle | gewöhnlich | schlafender Mondwurm | Kometen, Lost Moon, Aurora, Tiefe | Solar Wind |
| Floofel | ungewöhnlich | Sternqualle mit Blatt | Pompom, Hafen, offen, Nebel | Nebula Bloom |
| Orbitoo | ungewöhnlich | oranger Satellit | nahe Zonen, Kometen, Lost Moon | Solar Wind |
| Cometot | ungewöhnlich | Kometenkind | Nebel, Asteroiden, Kometen, Glimmer | Comet Pass |
| Noodlune | ungewöhnlich | langer Nudeldrache | Glimmer, Lost Moon, Aurora, Tiefe | Nebula Bloom |
| Nebbit | selten | Nebelhase | Pompom, Hafen, offen, Nebel, Asteroiden | Nebula Bloom |
| Flarepup | selten | Kometenwelpe | Nebel, Asteroiden, Kometen, Glimmer | Comet Pass |
| Shelluna | selten | Mondschildkröte | nahe Zonen, Lost Moon | Solar Wind |
| Wispern | selten | Laternenqualle | Glimmer, Lost Moon, Aurora, Tiefe | Solar Wind |
| Mooncalf | episch | Baby-Mondwal | nahe Zonen, Kometen, Glimmer, Lost Moon | Nebula Bloom |
| Saturnip | episch | goldene Ringschnecke | alle | Solar Wind |
| Veiloo | episch | gefaltetes grünes Licht | nur Aurora, Tiefe | Comet Pass |
| Novabun | legendär | Sonnenaufgangshase | bis Glimmer und Lost Moon | Solar Wind |
| Eclipsoo | legendär | kleine Sonnenfinsternis | Asteroiden bis Tiefe | Comet Pass |
| **Vastara** | mythisch | uralter Lichtgeist, größte Ruhe | nur Tiefe, nur im Comet Pass | |

Vastara benutzt den Körper der harten Wesen, aber **ohne Hörner und Stacheln**, in Nachtviolett mit warmem Goldlicht. Es soll ehrfürchtig machen, nicht erschrecken.

**Die Regel der Chancen bleibt:** In jeder Zone 60 / 25 / 10 / 4 / 0,9 / 0,1 %. Fehlt Mythisch, geht sein Anteil wie bisher an die anderen Stufen.
Innerhalb einer Stufe hat jede Art je Zone einen Anteil. So hat jede Art eine Heimat, und jede Zone fühlt sich anders an.

## 5. Gezeiten statt Tag und Nacht
Im All gibt es keinen Tag. Dafür kommen drei Gezeiten, immer reihum, auf allen Servern gleich. Alle 10 Minuten beginnt eine und dauert 4 Minuten.
Sie startet 2 Minuten nach dem Ende des Planetenwetters. So ist immer entweder unten oder oben etwas los, und nie beides zugleich.

| Gezeit | Glück | Wirkung | Aussehen |
|---|---|---|---|
| **Solar Wind** | +15 % | Alle Raketen fliegen 20 % schneller | goldene Streifen ziehen vorbei |
| **Nebula Bloom** | +15 % | Schwärme sind anderthalbmal so groß | rosa Blütenwolken gehen auf |
| **Comet Pass** | +35 % | Der große Komet kommt. Variante „Stardusted“, Vastara wacht auf | Funkenregen, ein Schweif quer am Himmel |

- Arten mit passender Lieblingsgezeit sind dann **dreimal so häufig innerhalb ihrer Stufe**. Die Stufen selbst ändern sich nicht. Die Gezeit ist ein Schubs, keine Sperre.
- Das Buch nennt die Lieblingsgezeit offen. Die Uhr oben zeigt „Comet Pass in 4:10“.
- Nachts-Arten gibt es im All nicht.

## 6. Schwärme
Ein Schwarm ist eine leuchtende Wolke kleiner Aliens **einer** Art, die 4 Minuten lang durch eine Zone treibt.
- Es gibt vier Bahnen, eine je Raketenstufe. Jede hat in 4 von 5 Minuten einen Schwarm. Auch die Startrakete hat also fast immer ein Ziel.
- Drinnen: diese Art doppelt so häufig, dazu +25 % Glück. Radius 90 Studs, man muss nicht zielen.
- Die Art ist ungewöhnlich (50 %), selten (38 %) oder episch (12 %).
- Er treibt langsamer als 3 Studs pro Sekunde. Wer fängt, fällt nicht heraus. Endet er mitten im Fang, zählt der Fang trotzdem.
- Zeichen: Lichtsäule, Symbol der Art, Entfernung am Bildrand. Nur Schwärme in Reichweite werden angezeigt.
- Alle Server berechnen ihn aus der Uhr. Es muss nichts gesendet werden.

## 7. Fangen vom Schiff aus
Gleiches Minispiel „Sanfter Strahl“, gleicher Wurf auf dem Server, gleiche Seltenheiten. Nur das Drumherum ist anders.

1. Man fliegt irgendwo. Der große Knopf zeigt immer „Lure“, dazu klein den Namen der Zone. Es gibt keinen Ring, in den man treffen muss.
2. **Ein Tipp.** Das Schiff bremst selbst in 0,6 s und hält seine Lage. Das Leckerli fliegt nach vorne.
3. Das Alien taucht **16 Studs vor der Nase** auf. Die Kamera schwenkt sanft hin.
4. Halten und Loslassen wie am Boden. Der Steuerknüppel ist so lange aus, damit der zweite Daumen nichts kaputt macht.
5. Karte. Danach fliegt man weiter, sobald der Knüppel eine Viertelsekunde gedrückt ist. Tippt man wieder „Lure“, bleibt man einfach stehen.

- „Back“ bricht jederzeit ab, das Leckerli kommt zurück. Schnellfang und Auto-Fang gelten wie am Boden. Auto-Fang lenkt das Schiff nie.
- Andere Schiffe schieben einen nicht weg. Beim Fangen ist das eigene Schiff für andere durchlässig.
- Der Kumpel-Bonus gilt mit denselben 40 Studs. Zwei Schiffe nebeneinander reichen.
- Der Server prüft Zone, Rakete, Reichweite und dass sich das Schiff höchstens 60 Studs bewegt. Der Client sagt nur „ich möchte“.

## 8. Was man sonst tun kann
| Was | Wie | Belohnung (mal `worldMult`) |
|---|---|---|
| **Station** | Andocken an 6 Buchten, das Fenster öffnet sich am Schiff. Oder aussteigen und herumlaufen | Kiosk mit allem, 4 Bewohner mit Aufträgen (60 bis 80, einmalig 150) |
| **Verkaufsbojen** | Eine in jeder anderen benannten Zone. Vorbeifliegen, tippen | verkaufen |
| **Splitterfelder** | Lange Bögen zum Durchfliegen, 6 Splitter je Bogen, Sammelweite 16 Studs | 1 je Splitter, wächst nach 12 Minuten nach |
| **Kapseln** | 5 je Tag, je eine aus fünf Gegenden. Zwei erreicht man immer mit der Startrakete | wie am Boden, Leckerlis |
| **Ringrennen** | 4 Strecken gegen die Uhr, nie gegen andere. Verpasster Ring kostet nur Zeit | je Tag und Strecke 15 / 25 / 40 |
| **Komet jagen** | Im Comet Pass in den Schweif fliegen. Er fliegt 32 Studs/s, jede Rakete kommt mit | 0,5 je Sekunde, höchstens 30 |
| **Sternwal Luma** | 190 Studs lang, zieht in 20 Minuten ihre Runde. Neben ihr herfliegen, ein Leckerli geben, sie singt | die nächsten 3 Fänge +25 % Glück, alle 20 Minuten |
| **Wurmlöcher** | 2 Abkürzungen (Hafen und Glimmer, Nebel und Aurora). Offen, sobald man beide Enden berührt hat | Zeit |
| **Fotostellen** | 6 Bilderrahmen im All. Hineinfliegen, Knopf drücken | einmalig 30, Stempel |
| **Geheimnis** | Der Lost Moon steht auf keiner Karte. Captain Wick gibt den Tipp: „Look down, far below.“ | einmalig 1.000, eigene Zone mit +25 % Glück |

- **Medaillen sind fair:** Die Zeiten richten sich nach der eigenen Rakete. Gold im First Loop ist mit der Startrakete 53 s, mit der besten 20 s.
- **Luma ist kein Fang.** Sie steht nicht im Buch und hat keinen Lebensbalken. Wer sie anstupst, bekommt eine Blase.
- **Glück stapelt sich nicht:** Schwarm, Lost Moon und Luma zählen nicht zusammen, nur das Beste. Mit allem anderen kommt man auf höchstens +295 %. Der Deckel von +300 % bleibt.
- Kumpels fliegen gern nebenher. Splitter, Rennen und Luma gibt es für jeden einzeln, nie weniger, weil andere da sind.

## 9. Die ersten fünf Minuten im All
Nach rund 12 Fängen (etwa bei Minute 5 bis 6) sagt Pip: „Your rocket is ready!“. Ein Pfeil zeigt zum Landeplatz. Man darf ablehnen. Der Hinweis kommt später einmal wieder.

| Zeit | Was passiert | Text (höchstens 8 Wörter) |
|---|---|---|
| 0:00 | Einsteigen, ein Knopf. Die Rakete hebt selbst ab | „Hold up to fly!“ |
| 0:12 | Durch die Wolken. Stille, dann öffnet sich das All. Pompom riesig darunter, die Laternen voraus | „Wow. This is the Starsea!“ |
| 0:20 | Eine Splitterlinie führt vom Tor weg. Wer ihr folgt, lernt lenken | „Follow the sparkles!“ |
| 0:40 | Ein Schwarm oder ein paar Aliens in der Nähe | „Tap to lure an alien!“ |
| 1:00 | Erster Fang im All. Sicher eine neue Art, denn hier war man noch nie | „New pal! Only lives in space!“ |
| 1:45 | Der Hafen leuchtet. Automatisches Andocken | „Sell at the harbour!“ |
| 2:30 | Captain Wick stellt sich vor. Erster Auftrag, wenn man will | |
| 3:30 | Freies Spiel: Ring in Sicht, Luma singt in der Ferne, offene Zonen glimmen am Horizont | |
| 4:30 | Hinweis, falls man zum Rand fliegt oder „Fly home“ noch nie benutzt hat | „Tap here to fly home!“ |

- Der erste Flug hat keine Ansagen und keine Fenster außer diesen Zeilen.
- Ist gerade kein Schwarm da, zeigt der Pfeil einfach ins offene All. Man kann ja überall fangen.
- Wer nie fliegen will, verliert nichts. Rakete und Landeplätze gibt es weiter am Kiosk, die Sternkarte bringt zu schon besuchten Orten.

## 10. Fortschritt

### Raketen
| Stufe | Name | Preis | Tempo | Schub | Reichweite ab Pompom | Öffnet im All | Öffnet am Boden |
|---|---|---|---|---|---|---|---|
| 0 | Little Hopper | 0 | 90 | ×1,5 | 1.700 | Orbit, Hafen, offenes All | Bubble Meadow |
| 1 | Dune Skipper | 750 | 130 | ×1,55 | 2.300 | Nebel, Asteroiden | Pink Dunes |
| 2 | Star Jumper | 6.500 | 180 | ×1,6 | 6.200 | Kometen, Glimmer, Lost Moon | Crystal Hollow |
| 3 | Aurora Express | 32.000 | 240 | ×1,7 | alles | Aurora, Tiefe | Frost Lake |

Preise bleiben unverändert. Jede Rakete öffnet also einen Ort am Boden **und** mindestens zwei Zonen. Der Kiosk zeigt beides.
Schub hält 3 Sekunden und füllt sich in 6 Sekunden von selbst. Er kostet nie etwas.

### Die anderen Werkzeuge
- **Scanner:** Glück und Locktempo wie am Boden. Im All zeigt er zusätzlich, wie weit Schwärme angezeigt werden (800 Studs je Stufe, mindestens 1.500). Reine Anzeige.
- **Beamer:** gleich. Man sieht ihn als Strahl aus der Nase der Rakete.
- **Bag:** gleich groß. Durch die Bojen ist man nie weit vom Verkauf.
- **Leckerlis** wirken gleich und sind das Futter für Luma.

### Weiche Grenze
200 Studs vor dem Ende der Reichweite wird es am Rand etwas nebliger, und Pip sagt: „That's far! A Star Jumper can go there.“
Fliegt man weiter, dreht das Schiff in einem weiten Bogen um. Es wird nicht langsamer, es rumpelt nicht, nichts geht verloren.
Gesperrte Zonen sieht man von weitem leuchten, mit Namen und der nötigen Rakete. Vorfreude statt Wand.

### Buch
Das Buch bekommt den Reiter „Starsea“ mit 10 Abschnitten. Der Lost Moon steht dort als „A secret spot“, bis man ihn findet.
Belohnungen: 150 (Orbit, Hafen, offen), 400 (Nebel, Asteroiden), 500 (Lost Moon), 1.000 (Kometen, Glimmer), 2.000 (Aurora, Tiefe), 8.000 und +5 % Glück für alles.
Vastara zählt wie alle Mythischen nicht mit.

## 11. Zahlen aus der Simulation
`python3 tools/space_pacing.py --runs 80 --hours 200`. Land und All laufen durch dieselbe Schleife. Schwankung rund ±3 %.

**Stardust pro Minute** (Fangen plus Splitter nebenbei, ohne Buch, Geschenke, Aufgaben):

| Stand | Land | All | Verhältnis |
|---|---|---|---|
| Start | 242 | 261 | 1,08 |
| Rakete 1 | 318 | 319 | 1,00 |
| Rakete 2 | 414 | 420 | 1,01 |
| Rakete 3 | 563 | 574 | 1,02 |
| alles auf Maximum | 800 | 771 | 0,96 |

Größter Abstand 8 %, Ziel waren höchstens 15 %. Zonen derselben Stufe liegen dicht beieinander (zum Beispiel Kometen 413, Glimmer 430, Lost Moon 405).

**Spielzeit bis ...** (Median, nach Anteil der Zeit im All):

| | 0 % | 30 % | 50 % | 100 % |
|---|---|---|---|---|
| erster Flug | | 5:39 | 5:33 | 5:38 |
| Rakete 1: Nebel, Asteroiden | 13:37 | 14:27 | 13:14 | 13:55 |
| Rakete 2: Kometen, Glimmer | 50 min | 51 min | 54 min | 58 min |
| Rakete 3: Aurora, Tiefe | 1:50 h | 1:52 h | 1:57 h | 2:06 h |
| 10 Weltraum-Arten | | 1:01 h | 36 min | 20 min |
| alle 19 Weltraum-Arten | | 4:55 h | 2:53 h | 2:15 h |
| Vastara (nebenbei) | | 61 h | 37 h | 24 h |
| alle Werkzeuge am Maximum | 11:30 h | 11:05 h | 11:24 h | 12:04 h |

- Der Weg durch die Raketen dauert mit und ohne All fast gleich lang. Die Ziele aus `KONZEPT.md` 7 bleiben erfüllt.
- **Vastara gezielt:** Der Comet Pass kommt zweimal je Stunde. Mit Werkzeug der Stufe 3 ist die Chance 0,15 % je Fang (1 zu 650), mit allem Glück 0,21 %.
- Nicht simuliert: Wal, Fotos, Wurmlöcher, Station-Aufträge, Sichtungen und versteckte Stellen am Boden.

## 12. Was nie passieren darf
1. **Kein Kampf.** Keine Waffen, keine Gegner, keine Schäden, keine Lebensbalken. Auch nicht als Scherz.
2. **Kein Absturz.** Alles federt weich ab: Planeten, Brocken, Station, andere Schiffe. Die Rakete kann nicht kaputtgehen.
3. **Kein Treibstoff.** Keine Anzeige, die leer wird. Schub füllt sich immer von selbst.
4. **Niemand verirrt sich.** Der Knopf „Fly home“ ist im All immer sichtbar. Er fliegt mit Autopilot zum letzten Landeplatz und landet. Dazu ein warmer Heimstrahl über Pompom
   und Pfeile am Bildrand zu Heimat und Station. „Oben“ bleibt immer oben: Das Schiff kann sich nicht überschlagen, die Kamera rollt nicht.
5. **Niemand strandet.** Wer aussteigt, landet auf der Station oder wieder im Schiff. Wer im All das Spiel verlässt, startet am letzten Landeplatz. Der Rucksack bleibt.
6. **Kein Verlust durch andere.** Kein Rammen, kein Wegschnappen, keine Rangliste, die jemanden bloßstellt.
7. **Keine Robux** für Glück, Tempo, Reichweite oder Zeit.
8. **Kein Muss.** Keine Aufgabe von Pip verlangt das All, solange jemand noch nie geflogen ist.
9. **Keine Schreckmomente.** Die Tiefe ist still und groß, nie bedrohlich.

## 13. Handy, Leistung, Zugänglichkeit
- Ein Daumen lenkt links, einer tippt rechts. Tempo hält sich selbst. Nur drei Knöpfe: Lure, Schub, Fly home. Links und rechts tauschbar wie bisher.
- „Calm“ schaltet Kamerafahrten, Streifen und Schweif-Funken ab. Die Gezeit erkennt man dann an Uhr und Farbe.
- Schwärme, Luma und Komet sind nur im Client sichtbar und kommen aus der gemeinsamen Uhr. Kein laufender Netzverkehr.
- Vorschlag für das Budget: höchstens 200.000 sichtbare Dreiecke im offenen All, 400.000 an der Station. Wilde Aliens im All höchstens 14 zugleich. **Ungemessen.**

## 14. Reihenfolge zum Bauen
1. Daten einbauen, Tests grün. 2. Fliegen, landen, „Fly home“. 3. Fangen im offenen All und im Orbit. 4. Hafen mit Kiosk. 5. Schwärme und Gezeiten.
6. Restliche Zonen mit Bojen, Splittern, Kapseln. 7. Luma und Komet. 8. Rennen, Fotos, Wurmlöcher, Lost Moon.
Nach Schritt 4 ist das All schon spielbar und kann Jacob gezeigt werden.
