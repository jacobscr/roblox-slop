# Welten: Farben, Gestein, Pflanzen, Bauten, Licht und Namen

Stand 31.12.2026. Gilt zusammen mit [STIL.md](../STIL.md) (Fassung 2) und [kreaturen.md](kreaturen.md). Lage, Höhen und IDs aus den Bauplänen `docs/welt/*_fassung3.md` bleiben gleich.
**Nichts davon ist gebaut oder in Studio angesehen.** Alle Farben, Mengen und Lichtwerte sind Startwerte für die Stilprobe. Jacob hat den neuen Stil noch nicht an Bildern bestätigt.

So liest man die Namenslisten: Der neue Name ersetzt nur, was der Spieler liest. „Neue Form“ passt in denselben Platz wie das alte Modell. Angaben in Klammern sind (x, y, z) oder (x, z) aus dem jeweiligen Bauplan.

## 1. Regeln für alle Orte

### Farbe
- **70 / 20 / 10:** Naturtöne, Eigenfarbe des Orts, Akzent. Die Anteile gelten für das Bild, nicht für die Zahl der Farben.
- **Drei Helligkeiten je Bild:** dunkler Vordergrund, mittlere Spielfläche, blasse Ferne. Im Graubild prüfen.
- **Gold `#FFC83D` heißt weiter nur „kannst du benutzen“.** Es ist heller und satter als jeder Fels und kommt als schmaler Rand oder Griff vor, nie als Fläche. So stört es sich nicht mit dem Bernsteinfels der Wiese.
- Die Hex-Werte sind Mitteltöne. Jedes Modell bekommt dazu eine dunklere Stufe unten und eine hellere an den Kanten (etwa −15 und +10 in der Helligkeit).

- **Tiere gegen Boden:** Die Körperfarben aus `kreaturen.md` sind rechnerisch gegen die großen Flächen hier geprüft. Diese Arten sind absichtlich getarnt und fallen nur durch Signalton, Augen und Schatten auf: Sandoo, Fennip und Razkorn (Dünen), Chimbo, Opalou, Lumello und Starloom (Hollow), Chillop, Hushoo und Polaroo (Frost Lake), Crumbit (All). Fangstellen dieser Arten brauchen darum einen ruhigen Boden in anderer Helligkeit.

### Gestein
- Fels hat an jedem Ort **eine** Entstehung, und man sieht sie: Schichten, Säulen, Platten oder Falten. Nie Kartoffeln.
- Aufbau jeder Wand von unten nach oben: Geröllfuß, Hauptwand mit Rissen, vorspringendes Band, bewachsene oder verwitterte Kante.
- Terrain gibt die Masse, Modelle geben die Kante. Vor jeder wichtigen Klippe stehen Wandmodelle, weil Terrain nur 4 Studs fein ist.

### Pflanzen
- Jede Pflanze hat einen Grund für ihren Platz: Wasser, Schatten, Wind, Wärme oder nackter Fels.
- Je Familie vier Alter: Keimling, jung, ausgewachsen, abgestorben. Totes Holz und trockene Halme gehören dazu.
- Wuchsrichtung: zum Licht, vom Wind weg. In einer Gruppe neigen sich alle ähnlich, aber nie gleich.
- Mischung je Gruppe: 1 große, 3 mittlere, 7 kleine, daneben eine freie Stelle.

### Bauten
Zwei Handschriften, die man sofort trennt:

| | **Forscher** (Außenposten) | **Bewohner** |
|---|---|---|
| Woher | von der Station hergebracht, zerlegbar | aus dem, was am Ort wächst oder liegt |
| Form | Rahmen, Platten, Zylinder mit Rippen, auf Stelzen | gebogen, geflochten, in Fels oder Stamm gebaut |
| Material | mattes Metall, Zeltstoff, Kabel, Glas | örtliches Holz, Stein, Faser, Schale |
| Farbe | Knochenweiß `#D6CFC0`, Dunkelgrau `#4A5058`, Warnorange `#D9692F` | Ortsfarben |
| Spuren | Rost an Schrauben, verblasste Nummern, Flicken | glatt gegriffene Kanten, Seilabrieb, Ruß |

- Jeder Bau beantwortet: Wer nutzt ihn, was passiert darin, womit wird er beleuchtet, wo kommt der Strom her?
- **Kiosk und Pip-Bots** sind Forschertechnik: Kiste auf Beinen, Klappe, Lampe, Antenne. Kein Gesicht auf dem Gehäuse, ein einzelnes Linsenauge genügt.
- **Bewohner** (Figuren) tragen Werkzeug und Gurte, keine Verkleidung. Aus der Teekatze wird eine Art mit Wasserkanister, aus dem Roboter mit Tropenhelm ein Roboter mit Staubsieb. Ihre Namen dürfen bleiben.
- Keine Gesichter, Herzen, Sterne, Schleifen, Bonbonstreifen, Teetassen oder Kekse als Bauform.

### Licht
- **Haze und Glare bleiben 0.** Haze malt über unseren gemalten Himmel einen grauen Balken (`WORKFLOW-LEHREN.md`). Laut [Roblox-Doku](https://create.roblox.com/docs/reference/engine/classes/Atmosphere) wirkt `Decay` nur mit Haze und Glare über 0. Der Wert steht unten also nur der Vollständigkeit halber.
- **`StartDistance` neu nutzen:** Der Dunst beginnt erst in dieser Entfernung. So bleibt der Vordergrund klar und die Ferne wird blau.
- **Dämmerung ist neu.** Der Code kennt heute nur Tag, Nacht und Wetter. Vorschlag: die letzten 120 Sekunden des Tages. Dazu gehört dieselbe Zeit, in der in den Dünen die Mirage Isle erscheint. Ohne Umbau lässt man die Spalte weg.
- **Fest für alle Orte:** `LightingStyle` Realistic, `ShadowSoftness` 0,4, `EnvironmentDiffuseScale` 0,6, `EnvironmentSpecularScale` 0,3. Die beiden letzten entsprechen dem heutigen Code.
- **Bloom** ist schwach. Leuchten entsteht durch dunkle Umgebung, nicht durch Schein.
- **Neue Himmelsbilder nötig:** Die jetzigen Bilder sind in den alten Farben gemalt. Je Ort Tag, Dämmerung, Nacht, je sechs Seiten. Für das Hochladen gilt die Regel in `CLAUDE.md`.
- **Prüfung:** dieselben drei Kameras je Ort bei allen Zuständen, einmal mit niedrigster Grafikstufe. Der Boden muss nachts mindestens 25 % hell im Bild sein.

## 2. Bubble Meadow (`pompom_meadow`)

**Leitbild:** Sattes, feuchtes Hochland über einem Wolkenmeer. Alte Wälder, Grasterrassen, ein Kratersee, warmer Fels. In der Dämmerung steigen türkise Sporen auf.

### Palette
| Rolle | Farbe | Anteil | Wofür |
|---|---|---|---|
| Gras dunkel | `#3F6B3A` | 16 % | Senken, unter Bäumen |
| Gras mittel | `#5E8A45` | 20 % | offene Wiese |
| Grasspitzen | `#8FA858` | 8 % | Kuppen, Halme im Gegenlicht |
| Erde | `#5A4430` | 6 % | Wegränder, Böschungen, Wurzeln |
| Weg | `#8A6F4E` | 5 % | festgetretener Kies |
| Fels dunkel, mittel, hell | `#6E4F35` `#A67845` `#D0A56A` | 15 % | Klippen, Bögen, Inseln |
| **Eigenfarbe: Blaugrün** | `#2F6F68` `#2E7D74` | 16 % | Baumkronen, Farne, Schattenpflanzen |
| Wasser tief, flach | `#1F5A66` `#4FA3A0` | 6 % | See, Fluss, Becken |
| Schaum, Kalk | `#DDEBE3` | 2 % | Wasserfall, Ufersaum |
| **Akzent: Sporenlicht** | `#4FE0CF` | 3 % | Pilzlamellen, Sporen, Fangstellen |
| Akzent: Blüten | `#B5482F` `#E9E3CF` | 3 % | rostrote und cremeweiße Blüten in Flecken |

### Gestein
- **Entstehung:** Bernsteinfarbener Kalksandstein in waagerechten Bänken von 4 bis 9 Studs, dazwischen dünne, dunkle Lehmbänder.
- **Verwitterung:** Kanten rund gewaschen, darunter Hohlkehlen. Am Fuß Blöcke, die erkennbar aus der Wand darüber stammen. Nasser Fels an Wasserfällen ist dunkler und bemoost.
- **Schwebende Inseln:** dieselben Bänke, nach unten zerbrochen, Wurzeln hängen heraus. Keine glatten Kegel.
- **Terrain:** Sandstone für die Wände, Rock für die Bänder, LeafyGrass und Grass oben, Mud am Ufer.

### Pflanzenlogik
| Zone | Was wächst | Warum |
|---|---|---|
| Schlucht und Ufer | Schirmfarne, Schilfröhren bis 9 Studs, Moospolster | feucht, wenig Wind |
| Offene Terrassen | hüfthohes Gras, Sonnenhalme, Blütenflecken an Südhängen | Licht, tiefer Boden |
| Wald | Kronenbäume mit Brettwurzeln, 20 bis 104 Studs, darunter Farne und Pilze | alter Boden, Schatten |
| Berg und Kanten | Krüppelholz, Polsterpflanzen, Flechten | Wind, dünner Boden |
| Höhlen | Leuchtpilze, Sporenvorhänge | kein Licht |

- **Baumform:** verdrehter Stamm, drei bis fünf Hauptäste, die Krone aus Blattplatten in Etagen mit Lücken. Man sieht Himmel durch die Krone.
- **Pilze:** Hut unregelmäßig, Rand eingerissen, Lamellen leuchten nur an den Kanten. Große Pilze wachsen nur auf totem Holz und am Spore Mountain.
- **Blasen** kommen aus dem Boden: Gas steigt durch Quellen auf. Wo es keine Quelle gibt, gibt es keine Blasen.

### Außenposten
Basislager der Forscher und zugleich ältestes Dorf der Bewohner. Die Forscher bauten zuerst auf Stelzen über der Wiese, die Bewohner in und an den Bäumen. Dächer aus Schindeln großer Blätter, Stege aus gespaltenem Holz, Wasserleitungen aus Schilfrohr. Strom kommt vom Windrad im Süden, das Kabel sieht man auf Masten den Hang herunterlaufen.
Lampen: Messinglaternen `#FFB968` im Dorf, sonst Sporengläser in Türkis.

### Licht
| Wert | Tag | Dämmerung | Nacht | Bubble Rain |
|---|---|---|---|---|
| ClockTime | 15,6 | 17,6 | 0 (gemalt 15) | 15,6 |
| Ambient | `#5E6A70` | `#5A5560` | `#2E3A52` | `#5A6A72` |
| OutdoorAmbient | `#8C9A9E` | `#7E7680` | `#45577A` | `#839299` |
| Brightness | 2,6 | 1,9 | 0,55 | 1,7 |
| Exposure | 0 | 0,05 | 0,1 | 0 |
| Atmosphere Density, Offset | 0,28 / 0,2 | 0,32 / 0,2 | 0,3 / 0,1 | 0,36 / 0,15 |
| Atmosphere Color | `#B9CFD6` | `#D9B18E` | `#2C4560` | `#A9BEC4` |
| Atmosphere Decay | `#8FA6B0` | `#A07A78` | `#1E2F48` | `#8296A0` |
| StartDistance | 140 | 110 | 90 | 80 |
| Bloom Stärke, Größe, Schwelle | 0,15 / 20 / 2,0 | 0,25 / 22 / 1,8 | 0,35 / 20 / 1,5 | 0,15 / 20 / 1,9 |
| Kontrast, Sättigung | 0,08 / 0,02 | 0,09 / 0,04 | 0,06 / 0 | 0,05 / −0,03 |
| Tint | `#FFFAF0` | `#FFF0DE` | `#DDE9FF` | `#F2F8FA` |
| ColorShift Top, Bottom | `#FFE6C4` `#5C7468` | `#FFB878` `#4C5E6E` | `#8FB2E6` `#1F2A44` | `#E2ECEE` `#5C7078` |
| Sterne | 0 | 300 | 2500 | 0 |

Tag: flache Sonne, lange Schatten über die Terrassen. Nacht: Nur Dorflampen, Pilze und Sporen leuchten. Morgens liegt Nebel im Kratersee (lokale Nebelkarten, nicht mehr Dichte).

### Neue Namen
| Bisher | Neu | Wo | Neue Form im selben Platz |
|---|---|---|---|
| Pinwheel Fields (Viertel) | **Windward Terraces** | Süden | Graskämme und Trockenmauern statt Blumenreihen |
| Sugar Lake (Viertel) | **Crater Lake** | Osten | dunkler Kratersee mit Schilfgürtel |
| Pompom Forest (Viertel) | **The Greatwood** | Norden | alter, hoher Wald |
| Mushroom Hill (Viertel) | **Spore Mountain** | Westen | felsiger Berg mit Pilzbewuchs an der Wetterseite |
| Bubble Falls (Viertel) | **Springhead Falls** | Nordosten | Quellplateau mit Dampf |
| Great Dream Tree | **The Elder Tree** | (16, 7, −66) | uralter Baum, Stamm aus mehreren verwachsenen Strängen, ein Ast abgestützt |
| Bubble Clock Tower | **Signal Tower** | (−30, 0, −48) | Funkmast mit Plattform, Uhrwerk und Signalflaggen |
| Grand Pinwheel | **The Windworks** | (−60, 50, 256) | großes Windrad aus Holz und Segeltuch, Generator am Fuß |
| Tulip Maze | **The Reed Maze** | (110, −0.6, 208) | Irrgarten aus hohem, dichtem Schilf |
| Sunflower Towers | **Sunstalk Towers** | (182, 29, 226) | drei riesige, verholzte Halme mit schweren Samenständen |
| Sweetheart Arch | **The Sunken Arch** | (215, −28.5, 58) | eingebrochener Felsbogen, halb unter Wasser |
| Pompom Titan | **The Titan Tree** | (−106, 42.7, −262) | höchster Baum, Blitznarbe bis zum Boden |
| King Mushroom | **The High Cap** | (−220, 96, −18) | gewaltiger, schiefer Baumpilz mit Terrassen im Hut |
| Fairy Ring | **The Spore Ring** | (−174, 53, −76) | Ring aus verschieden alten Pilzen, ein Teil zerfallen |
| Bubble Geysers | **Spring Geysers** | (232, 95.6, −266) | Sinterkegel mit Mineralrändern |
| Rainbow Arch | **Mist Arch** | (205, 12.5, −194) | Felsbogen in der Gischt |
| CandyBridge | **Gorge Bridge** | Rundweg, Südosten | Fachwerkbrücke aus Holz und Stahlseil |
| Honey Cellar | **Resin Cellar** | Höhle in den Terrassen | Wände voll erstarrtem Harz |
| Bubble Isles | **Spring Isles** | über dem Quellplateau | Felsinseln mit tropfenden Wurzeln |
| Bubble Pond (`meadow_pond`) | **Still Pond** | Fangstelle | klarer Teich mit Gasperlen |
| Pinwheel Field (`meadow_pinwheel`) | **Windward Field** | Fangstelle | Graskuppe mit Windmessern |
| Bubble Grotto (`meadow_grotto`) | **Waterfall Grotto** | versteckte Fangstelle | nasse Höhle hinter dem Fall |

**Bleiben:** Rocket Port, Market Street, Canal Water Wheels, Spire Lighthouse, Stilt Boardwalk, Blue Well, Blue Grotto, Canopy Village, Hollow Stump, Rope Bridge Crossing, Spore Crystal Gate, Spore Isles, Three-Step Falls, Little Falls, Root Cellar, Crown Nest, Petal Isles, Pearl Isle, Pearl Bridge, Ribbon River, Flower Patch, Mushroom Ring.
Beim Spire Lighthouse fällt die Bonbonspirale weg: Steinsockel, Holzaufbau, Rutsche als Laderinne. Aus den Scarecrow Friends und Heckentieren werden Vermessungspfähle und Steinmännchen ohne Gesicht.

## 3. Pink Dunes (`pompom_dunes`)

**Leitbild:** Rosenquarzwüste am späten Nachmittag. Sand in Lachs und Ocker, daraus ragt schwarzer Basalt. Wasser gibt es an drei Stellen, und nur dort ist es grün.

### Palette
| Rolle | Farbe | Anteil | Wofür |
|---|---|---|---|
| **Eigenfarbe: Rosenquarzsand** | `#E0A98A` `#C98563` | 34 % | Dünen, Hell- und Schattenseite |
| Sand tief | `#A8654C` | 8 % | Mulden, feuchter Sand |
| Ocker | `#D2A05C` | 10 % | Flugsand, Wege, Lehmbauten |
| Basalt | `#3A3234` `#57494A` | 17 % | Türme, Schluchtsohle, Geröll |
| Schichtbänder | `#E8CFAE` `#9A4A35` `#8A5A63` | 14 % | Schluchtwände: Creme, Rost, gedämpftes Malve |
| Salz | `#EDE3D6` | 4 % | Mirror Flats |
| Pflanzen | `#7A8A5C` `#4C5E42` | 5 % | nur an Wasser und im Sentinel Woods |
| Trockengras | `#C9A765` | 3 % | Dünenfuß |
| Wasser tief, flach | `#2F7C80` `#6FB5AC` | 2 % | Oase, Bach, See |
| **Akzent** | `#56C9BD` `#D8452F` | 3 % | türkise Glut im Fels, rote Kaktusblüte, Segel |

Achtung: Lachs darf nicht in Rosa kippen. Sand immer gelber als der Himmel malen und in jedem Bild etwas Basalt zeigen.

### Gestein
- **Entstehung:** Zwei Gesteine. Weicher, gebänderter Sandstein, vom Wind geschliffen. Darin alte Basaltgänge, die stehen bleiben, wenn der Sandstein verschwindet.
- **Verwitterung:** Der Wind schneidet unten mehr als oben, darum haben Türme schmale Füße. Basalt bricht sechseckig, Bruchstücke liegen als Säulenteile im Sand.
- **Sand:** Rippen quer zum Wind, scharfer Kamm, steile Seite im Osten von Big Sister. Kein glatter Hügel.
- **Quarz** kommt in Adern und Drusen vor, milchig rosé `#D9A79C` mit klaren Spitzen. Kein Zuckerkristall.
- **Terrain:** Sand, Sandstone, Basalt, Salt.

### Pflanzenlogik
| Zone | Was wächst | Warum |
|---|---|---|
| Oase und Bach | Fächerpalmen 18 bis 30 Studs, Schilf, Seegras | Grundwasser |
| Sentinel Woods | Säulenpflanzen bis 88 Studs, Kugeln, Scheiben, Blüten nach Westen | Nebel aus dem Wolkenmeer |
| Dünenfuß | Trockengras in Büscheln, Kriechwurzeln, die Sand festhalten | wenig Wind |
| Schluchtsohle | Farne, Hängepflanzen nur an nassen Rissen | Schatten, Bach |
| Kämme und Salzfläche | nichts | Wind, Salz |

- **Säulenpflanzen** haben Rippen, verholzten Fuß, abgeworfene Arme am Boden. Stacheln sitzen in Reihen auf den Rippen.
- Zwei von drei Büscheln sind trocken. Frisches Grün heißt: Hier ist Wasser.

### Außenposten
Handelsposten einer Karawane. Lehm- und Steinhäuser stehen im Windschatten des Basalts, dazwischen Segel aus gewebtem Stoff in Rost `#9A4A35` und Creme. Masten sind abgespannt, unten liegen Sandsäcke. Forscher haben Bohrkernkisten, Solarplatten und Staubfilter. Türen liegen auf der Ostseite, weil der Wind aus Westen kommt.
Lampen: durchbrochene Tonlaternen `#FFAE5E`, in der Schlucht türkis leuchtende Mineralien.

### Licht
| Wert | Tag | Dämmerung | Nacht | Bubble Rain |
|---|---|---|---|---|
| ClockTime | 15,2 | 17,7 | 0 (gemalt 15) | 15,2 |
| Ambient | `#6E5F5C` | `#6A4E50` | `#2E2C44` | `#6A6160` |
| OutdoorAmbient | `#A08C82` | `#8E6A62` | `#4A4866` | `#948880` |
| Brightness | 2,9 | 2,1 | 0,6 | 1,8 |
| Exposure | 0 | 0,05 | 0,1 | 0 |
| Atmosphere Density, Offset | 0,26 / 0,2 | 0,3 / 0,2 | 0,28 / 0,1 | 0,34 / 0,15 |
| Atmosphere Color | `#E6C6AC` | `#E0946A` | `#3A3A5C` | `#CDB6A6` |
| Atmosphere Decay | `#B98C78` | `#8A4E50` | `#26243E` | `#9A8078` |
| StartDistance | 160 | 120 | 100 | 90 |
| Bloom Stärke, Größe, Schwelle | 0,15 / 20 / 2,1 | 0,25 / 22 / 1,8 | 0,3 / 20 / 1,5 | 0,15 / 20 / 1,9 |
| Kontrast, Sättigung | 0,08 / 0 | 0,1 / 0,03 | 0,06 / 0 | 0,05 / −0,04 |
| Tint | `#FFF6EA` | `#FFEAD8` | `#E4E6FF` | `#F8F4F0` |
| ColorShift Top, Bottom | `#FFE2BE` `#7A5648` | `#FFA868` `#5A4058` | `#9FB0E0` `#2A2238` | `#F0E4DA` `#6E5C58` |
| Sterne | 0 | 500 | 3000 | 0 |

In der Schlucht hilft tagsüber ein kühles Zonenlicht (Ambient `#4E5A66`), sonst wird sie braun und flach. Nachts glühen Rippen im Sand kurz türkis, wo jemand läuft.

### Neue Namen
| Bisher | Neu | Wo | Neue Form im selben Platz |
|---|---|---|---|
| Rock Candy City (Viertel) | **Quartz Town** | (190, −190) | Häuser in Sandsteinstufen, Quarzadern als Fensterbänder |
| Big Sister Dune (Viertel) | **The Great Dune** | (−90, −190) | Sicheldüne mit scharfem Kamm |
| Huggy Cactus Woods (Viertel) | **Sentinel Woods** | (−220, 95) | Wald aus Säulenpflanzen |
| Rock Candy Crown | **The Rose Spires** | (182, 84, −198) | sieben Quarznadeln aus einem Basaltsockel, zwei abgebrochen |
| Grandpa Noodle | **The Longneck** | (208, 12, 140) | echtes Fossil: Halswirbel, Rippen, schmaler Schädel, halb im Fels |
| Big Hugs | **The Old Sentinel** | (−232, 27, 52) | uralte Säulenpflanze, zwei ungleiche Arme, ausgehöhlt und bewohnt |
| Tilted Teapot | **The Fallen Hull** | (235, 2, 218) | bauchiger Rumpf eines alten Forschungsschiffs, 14° gekippt. Aus der Tülle wird das Abgasrohr, aus dem Henkel ein gebrochener Ringträger, der Kessel dampft noch |
| Lollipop Oasis | **Fan Palm Oasis** | (−6, 8) | Fächerpalmen um ein Kraterbecken |
| Syrup Falls | **Amber Falls** | (180, −116) | eisenhaltiges Wasser färbt den Fels bernsteinbraun, das Wasser bleibt klar |
| Gumdrop Terraces | **Dome Terraces** | (268, −236) | halbrunde Sinterkuppeln, hohl, federn als gespannte Haut alter Gasblasen |
| Candy Stripe Narrows | **The Narrows** | (214, 24) | enge, gebänderte Klamm |
| Hoodoo Sweets | **Hoodoo Field** | (82, 38) | Felstürme mit harten Basaltkappen |
| Cactus Lofts | **Sentinel Lofts** | (−206, 34) | drei ausgehöhlte Säulenpflanzen mit Stegen |
| Music Box | **The Turntable** | (60, 262) | eingesunkene Antennenschüssel, die sich noch dreht |
| Jelly Arches | **Agate Arches** | (−24, 206) | Bögen mit Achatbändern |
| Sugar Pier | **Salt Pier** | (116, 190) | Steg der Salzsammler mit Segelwagen |
| Huggy Ring (`dunes_cactus`) | **Thorn Ring** | (−192, 22, 72) | Lichtung zwischen Kugelpflanzen |
| Sugar Geode (`dunes_geode`) | **Hidden Geode** | (185, 32, −172) | Quarzdruse mit flachem Wasser |
| Tea Room (`dunes_teapot`) | **Engine Room** | (235, −26, 218) | Maschinenraum unter dem Rumpf, noch warm |
| Hug Hat | **Sentinel Crown** | (−232, 112, 52) | Nest zwischen großen Blüten |
| Noodle Belly | **Rib Hammock** | (178, −20, 98) | Hängematte zwischen den Rippen |
| Gumdrop Attic | **Dome Hollow** | (270, −262) | Hohlraum unter der größten Kuppel |
| Behind Syrup | **Behind the Falls** | (196, −122) | nasse Nische |
| Music Drawer | **Dish Pit** | (60, −22, 270) | Wartungsschacht der Antenne |
| Cocoa Isle | **Palm Isle** | (−140, 66, 14) | Felsinsel mit einer Palme |
| Sprinkle Isle | **Scree Isle** | (212, 72, 20) | Insel aus losem Geröll |
| Caramel Gate, Caramel Span | **Ochre Gate, Ochre Span** | (−148, 62) und (131, −36) bis (189, −60) | Sandsteinbogen und Naturbrücke |
| Heart Window | **Split Window** | (170, −20) | schräger Felsdurchbruch |
| Pretzel Arch, Donut Arch | **Twin Arch, Round Arch** | (−34, 220) und (8, 238) | Doppelbogen und runder Durchbruch |
| Sugar Door | **Quartz Door** | (110, −150) | Spalt mit Quarzadern |
| Noodle Ribs, Noodle Spine | **The Ribs, The Spine** | (155, 118) und (186, 124) bis (124, 111) | Rippenbögen und Wirbelbrücke des Fossils |

**Wege und Verkehr:** Sugar Loop heißt Dune Loop, Candy Stair heißt Quartz Stair, Sugar Train heißt Dune Train (Zugmaschine auf breiten Rädern, drei offene Pritschen). Syrup Chute heißt Red Chute, Spout Slide heißt Vent Slide, Candy Line, Tea Line und Hat Line heißen Canyon Line, Hull Line und Sentinel Line, Cactus Tumble heißt Gulch Run. Aus den Puffhumps werden Lasttiere aus der Familie von Palmoo („Dune Haulers“), aus dem Teetassenballon ein Messballon. Die Halte der Bahn folgen den neuen Viertelnamen.
**Bleiben:** Drift Village, Ribbon Canyon, Mirror Flats, The Wind Ring, Dune Organ, Kiosk Bazaar, Kite Workshop, Crystal Stairs, Surf Shack, Hum Stage, Summit Sail, Dig Site, Prickle Gulch, Nopal Terraces, Oasis, Wind Rocks, Singing Bowl, Echo Cave, Hum Hall, Root Cellar, Kite Isle, Ringlet Isle, Mirage Isle, High Line, Sunset Arch, Summit Keyhole.
Der Mirror Lake behält seinen Umriss aus dem Plan (Herzform). Beim Bau bitte mit Buchten und Salzzungen brechen, damit er von oben wie ein natürlicher See aussieht.

## 4. Crystal Hollow (`glimmer_hollow`)

**Leitbild:** Das Innere einer aufgebrochenen Riesendruse. Dunkler Schiefer, darüber nur Sterne. Alles Licht kommt aus Kristallen, Wasser und Tieren.

### Palette
| Rolle | Farbe | Anteil | Wofür |
|---|---|---|---|
| Schiefer dunkel, mittel | `#23283A` `#343B52` | 38 % | Wände, Boden, Höhlen |
| Schieferkanten | `#505A73` | 14 % | Bruchkanten, Simse |
| Weg | `#6B7288` | 6 % | glatt gelaufene Platten, hellster Boden |
| Moos und Flechten | `#2C5A56` | 10 % | feuchte Stellen |
| Wasser tief, flach | `#123B4F` `#2A7F94` | 7 % | Cenote, Fluss, Becken |
| **Eigenfarbe: Violett** | `#5B3F96` `#3E3568` | 11 % | alte, große Kristalle, matt |
| Cyan matt | `#3E7FA0` | 6 % | junge Kristalle |
| **Akzent: Leuchtkerne** | `#62E6F5` `#A978FF` | 7 % | Adern, Spitzen, Lampen |
| Fremdlicht | `#FFB765` | 1 % | nur Kochstelle und Kiosk im Camp |

**Kein Rosa mehr als Hauptlicht.** Je Bild höchstens zwei Leuchtfarben. Große Kristalle sind matt und dunkel, nur Kern, Ader oder Spitze leuchtet.

### Gestein
- **Entstehung:** Schiefer in schrägen Platten, alle um etwa 20° in dieselbe Richtung gekippt. Die Hohlräume hat heißes Wasser ausgelaugt, danach wuchsen Kristalle nach innen.
- **Verwitterung:** Platten brechen in Stufen und liegen als scharfkantige Scherben am Fuß. An nassen Wänden Sinterfahnen.
- **Kristalle** wachsen in Gruppen aus einem gemeinsamen Punkt, eine Hauptspitze, viele kleine, manche abgebrochen. Sechs Seiten, unterschiedlich breit. Sie stehen senkrecht zur Wand, nicht zum Boden.
- **Terrain:** Slate und Basalt, Rock an Kanten, Mud am Fluss.

### Pflanzenlogik
| Zone | Was wächst | Warum |
|---|---|---|
| Höhlen | Pilzwälder bis 18 Studs, Lamellen türkis, Sporenvorhänge | feucht, warm |
| An Kristallen | Glasfarne und Flechten, immer auf der hellen Seite | sie leben vom Kristalllicht |
| Quellen und Becken | Moospolster, Algenmatten, Sinterränder | warmes Wasser |
| Hochflächen | Kristallbäume mit wenigen, waagerechten Ästen, Moos | Sternenlicht, Wind |
| Schlucht | Hängeranken von den Simsen | Aufwind trägt Sporen |

- Pflanzen sind dunkel. Es leuchten nur Spitzen, Adern oder Sporen.
- Wo ein Kristall erloschen ist, sind auch die Farne darum tot. Das erzählt den Ort ohne Text.

### Außenposten
Bergwerks- und Messlager. Zelte aus schwerem Stoff auf Plattformen, weil der Boden schräg ist. Stahltreppen, Flaschenzüge, Loren, Kabel zu Messgeräten an den Kristallen. Die Bewohner spalten Schiefer zu Schindeln und setzen Türen in natürliche Nischen. Alles steht auf Dämpfern aus Filz, denn Erschütterung bringt die Kristalle zum Klingen.
Lampen: Kristallsplitter in Drahtkörben, Cyan. Warm ist nur die Kochstelle.

### Licht
| Wert | Tag (helle Phase) | Dämmerung | Nacht (tiefe Phase) | Aurora |
|---|---|---|---|---|
| ClockTime | 0 (gemalt 15) | 0 (gemalt 15) | 0 (gemalt 15) | 0 (gemalt 15) |
| Ambient | `#3E4560` | `#363A56` | `#2A2F48` | `#30465A` |
| OutdoorAmbient | `#5A6484` | `#4C5276` | `#3E4668` | `#46677A` |
| Brightness | 0,9 | 0,65 | 0,45 | 0,7 |
| Exposure | 0,15 | 0,2 | 0,25 | 0,2 |
| Atmosphere Density, Offset | 0,28 / 0,1 | 0,29 / 0,1 | 0,3 / 0,1 | 0,28 / 0,1 |
| Atmosphere Color | `#3A4A6E` | `#3A3A6A` | `#2A2F5A` | `#2E5A66` |
| Atmosphere Decay | `#262F4E` | `#28264E` | `#1C1F42` | `#22424E` |
| StartDistance | 70 | 65 | 60 | 70 |
| Bloom Stärke, Größe, Schwelle | 0,35 / 22 / 1,3 | 0,4 / 22 / 1,25 | 0,4 / 24 / 1,2 | 0,4 / 24 / 1,2 |
| Kontrast, Sättigung | 0,1 / 0,05 | 0,09 / 0,05 | 0,08 / 0,05 | 0,08 / 0,08 |
| Tint | `#EAF0FF` | `#E8E8FF` | `#E2E6FF` | `#E4FAF4` |
| ColorShift Top, Bottom | `#A9C4F2` `#1E2238` | `#9A9EE8` `#1E1C38` | `#7F92DC` `#161830` | `#8EE6CC` `#1A2A38` |
| Sterne, Polarlicht | 3000 / 0 | 4000 / 0 | 5000 / 0,15 | 5000 / 0,8 |

Es gibt hier nie Sonne. Tag heißt: Die Kristalle leuchten stärker, der Boden ist klar lesbar. In der Dämmerung wechselt das Licht von Cyan nach Violett, vom Pulse Spire nach außen.

### Neue Namen
| Bisher | Neu | Wo | Neue Form im selben Platz |
|---|---|---|---|
| The Star Heart | **The Pulse Spire** | (−8, 4, −64) | 158 Studs hoher, matter Riesenkristall mit Rissen. Alle 3 Sekunden steigt ein Lichtstoß durch die Ader. Kein rosa Kern |
| The Star Organ | **The Basalt Organ** | (44, 66, 240) | Bündel sechseckiger Säulen, neun davon hohl, der Wind spielt |
| Heart Bridge (`heart_bridge`) | **Spire Bridge** | (−150, 56, −18) bis (−43, 60, −62) | Hängebrücke mit Stahlseilen |
| Heart Shards (`heart_shards`) | **Spire Shards** | (−8, 98, −64) | neun schwebende Splitter, verschieden groß |
| Rainbow Mirrors (`rainbow_mirrors`) | **Prism Array** | (212, 43, −118) | vier Messprismen auf Drehsockeln |
| Spore Bath (`spore_bath`) | **Spore Pool** | (−222, −6, 36) | flacher Leuchtsee im Pilzwald |
| Chandelier Ring (`chandelier_ring`) | **Crystal Canopy** | (164, 12, 50) | Felskranz mit neun hängenden Kristallgruppen, natürlich gewachsen |
| Petal Bed (`petal_bed`) | **Bloom Cup** | (164, 70, 50) | Mulde zwischen den Kristallplatten |
| Bath Rock (`bath_rock`) | **Basin Rock** | (206, 62, 8) | schwebender Fels mit Sinterbecken |
| Nap Rock (`nap_rock`) | **Lookout Rock** | (66, 40, −24) | schwebender Fels mit Messstange |
| Wishing Well (`wishing_well`) | **Drop Well** | (−190, −46) | Tropfschacht zum Fluss |
| Worm Library (`worm_library`) | **Thread Archive** | (−44, 12, 250) | Nische voller Leuchtfäden mit Notizen der Forscher |

**Formen ändern, Namen bleiben:**
- **Old Lumen** (−192, −4, −20): alter Laternenpilz mit rissigem Hut. Die Lamellen leuchten türkis statt warm.
- **Prism Cathedral** (172, 64, −184): sieben natürlich verwachsene Säulen, der Wendelweg ist ein Forschersteg.
- **The Everbloom** (164, −33, 50): Rosette aus dünnen Gipsplatten wie eine Sandrose, keine Blütenblätter. Sie öffnet sich nicht, der Dampf kommt aus der Mitte.
- **The Great Chime** (−193, −193): riesiger, hängender Tropfkristall am Felsbogen, der beim Anschlagen klingt. Keine gegossene Glocke.
- **Hollow Camp, Lantern Caverns, Prism Ridge, Mirror Springs, Echo Gorge, Starfall Terrace,** The Halo, Moonwell, Moonfall, Moon Gate, Crystal Garden, Glow Cave, Prism Steps, Secret Geode, Star Perch, Gem Mine und Echo Brook können so bleiben.

Der Edelsteinzug wird ein Erzzug mit offenen Loren (**Ore Train**), die Boote sind halbe Drusenschalen. Laternenquallen bleiben als Tiere, ohne Gesicht.

## 5. Frost Lake (`glimmer_lake`)

**Leitbild:** Ein stiller, gefrorener Fjord. Blauweiß und Stahlblau, große Weite, darin wenige warme Lichter. Im Südwesten Dampf und heiße Quellen, über allem das Polarlicht.

### Palette
| Rolle | Farbe | Anteil | Wofür |
|---|---|---|---|
| Schnee | `#E6EEF2` | 22 % | Flächen in der Sonne, hellster Ton |
| Schneeschatten | `#A9BDCC` | 14 % | Rückseiten, Mulden |
| Eis hell, mittel | `#CFE3EA` `#8FB8C9` | 13 % | Seefläche, Presseis |
| **Eigenfarbe: Stahl- und Gletscherblau** | `#3F7690` `#2C6FA3` | 18 % | tiefes Eis, Spalten, Gletscher |
| Fels | `#47525E` `#6B7784` | 14 % | Fjordwände, Geröll |
| Nadelholz | `#2F4A45` `#47655A` | 9 % | Wald, fast schwarz gegen Schnee |
| Holz | `#6B4A35` | 3 % | Stege, Schiff, Hütten |
| Sinter | `#D9C8A8` | 2 % | heiße Quellen |
| Kupfer | `#B0683E` | 1 % | Rohre und Kessel |
| **Akzent: Laternen** | `#FFB35C` | 2 % | Dorf, Wege, Fenster |
| Akzent: Polarlicht | `#5ADB9E` `#7E5AC8` | 2 % | Himmel, Reflexe |

Weiß auf Weiß vermeiden: In jedem Bild steht dunkler Fels oder Nadelholz neben dem Schnee.

### Gestein und Eis
- **Fels:** Gneis mit gefalteten, hellen Bändern, vom Gletscher geschliffen. Oben rund, an Bruchstellen kantig. Lange Kratzer in Fließrichtung.
- **Gletscher:** Schichten, oben körnig weiß, in der Tiefe blau. Spalten quer zum Hang, vorn brechen Türme ab. Eingeschlossene Steine.
- **See-Eis:** Risse, eingefrorene Gasblasen, dunkle klare Stellen, weiße Druckränder. Deckend, wie im Plan.
- **Heiße Quellen:** Sinterterrassen in Creme, an den Rändern Rost und Grün von Algen.
- **Terrain:** Glacier, Snow, Ice, Slate, Rock. Am Kai Kies.

### Pflanzenlogik
| Zone | Was wächst | Warum |
|---|---|---|
| Windgeschützte Hänge | Schneetannen 6 bis 34 Studs, Äste hängen unter der Last | Schutz, Boden |
| Waldrand | tote, silberne Stämme, Jungtannen, die aus dem Schnee schauen | Lawinen |
| Heiße Quellen | Moos, Farne, einziges frisches Grün `#6E8C4F` | Wärme |
| Fels | Flechten in Rost und Grau | sonst hält nichts |
| Unter dem Eis | Eisalgen, langsame Leuchtkorallen | Licht durch das Eis |
| Aurora Ridge | Klangbäume: blattlose Bäume mit Eismantel | Nebel friert an |

- Schnee liegt auf der Oberseite und in Windrichtung angeweht, nie als Mütze rundherum.

### Außenposten
Hafen- und Wetterstation. Dunkle Holzhäuser auf Steinsockeln, steile Dächer, Schneefänge, Seile zwischen den Häusern für Sturmtage. Kupferrohre bringen heißes Wasser von den Quellen, darüber schmilzt der Schnee und man sieht die Leitung als dunkle Linie. Forscher haben Bohrturm, Ballonhalle und rote Fähnchen auf dem Eis.
Lampen: Sturmlaternen und kleine Fenster in `#FFB35C`. Sie sind die einzige warme Farbe und stehen immer dort, wo man Schutz findet.

### Licht
| Wert | Tag | Dämmerung | Nacht | Polarlicht |
|---|---|---|---|---|
| ClockTime | 16,2 | 17,8 | 0 (gemalt 15) | 0 (gemalt 15) |
| Ambient | `#66788C` | `#56607C` | `#2F3F5C` | `#2F4E5E` |
| OutdoorAmbient | `#96AABC` | `#7A86A6` | `#4A6288` | `#4C7A86` |
| Brightness | 2,3 | 1,6 | 0,7 | 0,8 |
| Exposure | 0 | 0,05 | 0,1 | 0,1 |
| Atmosphere Density, Offset | 0,3 / 0,15 | 0,31 / 0,15 | 0,3 / 0,1 | 0,28 / 0,1 |
| Atmosphere Color | `#C4D8E4` | `#A9A3BC` | `#35557A` | `#356E74` |
| Atmosphere Decay | `#92AEC4` | `#6E7698` | `#223A5A` | `#244E56` |
| StartDistance | 120 | 95 | 80 | 90 |
| Bloom Stärke, Größe, Schwelle | 0,12 / 20 / 2,3 | 0,25 / 22 / 1,9 | 0,35 / 22 / 1,5 | 0,4 / 24 / 1,4 |
| Kontrast, Sättigung | 0,07 / 0 | 0,08 / 0,02 | 0,06 / 0 | 0,06 / 0,06 |
| Tint | `#F4FAFF` | `#FFF2EA` | `#E0ECFF` | `#E6FAF4` |
| ColorShift Top, Bottom | `#FFF0DC` `#6C86A0` | `#FFC49A` `#3E5478` | `#8CB4E8` `#1E2E4C` | `#86E8C0` `#26304E` |
| Sterne, Polarlicht | 0 / 0 | 800 / 0,1 | 4000 / 0,35 | 4000 / 1 |

Neu gegenüber heute: Am Tag scheint eine tiefe, kalte Sonne ohne Polarlicht. So ist das Polarlicht ein Ereignis und kein Dauerzustand.

### Neue Namen
| Bisher | Neu | Wo | Neue Form im selben Platz |
|---|---|---|---|
| Cocoa Harbor (Viertel) | **Ember Harbor** | (−70, 150) | Holzhafen mit dampfenden Rohren |
| Snowglobe Slopes (Viertel) | **Dome Slopes** | (175, 200) | Abfahrten unter dem Gewächshaus |
| The Sleepy Comet | **The Fallen Comet** | (−16, 0, −62) | schwarzer, poröser Kern im Eis, zerborstene Schollen ringsum. Der Schweif ist ein 118 Studs hoher Bogen aus gefrorenem Gas. Kein Gesicht |
| The Tall Kettle | **The Boiler Tower** | (−206, 58, 228) | genieteter Kupferkessel auf Mauersockel. Aus dem Deckel wird das Überdruckventil, aus der Tülle das Hauptrohr, aus dem Henkel ein Laufsteg |
| Hush Mountain, Eulenform | **Hush Mountain** (Name bleibt) | (−202, −20) | Fjordmassiv mit zwei Gipfeln und zwei hängenden Gletschern statt Flügeln. Zwei ungleiche Höhlenfenster, aus denen nachts Licht fällt. Kein Schnabel, keine Augen |
| The Snow Globe (`lake_globe`) | **The Winter Dome** | (200, 66, 212) | Forschungsgewächshaus: Glaskuppel auf Betonring. Innen wächst Hochland aus Bubble Meadow, durch eine zerbrochene Scheibe schneit es |
| Cocoa Market | **Harbor Market** | (30, 96) | Stände um eine Feuerschale |
| Ship Snuggle | **The Icebound Ship** | (204, −138) | eingefrorenes Forschungsschiff, Spanten sichtbar, Mast gebrochen |
| Owl Hall | **Roost Hall** | (−202, 20, −20) | Höhle mit Wendelweg, an den Wänden Nester der Hushoo |
| Owl Loft (`lake_owl`) | **Hidden Roost** | (−200, 94, −20) | Nestplatz hinter den Höhlenfenstern |
| Feather Ribs | **Ice Ribs** | (−150, 44) | fünf Eisbögen, vom Wind ausgeblasen |
| Snow Pal Parade | **Cairn Row** | (110, 230) | zwanzig Steinmännchen als Wegmarken, jedes mit anderem Fund obenauf |
| Owl Nest | **Peak Nest** | (−204, 135,5, 2) | Sattel zwischen den Gipfeln |
| Featherfloe | **High Floe** | (−120, 78, −72) | schwebende Eisscholle |
| Mooncrumb | **Moonfloe** | (170, 58, 44) | schwebende Eisscholle mit dunklem Stein |
| Comet Belly | **Under the Comet** | (−16, −20, −62) | Raum unter dem Eis, der Kern schimmert durch die Decke |
| Cocoa Bench | **Quiet Bench** | (−88, 9,2, 16) | windstille Bank |
| Spout Nest, Spout Walk | **Pipe Nest, Pipe Walk** | (−196, 82, 204) | Laufsteg am Hauptrohr |
| Snore Hollow | **Breath Hollow** | (−286, 32,9, −20) | Spalte, aus der der Berg warm atmet |
| Queens Balcony | **Crown Balcony** | (−40, 142, −258) | Schneegrat mit Geländer |
| Feather Walk | **Rib Walk** | (−176, 62, −90) bis (−126, 78, −74) | Eisgrat |

**Eisberge:** SeahorseBerg heißt Hook Berg, MittenBerg heißt Split Berg, CakeBerg heißt Terrace Berg, SnailBerg heißt Coil Berg, ButtonBerg heißt Low Berg, PillowBerg heißt Flat Berg. LanternBerg und FarBerg bleiben.
**Bleiben:** Steam Terraces, Comet Fjord, Glacier Crown, Aurora Ridge, Chime Forest, Aurora Lighthouse, The Blue Crown, The Great Horn, Frozen Falls, Falls Cave, Blue Crack, Ice Harp, Ice Organ, Serac Street, Pine Town, Bath House, Sled Station, Skate Rink, Whale Window, Bob Tower, Igloo Row, Ice Holes, Steam Springs, Hush Falls, Moulin.
Die Blue Crown besteht aus vier Gletschertürmen ohne Burglichter, das Great Horn ist ein vom Wind gedrehter Eisgrat. Der Schlittenzug bekommt eine Raupenzugmaschine statt der Teekannen-Lok, die Pal Parade wird ein Zug echter Tiere (Mittsy und Chillop). Schneewesen gibt es nur noch als Steinmännchen.

## 6. Weltraum (`starsea`)

**Leitbild:** Tiefes Blauschwarz, sehr weit. Warmes Licht heißt: Dort ist jemand. Die Zonen erkennt man an ihrer Farbe schon aus der Ferne.

### Palette
| Rolle | Farbe | Anteil | Wofür |
|---|---|---|---|
| Leere | `#070B16` `#0E1730` | 60 % | Himmel |
| Ferner Staub | `#1A2A4A` `#2A2438` | 14 % | Bänder der Galaxis, sehr weich |
| Gestein | `#4B4642` `#7A6C5E` | 10 % | Asteroiden, Monde |
| Schiffe und Station | `#D6CFC0` `#4A5058` | 6 % | Hüllen |
| Farbe der Zone | siehe unten | 7 % | Nebel, Licht, Teilchen |
| **Akzent: warme Lichter** | `#FFC27A` | 2 % | Fenster, Laternen, Bojen |
| Warnorange | `#D9692F` | 1 % | Markierungen, Kanten |

### Zonen
Mitte, Radius und IDs bleiben. Die Farbe ersetzt `color` in `SpaceZones`.

| Zone (`id`) | Name | Farbe | So sieht es aus |
|---|---|---|---|
| `space_orbit_pompom` | Pompom Orbit | `#6FA88C` | grünblauer Planet mit lachsfarbenem Wüstenband, dünner Eisring |
| `space_harbour` | Lantern Harbour | `#FFB866` | Station aus Ringen und Auslegern, viele kleine Lichter |
| `space_nebula` | Cotton Nebula, neu **Rust Nebula** | `#B5583F` | rostrote und petrolblaue Staubsäulen mit hellen Kanten |
| `space_asteroids` | Pebble Garden, neu **Boulder Drift** | `#A58A66` | kantige Brocken, manche mit Moos im Schatten alter Einschläge |
| `space_comet` | Comet Trail | `#BFE4F2` | eisblaue Staubstraße, dahinter goldener Funkenflug |
| `space_orbit_glimmer` | Glimmer Orbit | `#7A6BD6` | dunkler Planet, leuchtende Risse, eine helle Eiskappe |
| `space_lost_moon` | Lost Moon | `#C9C6B4` | grauer Mond, ein einziges Licht am Kraterrand. Kein Gesicht |
| `space_aurora` | Aurora Veil | `#4FD39A` | grüne Vorhänge mit violettem Saum |
| `space_deep` | The Quiet Deep | `#33407A` | fast nichts, dann ein sehr großer Umriss |
| `space_open` | Open Space | `#8793B8` | Sterne, Staubband, ein Ziel in der Ferne |

### Gestein
- **Asteroiden:** drei Sorten. Kohlig und rau, metallisch mit glatten Einschlagflächen, eisig mit Reif im Schatten. Bruchflächen flach, Krater mit aufgeworfenem Rand.
- Die acht Formen aus `world/space` (Potato, Donut, Cheese und so weiter) sind nur Maßvorlagen. Der große Ring zum Durchfliegen wird ein durchschlagener Brocken mit ausgefranstem Loch.
- **Monde:** Kraterfelder, helle Auswurfstrahlen, eine beschädigte Seite. Keine Mützen, Schals, Kekse oder Gesichter. Der Mond Crumb heißt neu **Quarry Moon**: ein halb abgebauter Mond mit Terrassen.

### Pflanzenlogik
- Leben gibt es nur, wo Wärme, Eis und Staub zusammenkommen: in Kratern, an Kometen, an der Station.
- **Formen:** Matten aus Moos, Fadenwälder, die zur Sonne zeigen, Kugelkolonien in Spalten. Nichts wächst höher als 12 Studs, ohne Schwerkraft wächst es in alle Richtungen.
- Treibende Wurzelinseln sind abgerissene Stücke von Bubble Meadow, mit totem Gras an der Schattenseite.

### Station und Schiffe
- **Station:** gewachsener Hafen. Kern ist ein drehender Ring, daran wurden Container, Tanks, Ausleger und alte Schiffsrümpfe geschraubt. Holz und Stoff nur innen. Laternen hängen an Kabeln, damit Piloten den Weg finden.
- **Raketen:** eine Familie aus Hülle, Rippen, Bullauge und Schubdüse. Stufe 0 klein und oft geflickt, Stufe 1 breit mit Kufen und Sandfilter, Stufe 2 schlank mit gepfeilten Flügeln, Stufe 3 lang mit Ringantrieb. Keine Hasenohren, Wangen oder Kronen. Namen und Maße bleiben.
- **Bojen und Lichttore:** Gittermast mit Leuchtring, Farbe der Zone. Gesperrt heißt: Ring aus, rotes Dauerlicht und Schloss-Symbol.

### Licht
Im All gibt es keinen Tag. Statt Tag, Dämmerung und Nacht gelten drei Lagen, zwischen denen der Client nach Ort überblendet. Heute kennt der Code nur einen Wert für das ganze All.

| Wert | Sonnenseite (statt Tag) | Planetenrand (statt Dämmerung) | Schatten und Tiefe (statt Nacht) |
|---|---|---|---|
| Wo | offenes All, Hafen, Boulder Drift, Comet Trail | beide Orbits, Rust Nebula | Aurora Veil, Lost Moon, The Quiet Deep |
| ClockTime | 14 | 17,6 | 0 (gemalt 15) |
| Ambient | `#2E384E` | `#2C3248` | `#222A40` |
| OutdoorAmbient | `#46536E` | `#424A66` | `#343F5C` |
| Brightness | 2,4 | 1,7 | 0,6 |
| Exposure | 0 | 0,05 | 0,15 |
| Atmosphere Density | 0 | 0 | 0 |
| Atmosphere Color, Decay | `#2A3A5A` `#141C30` | `#4A3E50` `#1E1A2C` | `#1C2440` `#0E1326` |
| Bloom Stärke, Größe, Schwelle | 0,25 / 22 / 1,8 | 0,3 / 22 / 1,6 | 0,4 / 24 / 1,3 |
| Kontrast, Sättigung | 0,1 / 0 | 0,1 / 0,03 | 0,07 / 0,03 |
| Tint | `#F6F8FF` | `#FFF4EC` | `#E6ECFF` |
| ColorShift Top, Bottom | `#FFF4E2` `#26304A` | `#FFC79A` `#2A2A48` | `#90A6E0` `#161C34` |
| Sterne | 3000 | 4000 | 5000 |

- Mit Density 0 wirken `Color`, `Offset` und `StartDistance` nicht. Tiefe entsteht durch Staubkarten und Größe, nicht durch Dunst.
- Das eigene Schiff braucht immer ein schwaches Kantenlicht von hinten, sonst verschwindet es in der Tiefe.
- **Gezeiten:** Solar Wind = warme Streifen `#F2C987`. Nebula Bloom = Staub leuchtet petrol `#3E9A9A` auf, nicht rosa. Comet Pass = eisblauer Schweif `#BFE4F2` mit Funken `#FFC27A`.

### Neue Namen
| Bisher | Neu | Wo |
|---|---|---|
| Cotton Nebula | **Rust Nebula** | `space_nebula` |
| Pebble Garden | **Boulder Drift** | `space_asteroids` |
| Pebble Slalom (Rennen) | **Boulder Slalom** | Strecke im Asteroidenfeld |
| Pink All Around (Foto) | **Inside the Cloud** | `photo_cotton` |
| Rock Family (Foto) | **Among the Boulders** | `photo_pebbles` |
| Violet Morning (Foto) | **Dark Side Morning** | `photo_glimmer` |
| Crumb (Mond) | **Quarry Moon** | Kulisse |

**Bleiben:** Starsea, alle anderen Zonen, First Loop, Comet Dash, Veil Waves, die Gezeiten, Luma. Der Sternwal Luma bekommt kein breites Lächeln und keine Fahrgäste mit Garten, sondern Narben, Seepocken aus Eis und langsame Leuchtlinien. Er soll groß wirken.

## 7. Offen für den Kopf

1. **Planet und Orte:** „Pompom“, „Bubble Meadow“, „Pink Dunes“ und das Wetter „Bubble Rain“ sind auch zuckrig. Sie stehen überall im Spiel, darum habe ich sie nicht umbenannt. Der Text „A soft and sweet candy world.“ in `Config/Sites` passt sicher nicht mehr. Vorschlag: „Green highlands above a sea of clouds.“
2. **Namen eintragen:** `Config/Sites` (Fangstellen), `SpaceZones`, `Strings`, die Schilder und die Bewohnertexte nennen alte Namen. IDs in Plänen und Code bleiben.
3. **Dämmerung und `StartDistance`** brauchen zwei neue Felder in `Types` und `LightingController`. Für das All braucht es drei Lagen statt einer.
4. **Himmelsbilder** neu malen: 4 Orte × 3 Zustände × 6 Seiten = 72 Bilder, dazu das All. Wetter kann den Taghimmel weiterbenutzen. Erst nach der Stilprobe.
5. **Hush Mountain** ist im Gelände als Eule geplant. Die Höhen stimmen weiter, nur Kopfform und Ohren im Plan sollten zu zwei ungleichen Gipfeln werden. Das ändert Höhen um wenige Studs und muss neu gerechnet werden.
6. **Palette im Baukasten:** `tools/model/kit.py` enthält noch die alten Bonbonfarben (`pink`, `lilac`, `mint`).

### Zuerst prüfen (Stilprobe Bubble Meadow)
Ein Bild mit Klippe, Kronenbaum, Schilf, Wasser, einem Forscherhaus und Tuftle bei Tag, Dämmerung und Nacht. Als zweite Farbfassung für Jacob: Fels in Schiefergrau `#5C6468` statt Bernstein, alles andere gleich. So entscheidet er nur eine Sache.
