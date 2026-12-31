# Kreaturen: alle 62 Arten als echte Tiere

Stand 31.12.2026. Gilt zusammen mit [STIL.md](../STIL.md) (Fassung 2). IDs, Seltenheit, Fangstellen und Werte bleiben, wie sie in `Config/Aliens` und `Config/SpaceAliens` stehen.
**Nichts davon ist modelliert oder in Studio angesehen.** Farben, Maße und Dreiecke sind Startwerte. Jacob hat den neuen Stil noch nicht an Bildern bestätigt.

Jacobs zwei Sätze dazu: Die Aliens sollen niedlich sein außer den ganz harten, und es soll kein „niedlichkeits slop“ werden. Unsere Übersetzung: **Man mag das Tier, weil es etwas tut, nicht weil es einen anlächelt.**

## 1. Regeln für alle Arten

1. **Erst Tier, dann Alien.** Jede Art hat eine Lebensweise: Sie frisst etwas, versteckt sich irgendwie und bewegt sich passend dazu.
2. **Schattenriss zuerst.** Einfarbig schwarz und 64 Pixel hoch muss man die Art erkennen. Das auffälligste Körperteil nimmt mindestens ein Fünftel der Höhe ein.
3. **Kein gemaltes Gesicht.** Kein Lächeln, kein Wangenrot, keine zwei weißen Glanzpunkte. Ein Maul ist eine Falte, ein Schnabel oder ein Rüssel.
4. **Keine Kleidung.** Schal, Mütze und Krone sind jetzt Halskrause, Pilzhut und Geweih.
5. **Augen klein halten:** höchstens 15 % der Körperhöhe. Einzige Ausnahme ist Glintle, dessen Auge das Merkmal der Art ist.
6. **Drei Naturtöne und ein Signalton.** Der Signalton sitzt an ein oder zwei Stellen, an denen man die Stimmung abliest. Er füllt rund 10 % der Oberfläche.
7. **Schief ist richtig.** Narbe, abgebrochene Spitze, ungleiche Borsten. Je Art eine geplante Unregelmäßigkeit.
8. **Seltener heißt spektakulärer:** gewöhnlich ein Merkmal, selten Licht und zwei Merkmale, legendär ein Auftritt, der die Umgebung verändert.
9. **Die drei mythischen** (Razkorn, Glaskrag, Vastara) sind groß, langsam und still. Unheimlich werden sie durch Ruhe, nicht durch Zähne. Kein Blut, kein Kampf, kein Erschrecken.

### Was die Tiere beim Fangen zeigen
Das Minispiel hängt daran, dass man die Stimmung sofort sieht. Bisher machte das Gesicht diese Arbeit. Jetzt macht es der Körper:

| Zustand im Code | Was man sieht | Bei allen gleich |
|---|---|---|
| `curious` | siehe „Neugierig“ bei jeder Art | kommt näher, wird größer und heller |
| `warning` | alles steht still, Kopf oder Fühler zucken hoch | Signalton blitzt einmal auf, kurzer Ton |
| `shy` | siehe „Scheu“ bei jeder Art | wird kleiner, schmaler, dunkler |

Das Symbol über dem Tier und der Knopftext bleiben zusätzlich. Herzen und Emojis im jetzigen `AlienPresenter` passen nicht mehr zum Stil und brauchen gemalte Zeichen.

## 2. Bauplan-Gruppen und Bewegung

STIL.md nennt sechs Gruppen. Dazu kommen die Gräber. Innerhalb einer Gruppe teilen sich die Tiere die Bewegungslogik, nicht die Form.

| Gruppe | Wie sie sich bewegt | Worauf es ankommt |
|---|---|---|
| **Läufer** | Beine schwingen aus der Hüfte, diagonal oder im Passgang. Der Rumpf hebt sich 3 bis 5 % | Die Füße rutschen nicht: Schrittlänge an das Tempo koppeln |
| **Hüpfer** | Stauchen, strecken, Flug, abfedern. Zwischen den Sprüngen lange Pausen | Der Körper kippt in Flugrichtung, Anhängsel kommen 0,1 s später |
| **Krabbler** | Beine in zwei Gruppen abwechselnd, der Rumpf bleibt ruhig | Kleine, schnelle Schritte und viele Stopps |
| **Gräber** | Welle durch die Glieder von vorn nach hinten | Phase je Glied um 40 bis 60° versetzt |
| **Schwimmer** | Welle vom Kopf zum Schwanz, die Weite wächst nach hinten. In Luft und All halb so schnell wie im Wasser | Der Kopf bleibt fast still |
| **Flieger** | Schlagen, gleiten, landen. Der Körper sinkt beim Aufschlag | Nie dauernd flattern: ein Drittel schlagen, zwei Drittel gleiten |
| **Schweber** | Stoß und langsames Sinken, hängende Teile schwingen nach | Zwei verschieden lange Takte mischen, damit es nicht wie ein Pendel wirkt |

Die fünf alten Werte von `look.motion` steuern heute nur, wie das ganze Modell wippt. Sie bleiben gültig, bis es die neuen Bewegungen gibt. Die Einstellung „Calm“ halbiert alle Ausschläge.

## 3. Augen-Baukasten

Acht Augentypen als gemeinsame kleine Modelle. Der Typ steht bei jeder Art.

| Typ | Aussehen | Wirkung |
|---|---|---|
| **E1 Perle** | dunkel, glänzend, ohne Weiß | wach, tierhaft |
| **E2 Querschlitz** | farbige Iris, waagerechte Pupille | friedlicher Weidegänger |
| **E3 Längsschlitz** | farbige Iris, schmale Pupille | flink, aufmerksam |
| **E4 Ringauge** | breiter Farbring, runde Pupille | neugierig, nachtaktiv |
| **E5 Kegelauge** | Lidkegel, dreht sich einzeln | bedächtig, schrullig |
| **E6 Stielauge** | Perle auf beweglichem Stiel | vorwitzig |
| **E7 Punktreihe** | mehrere kleine Lichtsinneszellen | fremd, aber ruhig |
| **E8 Glutspalt** | schmaler Leuchtspalt | nur für die drei mythischen |

- Glanz entsteht durch glattes Material und das Licht der Szene. Erlaubt ist ein einziger matter Lichtrand oben, höchstens 6 % der Augenfläche.
- Jedes Auge mit Lid blinzelt alle 3 bis 8 s, bei Weidegängern langsamer. Die mythischen blinzeln nie.
- Idee zum Testen: Iris weiß und Pupille schwarz in die Vertexfarben malen und die Irisfarbe über `Color` setzen. Dann reicht ein Modell je Typ. Dass sich beides malnimmt, ist für unseren Weg **ungeprüft**.

## 4. Regeln fürs Modellieren

Werkzeug: `tools/model/kit.py` (Blender ohne Fenster, 1 Einheit = 1 Stud, vorn ist dort −Y, im Spiel −Z).

- **Höhe:** Die Höhe jeder Art ist ihr heutiger `look.scale`. Ursprung am Boden unter der Mitte. Schwebende Tiere haben den Ursprung unter sich, die Schwebehöhe kommt aus der Bewegung.
- **Zuerst drei Haltungen in Grau:** Ruhe, neugierig, scheu. Erst wenn alle drei als Umriss lesbar sind, kommt Farbe.
- **Ein Körper, ein Stück:** Rumpf, Hals und Kopf laufen weich ineinander (`fuse`). Getrennt wird nur dort, wo sich etwas bewegt.
- **Gelenke verstecken:** Jedes bewegte Teil steckt mindestens ein Viertel seiner Dicke im Nachbarn und endet dort rund. Die Naht liegt unter Fell, Platte oder Falte.
- **Drehpunkt im Gelenk,** nicht in der Mitte des Teils (`PivotOffset`). In Blender je Teil ein leeres Objekt mit dem Namen des Gelenks setzen.
- **Paare sparen:** Beine, Flügel und Flossen so bauen, dass links und rechts dasselbe Modell sind. Das geht, wenn das Teil in sich spiegelgleich ist oder beide Seiten bemalt sind. In den Listen unten heißt `×2` immer: ein Modell, zweimal verwendet.
- **Leuchtteile (N) sind eigene Teile** aus Neon, denn Leuchten geht nur für ein ganzes Teil. Leicht in die Haut einlassen.
- **Farbe in Vertexfarben:** Unterseite dunkler, Kanten heller, Verlauf zum Signalton. Keine Fleckentextur, kein gemaltes Schlaglicht mit Richtung.
- **Fell, Federn, Borsten** sind geschichtete, breite Büschel und Zungen, nie einzelne Haare.
- **Haarfeine Teile vermeiden:** Nichts dünner als 0,06 Studs, sonst flimmert es auf dem Handy.
- **Dreiecke** je Tier als Obergrenze (Schätzung): gewöhnlich 2.100, ungewöhnlich 2.800, selten 3.300, episch 4.500, legendär 6.500, mythisch 9.000. Bei 28 wilden Tieren sind das rund 70.000 von 600.000.
- **Teile:** höchstens 28 sichtbare je Tier mit Augen, wie bisher. Die alte Messung (40 Tiere, 1,4 ms) gilt für kleine Studio-Teile. Mit echten Modellen neu messen.
- **Giant ist dreifach:** Breite und lange Arten werden dann bis zu 21 Studs groß. Auf der Karte und an engen Fangstellen (Radius 11 bis 14) die Haltung „scheu“ oder eingerollt zeigen.

### Wichtig für den Kopf: Zahl der Uploads
Nach den Teilelisten unten braucht es **358 einzelne Modelle**, dazu rund 10 für die Augen. Jacobs frühere Karte nannte 200 Modelle. Seit dem 31.12.2026 gilt laut `CLAUDE.md` die breitere Freigabe für selbst gemachte Assets. Weniger Modelle heißt trotzdem weniger Arbeit und weniger Ladezeit. Es gibt drei Wege:

| Weg | Modelle für alle 62 Arten | Folge |
|---|---|---|
| A: getrennte Teile | rund 368 | einfachste Technik, aber sichtbare Nähte und viele Dateien. `tools/upload_models.py` hört heute bei 200 auf |
| **B: ein Netz mit Knochen je Art**, Leuchtteile extra (Vorschlag) | rund 108 | weiche Gelenke ohne Nähte. Muss zuerst an einem Tier getestet werden |
| C: erst nur Bubble Meadow, getrennte Teile | 53 plus 10 | reicht für die erste Vorführung |

`EditableMesh` kann laut Roblox-Doku Knochen anlegen und Punkte an bis zu vier Knochen hängen ([EditableMesh](https://create.roblox.com/docs/reference/engine/classes/EditableMesh), [Ankündigung](https://devforum.roblox.com/t/studio-beta-introducing-skinning-and-facs-data-support-for-editablemesh-objects/3731147)). Ob die Knochen unseren Upload-Weg (`CreatePlatformContentAsync`) überstehen, steht dort nicht. **Darum ein Testtier: Tuftle.** Die Teilelisten gelten für beide Wege: Bei B wird aus jedem Teil ein Knochen.

### Varianten ohne neues Modell
- **Shiny:** Signalton wird Perlmutt oder Metall, der Körper eine Stufe heller, wenige Funken. Kein Regenbogen.
- **Bubbly:** nasser Glanz, zwei bis drei kleine Blasen steigen vom Rücken auf.
- **Aurora:** Der Signalton wandert langsam zwischen Grün und Violett.
- **Stardusted:** feiner, warm leuchtender Staub auf der Oberseite.
- **Tiny** hat etwas größeren Kopf und kürzere Beine nur, wenn Weg B funktioniert. Sonst bleibt es beim Verkleinern.

## 5. Übersicht

### Bubble Meadow

| Art | Stufe | Gruppe: Bauplan | Augen | B × H × L (Studs) | Signalton |
|---|---|---|---|---|---|
| **Tuftle** | gewöhnlich | Läufer: flacher Weidegänger, vier Beine | E2 | 1,9 × 1,8 × 2,8 | `#C08A97` Lippe |
| **Blibbo** | gewöhnlich | Hüpfer: Zweibein-Springer mit Kehlsack | E1 | 1,2 × 1,7 × 1,7 | `#5CCFC4` Kehlsack |
| **Wadlo** | gewöhnlich | Läufer: Zweibeiner, Watläufer | E4 | 1,4 × 1,8 × 2,2 | `#DE8A3A` Füße und Schnabelrand |
| **Blumsy** | ungewöhnlich | Läufer: Dreibeiner auf Stelzen | E6 | 1,8 × 2,1 × 1,8 | `#8E3F73` Rüsselspitze |
| **Lillop** | ungewöhnlich | Krabbler: Schildträger, vier Ruderbeine | E1 | 2,4 × 2,0 × 2,6 | `#B8486A` Unterseite des Rands |
| **Hummbo** | selten | Flieger: Schwirrer mit Trommelbauch | E7 | 2,6 × 2,2 × 2,0 | `#E8743A` Trommelhaut |
| **Glubbin** | selten | Schwimmer: Kiemenmolch, vier kurze Beine | E1 | 1,8 × 2,3 × 4,0 | `#D6583C` Kiemen |
| **Noctulip** | episch, nachts | Krabbler: Pflanzentier auf Wurzelfüßen | E7 | 1,9 × 2,5 × 1,9 | `#CFE88A` Leuchtherz |
| **Pearlo** | episch | Krabbler: Muschelträger, vier Beine, zwei Putzarme | E6 | 2,4 × 2,4 × 2,2 | `#FFE9B0` Perle |
| **Solmellow** | legendär | Schweber: Langarm mit Wärmekragen | E2 | 4,2 × 3,4 × 2,2 | `#FFC65A` Brust und Kragenadern |

### Pink Dunes

| Art | Stufe | Gruppe: Bauplan | Augen | B × H × L (Studs) | Signalton |
|---|---|---|---|---|---|
| **Sandoo** | gewöhnlich | Gräber: Sandwurm, steht senkrecht | E1 | 0,9 × 1,8 × 1,2 | `#D4533A` Halslappen |
| **Pebbo** | gewöhnlich | Krabbler: Kugelassel, sechs Beine | E1 | 1,7 × 1,7 × 2,2 | `#D8963A` Haut zwischen den Platten |
| **Breezlo** | gewöhnlich | Schweber: Schirmflieger | E1 | 1,6 × 1,8 × 1,6 | `#F26A2A` Speichenspitzen |
| **Palmoo** | ungewöhnlich | Läufer: Höckertier, vier Beine | E2 | 1,6 × 2,3 × 3,0 | `#8FA657` junge Wedel |
| **Boldozy** | ungewöhnlich | Läufer: Panzergänger, vier Säulenbeine | E5 | 2,6 × 2,3 × 3,2 | `#E3AA45` Iris und Flechten |
| **Fennip** | selten | Hüpfer: Springmaus-Typ, zwei Beine | E1 | 1,7 × 2,2 × 2,4 | `#B2463A` Ohrinnenseite |
| **Kitelo** | selten | Flieger: Gleiter mit Flughaut | E3 | 4,4 × 2,4 × 2,6 | `#4AA9A6` Steuerblätter |
| **Melodune** | episch | Läufer: Sechsbeiner, flach, mit Rückenpfeifen | E3 | 1,8 × 2,6 × 5,0 | `#56C9BD` Glut in den Röhren |
| **Duskaboo** | episch, nachts | Flieger: Mantelflieger | E4 | 4,6 × 2,6 × 1,4 | `#FFC46E` Augenflecken |
| **Mirajoo** | legendär | Läufer: Hochbeiniger Wüstenläufer | E2 | 1,6 × 3,5 × 3,8 | `#BFF3EA` Hornsegel |
| **Razkorn** | mythisch, nachts | Läufer: Knöchelgänger, schwer | E8 | 4,6 × 4,0 × 6,0 | `#FF5A2E` Fugen und Augen |

### Crystal Hollow

| Art | Stufe | Gruppe: Bauplan | Augen | B × H × L (Studs) | Signalton |
|---|---|---|---|---|---|
| **Prizzle** | gewöhnlich | Hüpfer: Schrecke mit Rückenprisma | E7 | 1,2 × 1,8 × 2,4 | `#C4EEF2` Prisma |
| **Glintle** | gewöhnlich | Hüpfer: Einäugiger Federfuß | E4 | 1,1 × 1,7 × 1,5 | `#A6E07C` Iris |
| **Fungloo** | gewöhnlich | Läufer: Zweibeiner mit Stützarmen | E1 | 2,0 × 1,9 × 1,6 | `#45C9B8` Lamellen |
| **Chimbo** | ungewöhnlich | Schweber: Glasglocke mit Klangstäben | E7 | 1,3 × 2,1 × 1,3 | `#8E68D6` Innenkörper |
| **Flapsi** | ungewöhnlich | Flieger: Drehflügler, drei Blätter | E1 | 3,0 × 2,1 × 3,0 | `#DB5E76` Nasenblatt |
| **Opalou** | selten | Krabbler: Kriecher mit Turmgehäuse | E6 | 1,4 × 2,3 × 3,0 | `#E08A5C` Opalfeuer an der Mündung |
| **Lumello** | selten | Gräber: Leuchtraupe am Faden | E1 | 0,8 × 2,3 × 2,6 | `#6CEBAE` Bauchlaternen |
| **Quartzel** | episch | Hüpfer: Klettertier, vier Beine | E2 | 1,2 × 2,6 × 2,6 | `#7ADDEB` Hörner und Hufe |
| **Starloom** | episch, nachts | Krabbler: Fadenweber, acht Beine | E7 | 3,6 × 2,8 × 3,0 | `#FFEFAE` Faden und Netz |
| **Kaleidoo** | legendär | Flieger: Falter mit sechs Flügeln | E7 | 5,6 × 3,5 × 2,4 | `#EDAE55` Flügelsaum |

### Frost Lake

| Art | Stufe | Gruppe: Bauplan | Augen | B × H × L (Studs) | Signalton |
|---|---|---|---|---|---|
| **Chillop** | gewöhnlich | Läufer: Dampfhocker, zwei Beine, lange Arme | E1 | 1,4 × 1,8 × 1,4 | `#D4664A` Hände |
| **Flurrbo** | gewöhnlich | Läufer: Marderartiger Roller | E1 | 1,0 × 1,8 × 2,8 | `#B2543A` Pfoten |
| **Mittsy** | gewöhnlich | Läufer: Flugloser Laufvogel mit Halskrause | E4 | 1,6 × 1,8 × 1,6 | `#B03A38` Halskrause |
| **Plungo** | ungewöhnlich | Schwimmer: Stoßtaucher | E4 | 1,8 × 2,1 × 3,0 | `#DCA23A` Helmplatte |
| **Glissy** | ungewöhnlich | Schwimmer: Bauchgleiter mit Kufen | E3 | 1,5 × 2,1 × 4,2 | `#8A4E9C` Rückenlinie und Kufenrand |
| **Sealumi** | selten | Schwimmer: Robbe mit Leuchtreihen | E1 | 2,2 × 2,4 × 4,0 | `#62E8CB` Leuchtreihen |
| **Hushoo** | selten | Flieger: Lautloser Jäger mit Schallschüssel | E4 | 5,0 × 2,4 × 2,0 | `#E0942F` Iris |
| **Lunafin** | episch, nachts | Schwimmer: Sichelfisch | E4 | 0,9 × 2,7 × 4,4 | `#FFF0BA` Flossensaum |
| **Auroo** | episch | Läufer: Hochbeiniger Rudelläufer | E3 | 1,3 × 2,7 × 3,6 | `#5ADB9E` Schleier |
| **Polaroo** | legendär | Läufer: Schwerer Eisgänger, vier Beine | E2 | 3,4 × 3,6 × 5,0 | `#1F9BD1` Geweih |
| **Glaskrag** | mythisch, nur Wetter | Schweber: Splitterwesen ohne Beine | E8 | 3,6 × 4,0 × 3,0 | `#6BFFD0` Licht im Kragen |

### Starsea (Weltraum)

| Art | Stufe | Gruppe: Bauplan | Augen | B × H × L (Studs) | Signalton |
|---|---|---|---|---|---|
| **Twinkip** | gewöhnlich | Schweber: Schlangenstern | E7 | 2,4 × 1,8 × 1,0 | `#FFE08C` Armspitzen |
| **Moofin** | gewöhnlich | Schwimmer: Weltraum-Seekuh | E1 | 2,0 × 1,9 × 3,6 | `#57A08E` Rückenflechten |
| **Crumbit** | gewöhnlich | Krabbler: Asteroiden-Einsiedler | E1 | 2,0 × 1,8 × 2,2 | `#E27F38` Glut in den Rissen |
| **Zippet** | gewöhnlich | Schwimmer: Pfeilkalmar | E3 | 1,8 × 1,8 × 3,4 | `#9FE3F2` Düse |
| **Glimsy** | gewöhnlich | Schweber: Perlboot | E3 | 1,2 × 1,8 × 2,2 | `#86EBC4` Punkte in der Kammer |
| **Snoozle** | gewöhnlich | Krabbler: Bärtierchen, acht Beine | E1 | 1,6 × 1,9 × 2,6 | `#CF8763` Mundring |
| **Floofel** | ungewöhnlich | Schweber: Segelträger | E6 | 2,2 × 2,1 × 2,0 | `#BC5488` Fäden |
| **Orbitoo** | ungewöhnlich | Schweber: Doppeltier | E4 | 3,0 × 2,1 × 1,4 | `#E3EE7C` Band |
| **Cometot** | ungewöhnlich | Schwimmer: Kometenlarve | E1 | 1,4 × 2,1 × 5,4 | `#FFF0C4` Kern in der Kehle |
| **Noodlune** | ungewöhnlich | Schwimmer: Bandfisch | E4 | 0,7 × 2,2 × 7,0 | `#C0526A` Flosse und Kamm |
| **Nebbit** | selten | Schwimmer: Springkrebs | E6 | 1,4 × 2,3 × 3,2 | `#E58BB0` Schwanzfächer |
| **Flarepup** | selten | Schwimmer: Verfolger mit vier Paddeln | E4 | 1,8 × 2,3 × 4,0 | `#FF5E3A` Mähne |
| **Shelluna** | selten | Schwimmer: Mondschildkröte | E2 | 4,0 × 2,4 × 3,6 | `#7CCFB0` Moos in den Kratern |
| **Wispern** | selten | Schweber: Seefeder mit Laterne | E7 | 1,4 × 2,4 × 2,6 | `#FFC369` Laterne |
| **Mooncalf** | episch | Schwimmer: Walkalb | E2 | 3,6 × 2,8 × 6,2 | `#E0A074` Stirnpunkte |
| **Saturnip** | episch | Schweber: Kreisel mit Ring | E5 | 4,4 × 2,7 × 4,4 | `#9A5380` Wurzelfäden |
| **Veiloo** | episch | Schweber: Faltvorhang | E7 | 4,4 × 2,8 × 1,6 | `#BE52AC` Saum |
| **Novabun** | legendär | Hüpfer: Weltenspringer | E3 | 2,2 × 3,5 × 5,0 | `#FFD0B0` Brustrisse und Segel |
| **Eclipsoo** | legendär | Schwimmer: Schattenrochen | E3 | 6,4 × 3,6 × 4,6 | `#FFAE4A` Randkorona |
| **Vastara** | mythisch, nur Wetter | Schweber: Mantelwesen, uralt | E8 | 3,2 × 4,0 × 2,4 | `#FFE2AA` Stern und Bogen |

## 6. Verwechslungsgefahr

Diese Arten liegen nah beieinander. Beim Tonmodell immer nebeneinander stellen.

| Arten | Woran man sie trennt |
|---|---|
| Sandoo, Lumello, Noodlune | senkrechtes Rohr im Sand / hängender Bogen mit Laternen / waagerechtes Band mit Flosse |
| Opalou, Glimsy, Saturnip | hoher Turm auf einem Fuß / flache Spirale mit Mündung / Rübe mit Ring |
| Pebbo, Crumbit, Boldozy | glatt und gebändert / rau, eckig, vier Beine / groß, geschichtet, Überhang |
| Lillop, Pearlo, Shelluna | flache Scheibe / halb offene Doppelschale / Halbkugel mit langen Flossen |
| Breezlo, Chimbo, Floofel | Speichenschirm / Glocke mit Stäben / ein Segel an Fäden |
| Wadlo, Mittsy, Fungloo, Chillop | Löffelschnabel und Riesenfüße / Kragen / Pilzhut und lange Arme / sitzende Birne |
| Fennip, Nebbit, Novabun | aufrechte Ohrsegel / gebogene Krebsform / gestreckter Sprung mit Sensenblättern |
| Kitelo, Duskaboo, Eclipsoo | Raute mit Schwanz / Kegel und Umhang / breiter Rochen, dreimal so groß |
| Flapsi, Hummbo, Hushoo, Kaleidoo | Y-Rotor / Trommelbauch / Gesichtsteller / Rosette aus sechs Flügeln |
| Plungo, Glissy, Sealumi, Flarepup | Geschoss mit Helm / flacher Bogen mit Kufen / aufgerichtete Brust / vier Paddel und Mähne |
| Lunafin, Cometot, Zippet | Sichel / kleiner Kopf, langer Schleier / Pfeilspitze |
| Solmellow, Twinkip | Strahlenkragen mit Armen / fünf dünne, ungleiche Arme |
| Razkorn, Polaroo | Säulenkrone, kein Gesicht, schwarz / Geweih und Bart, hell |
| Glaskrag, Vastara | harte Klingen, Zapfen, schwebende Splitter / weicher Mantel, Verneigung, Stern im Inneren |

## 7. Bubble Meadow

Hochland in Grün und Blaugrün, bernsteinfarbener Fels. Die Tiere sind moos-, schilf- und erdfarben. Nachts tragen türkise Sporen und wenige Leuchtorgane das Bild.

### Tuftle (`tuftle`), gewöhnlich
- **Bauplan:** Läufer, flacher Weidegänger, vier Beine. 1,9 breit, 1,8 hoch, 2,8 lang.
- **Schattenriss:** Ein Grasbüschel mit stumpfer Schnauze. Der Rücken ist höher als der Kopf, die Beine sieht man kaum.
- **Anatomie:** Breiter, tiefer Rumpf wie bei einem Wombat. Vom Rückenscheitel fallen lange, flache Borsten nach beiden Seiten. Schaufelförmige Oberlippe zum Grasrupfen, vier kurze Säulenbeine.
- **Augen:** E2, klein, seitlich, halb unter Borsten.
- **Farben:** `#6B7A3C` Borsten · `#A8AE62` Borstenspitzen · `#5B4936` Haut und Beine · `#C08A97` Lippe (Signal)
- **Bewegung:** Schiebt sich grasend vorwärts, zwei Schritte, dann Pause. Zum Schlafen lässt es sich einfach fallen, nach dem Aufstehen stehen die Borsten wirr ab.
- **Neugierig:** Die Lippe tastet in deine Richtung, der Kopf kommt unter den Borsten hervor. **Scheu:** Legt sich flach und sieht aus wie Gras.
- **Sympathie:** Seine Ruhe. Es vergisst beim Kauen, dass es sich verstecken wollte.
- **Teile (4 Modelle, 8 Stück ohne Augen, bis 2.000 Dreiecke):** Rumpf, Kopf mit Lippe, Borstenmatte ×2, Bein ×4.
- **Blender:** Die Borstenmatte ist ein Stück aus 14 breiten, geschwungenen Streifen, keine Haare. Drehpunkt am Scheitel, so kann sie sich aufstellen.

### Blibbo (`blibbo`), gewöhnlich
- **Bauplan:** Hüpfer, Zweibein-Springer mit Kehlsack. 1,2 breit, 1,7 hoch, 1,7 lang.
- **Schattenriss:** Schräg stehender Tropfen auf zwei gefalteten Sprungbeinen, vorn eine Blase, fast so groß wie der Körper.
- **Anatomie:** Keine Arme. Lange Hinterbeine mit drei Zehen, kurzer Stützschwanz. Unter dem breiten Maul sitzt ein dehnbarer Kehlsack. Feuchte, leicht warzige Haut.
- **Augen:** E1, weit oben auf zwei Höckern, blicken fast rundum.
- **Farben:** `#3E7A6E` Rücken · `#C6CFA6` Bauch · `#25493F` Rückenflecken · `#5CCFC4` Kehlsack (Signal)
- **Bewegung:** Lange Pause, dann ein weiter, flacher Sprung. Bläst zwischen den Sprüngen den Kehlsack auf, ab und zu löst sich eine echte Blase.
- **Neugierig:** Der Kehlsack wächst und pulsiert. **Scheu:** Der Sack fällt zusammen, es duckt sich auf die Fersen.
- **Sympathie:** Es erschrickt manchmal vor der eigenen Blase und schaut ihr dann nach.
- **Teile (4 Modelle, 6 Stück ohne Augen, bis 1.700 Dreiecke):** Rumpf mit Kopf, Oberschenkel ×2, Unterschenkel mit Fuß ×2, Kehlsack.
- **Blender:** Kehlsack als eigenes, glattes Teil, das nur über die Größe wächst. Der Ansatz steckt tief im Hals, damit bei keiner Größe ein Spalt entsteht.

### Wadlo (`wadlo`), gewöhnlich
- **Bauplan:** Läufer, Zweibeiner, Watläufer. 1,4 breit, 1,8 hoch, 2,2 lang.
- **Schattenriss:** Bootsförmiger Rumpf, vorn ein flacher Löffelschnabel, unten zwei übergroße Schwimmfüße.
- **Anatomie:** Der Rumpf liegt waagerecht, der kurze Fächerschwanz hält das Gleichgewicht. Statt Flügeln zwei steife Hautlappen zum Rudern. Der Löffel siebt Kleintiere aus Pfützen.
- **Augen:** E4, mittelgroß, an der Schnabelwurzel.
- **Farben:** `#4A6678` Rücken · `#D6CBAC` Bauch · `#2C3D49` Kappe und Schwanz · `#DE8A3A` Füße und Schnabelrand (Signal)
- **Bewegung:** Watschelt mit hohem Knie, schwenkt den Löffel links und rechts durchs Wasser. An Land hinterlässt es nasse Abdrücke.
- **Neugierig:** Streckt den Hals waagerecht und klappert leise mit dem Löffel. **Scheu:** Steckt den Löffel unter den Hautlappen und steht auf einem Bein.
- **Sympathie:** Die Füße sind ihm sichtbar zu groß, und es kommt trotzdem überall hin.
- **Teile (6 Modelle, 8 Stück ohne Augen, bis 2.000 Dreiecke):** Rumpf, Hals mit Kopf, Unterschnabel, Hautlappen ×2, Bein mit Fuß ×2, Schwanz.
- **Blender:** Bein und Fuß in einem Stück, Drehpunkt an der Hüfte. Schwimmhäute mit leichtem Durchhang zwischen den Zehen, nicht als flache Platte.

### Blumsy (`blumsy`), ungewöhnlich
- **Bauplan:** Läufer, Dreibeiner auf Stelzen. 1,8 breit, 2,1 hoch, 1,8 lang.
- **Schattenriss:** Kleiner Körper hoch oben auf drei zu langen Beinen, um den Hals ein gezackter Hautfächer wie ein Blütenkranz.
- **Anatomie:** Drei Beine im Dreieck, jedes mit zwei Gelenken. Der Fächer besteht aus sieben Hautlappen mit Adern und lockt Bestäuber an, von denen es lebt. Langer Rüssel, sonst keine Arme.
- **Augen:** E6, zwei kurze Stiele, die über den Fächer schauen.
- **Farben:** `#8A9468` Körper · `#E0AE3C` Fächer · `#8C5A22` Adern und Rand · `#8E3F73` Rüsselspitze (Signal)
- **Bewegung:** Setzt immer nur ein Bein um und verheddert sich dabei. Fängt sich mit einem weiten Ausfallschritt und steht dann betont gerade.
- **Neugierig:** Der Fächer dreht sich ganz zu dir und öffnet sich. **Scheu:** Klappt den Fächer als Tüte über den Kopf.
- **Sympathie:** Es gibt sich große Mühe. Nach dem Stolpern richtet es mit dem Rüssel die Blume wieder auf.
- **Teile (5 Modelle, 15 Stück ohne Augen, bis 2.600 Dreiecke):** Körper mit Rüsselansatz, Rüssel, Fächerlappen ×7, Bein oben ×3, Bein unten ×3.
- **Blender:** Alle Fächerlappen sind dasselbe Stück, in Winkel und Größe leicht verschieden gesetzt. Ein Lappen ist eingerissen (über die Drehung, nicht über ein neues Modell).

### Lillop (`lillop`), ungewöhnlich
- **Bauplan:** Krabbler, Schildträger, vier Ruderbeine. 2,4 breit, 2,0 hoch, 2,6 lang.
- **Schattenriss:** Breite, flache Scheibe mit einer Kerbe, darunter vier paddelnde Beine und ein spitzer Kopf.
- **Anatomie:** Der Schild ist ein lebender, gewölbter Rückenpanzer mit Blattadern und hochgebogenem Rand. Er trägt auf dem Wasser. Darunter ein flacher Körper wie bei einer Wasserwanze, hinten ein Atemrohr.
- **Augen:** E1, vier Stück in einer Reihe unter dem Schildrand.
- **Farben:** `#2F664C` Schild · `#93A65A` Schildrand · `#7A5A4A` Körper · `#B8486A` Unterseite des Rands (Signal)
- **Bewegung:** Rudert in ruhigen Zügen und treibt dann. An Land trägt es den Schild wie ein Dach und hüpft mit allen vier Beinen zugleich.
- **Neugierig:** Kippt den Schild hoch, bis man die Augenreihe sieht. **Scheu:** Der Schild klappt flach auf den Boden, nur das Atemrohr schaut heraus.
- **Sympathie:** Andere kleine Tiere dürfen auf dem Schild mitfahren. Es fährt dann vorsichtiger.
- **Teile (4 Modelle, 7 Stück ohne Augen, bis 1.900 Dreiecke):** Schild, Körper mit Kopf, Bein ×4, Atemrohr.
- **Blender:** Den Schild asymmetrisch wölben, Rand mit drei Wellen. Drehpunkt des Schilds hinten am Körper, damit er wie ein Deckel kippt.

### Hummbo (`hummbo`), selten
- **Bauplan:** Flieger, Schwirrer mit Trommelbauch. 2,6 breit, 2,2 hoch, 2,0 lang.
- **Schattenriss:** Schwerer, gerippter Trommelbauch, der unter einem kleinen Kopf hängt, dazu vier schmale Flügel.
- **Anatomie:** Ein Käferverwandter mit vier Flügeln und sechs Beinen, die er im Flug hängen lässt. Der Hinterleib ist hohl, zwischen harten Ringen spannt sich eine Haut, die beim Summen schwingt.
- **Augen:** E7, zwei Felder aus je fünf Punkten.
- **Farben:** `#B87F2C` Panzerringe · `#3A2A20` Kopf und Beine · `#7F5A2A` Schulter · `#E8743A` Trommelhaut (Signal)
- **Bewegung:** Steht schwer in der Luft und sackt nach jedem Ton etwas ab. Fliegt in Bögen von Blüte zu Blüte, landet unsanft.
- **Neugierig:** Kommt näher und summt höher, die Haut leuchtet im Takt. **Scheu:** Verstummt, zieht die Beine an und dreht dir den Panzer zu.
- **Sympathie:** Es singt mit, wenn irgendwo Musik läuft, immer einen Ton daneben.
- **Teile (5 Modelle, 9 Stück ohne Augen, bis 3.000 Dreiecke):** Brust mit Kopf, Trommelbauch, Trommelhaut (N), Flügel ×4, Beinbündel ×2.
- **Blender:** Flügel als dünnes, leicht gewölbtes Blatt mit gemalten Adern, ohne Durchsichtigkeit. Der Bauch hängt an einem eigenen Drehpunkt und schwingt nach.

### Glubbin (`glubbin`), selten
- **Bauplan:** Schwimmer, Kiemenmolch, vier kurze Beine. 1,8 breit, 2,3 hoch, 4,0 lang.
- **Schattenriss:** Langer, flacher Körper, am Kopf drei Paar Federkiemen nach hinten, hinten ein hoher Flossensaum.
- **Anatomie:** Breiter, flacher Kopf mit weitem Maul. Die Kiemen sind Äste mit kurzen Fransen. Vier Beine mit langen Fingern, mit denen es über den Grund läuft. Der Flossensaum reicht vom Rücken um den Schwanz.
- **Augen:** E1, klein, weit auseinander, ohne Lider.
- **Farben:** `#206A6B` Rücken · `#DCD2B4` Bauch · `#123E43` Marmorierung · `#D6583C` Kiemen (Signal)
- **Bewegung:** Läuft langsam auf dem Grund und schlängelt sich bei Gefahr mit einem Schlag davon. An Land zieht es den Bauch nach.
- **Neugierig:** Die Kiemen fächern nach vorn, das Maul öffnet sich einen Spalt, Blasen steigen auf. **Scheu:** Kiemen flach an den Hals, es drückt sich rückwärts unter einen Stein.
- **Sympathie:** Es legt den Kopf schief und hört zu. Dabei vergisst es, den Mund zuzumachen.
- **Teile (6 Modelle, 14 Stück ohne Augen, bis 3.200 Dreiecke):** Kopf mit Rumpf, Unterkiefer, Schwanz vorn, Schwanz hinten mit Saum, Kiemenast ×6, Bein ×4.
- **Blender:** Flossensaum aus der Rückenlinie herausziehen, nicht aufsetzen. Kiemenast als flache Feder mit 6 Zacken, Drehpunkt am Kopf.

### Noctulip (`noctulip`), episch, nur nachts
- **Bauplan:** Krabbler, Pflanzentier auf Wurzelfüßen. 1,9 breit, 2,5 hoch, 1,9 lang.
- **Schattenriss:** Langer, gebogener Hals mit einer geschlossenen Knospe. Offen: fünf dicke Lappen um ein leuchtendes Herz.
- **Anatomie:** Halb Tier, halb Pflanze. Unten ein Bündel aus sechs Wurzelfüßen, darauf ein biegsamer Stiel. Der Kopf besteht aus fünf ledrigen Lappen, dahinter liegen die Lichtorgane, mit denen es Nachtfalter anlockt.
- **Augen:** E7, fünf Punkte, je einer zwischen den Lappen.
- **Farben:** `#4B3050` Lappen außen · `#3D5A3E` Stiel · `#8A6A3C` Wurzelfüße · `#CFE88A` Leuchtherz (Signal)
- **Bewegung:** Gleitet auf den Wurzeln, ohne zu schwanken. Mit der Dunkelheit öffnet es die Lappen einzeln nacheinander.
- **Neugierig:** Neigt den Hals und öffnet einen Lappen mehr. **Scheu:** Alle Lappen schließen sich, nur ein Lichtspalt bleibt.
- **Sympathie:** Es gähnt mit dem ganzen Kopf. Nachtfalter sitzen auf ihm, und es hält für sie still.
- **Teile (6 Modelle, 15 Stück ohne Augen, bis 4.000 Dreiecke):** Stiel unten, Stiel oben, Kopfkelch, Leuchtherz (N), Lappen ×5, Wurzelfuß ×6.
- **Blender:** Lappen dick (0,08 Studs Rand) und außen rau, innen glatt. Drehpunkt am Kelch. Prüfen, dass geschlossene Lappen sich überlappen und kein Licht flackert.

### Pearlo (`pearlo`), episch
- **Bauplan:** Krabbler, Muschelträger, vier Beine, zwei Putzarme. 2,4 breit, 2,4 hoch, 2,2 lang.
- **Schattenriss:** Halb offene, schief getragene Muschel auf vier dünnen Beinen, in der Mitte ein heller Punkt.
- **Anatomie:** Ein Krebstier, das mit einer großen Doppelschale verwachsen ist. Innen liegt ein Leuchtorgan, das es mit Kalk überzieht: die Perle. Zwei Arme enden in Bürsten statt Scheren.
- **Augen:** E6, zwei lange Stiele, die über den Schalenrand spähen.
- **Farben:** `#5C5A45` Schale außen · `#E2D6BF` Schale innen · `#6E9FA3` Perlmuttrand · `#FFE9B0` Perle (Signal)
- **Bewegung:** Geht seitlich und setzt die Beine sehr genau. Bleibt oft stehen und putzt die Perle mit kreisenden Bürsten.
- **Neugierig:** Die Schale öffnet sich weiter, das Licht fällt auf dich. **Scheu:** Schale zu, die Stiele rutschen als Letztes hinein.
- **Sympathie:** Sein Stolz. Es dreht sich so, dass du die Perle gut siehst.
- **Teile (5 Modelle, 9 Stück ohne Augen, bis 4.000 Dreiecke):** Schale unten mit Körper, Schale oben, Perle (N), Bein ×4, Bürstenarm ×2.
- **Blender:** Beide Schalen mit deutlichen Wachstumsringen und einem abgebrochenen Eck. Drehpunkt der oberen Schale genau am Schloss hinten.

### Solmellow (`solmellow`), legendär
- **Bauplan:** Schweber, Langarm mit Wärmekragen. 4,2 breit, 3,4 hoch, 2,2 lang.
- **Schattenriss:** Ein Kopf im Kranz aus elf ungleichen Strahlen, zwei sehr lange Arme, nach unten ein spitz zulaufender Körper.
- **Anatomie:** Verwandt mit einem Faultier, aber ohne Beine. Der Kragen aus dicken Hautstrahlen sammelt tagsüber Sonne, die warme Luft darunter trägt es. Dichtes Fell an Brust und Armen, drei lange, stumpfe Finger.
- **Augen:** E2, ruhig, tief unter einer Fellbraue.
- **Farben:** `#6A3B20` Fell · `#D8902E` Strahlen · `#F3C566` Strahlenspitzen · `#FFC65A` Brust und Kragenadern (Signal)
- **Bewegung:** Schwebt langsam, die Arme hängen und schwingen nach. Alle Strahlen atmen: auf beim Einatmen, zu beim Ausatmen.
- **Neugierig:** Breitet die Arme aus und lässt sich sinken, die Luft wird warm (Flimmern, Funken). **Scheu:** Verschränkt die Arme vor der Brust, der Kragen schließt sich.
- **Sympathie:** Nichts an ihm ist hastig. Kleine Tiere wärmen sich an ihm, es rückt dann ein Stück.
- **Teile (8 Modelle, 19 Stück ohne Augen, bis 6.000 Dreiecke):** Kopf, Rumpf mit Schweif, Brustglut (N), Strahl lang ×6, Strahl kurz ×5, Oberarm ×2, Unterarm mit Hand ×2, Unterkiefer.
- **Blender:** Strahlen ungleich lang und leicht verdreht, nie wie ein gezeichneter Stern. Fell als große, geschichtete Büschel im Netz. Arme aus zwei Teilen, damit die Umarmung schließt.

## 8. Pink Dunes

Sand in Lachs und Ocker, dunkler Basalt. Alles spart Wasser und Kraft: große Ohren, Schirme, Panzer, Leben unter dem Sand. Fast kein Grün, darum fällt es bei Palmoo auf.

### Sandoo (`sandoo`), gewöhnlich
- **Bauplan:** Gräber, Sandwurm, steht senkrecht. 0,9 breit, 1,8 hoch, 1,2 lang.
- **Schattenriss:** Ein gebogenes Rohr, das aus dem Boden ragt, oben ein flacher Schaufelkopf.
- **Anatomie:** Man sieht nur das vordere Drittel. Ringe aus fester Haut, zwei kleine Grabflossen am Hals, der Kopf ist unten hart und schiebt Sand. Der Rest bleibt unter der Erde.
- **Augen:** E1, oben auf dem Kopf, mit klarem Lid gegen Sand.
- **Farben:** `#C48C62` Haut · `#98603F` Ringe · `#E2BC92` Schaufel · `#D4533A` Halslappen (Signal)
- **Bewegung:** Taucht ruckartig auf, schaut, taucht ab und kommt woanders wieder heraus. Dazwischen wandert ein kleiner Hügel.
- **Neugierig:** Wächst ein Stück höher und biegt sich zu dir. **Scheu:** Sinkt, bis nur noch Kopf und Augen im Sand liegen.
- **Sympathie:** Es taucht oft in die falsche Richtung blickend auf und dreht sich dann um.
- **Teile (5 Modelle, 6 Stück ohne Augen, bis 1.500 Dreiecke):** Kopf mit Schaufel, Hals, Rohr, Grabflosse ×2, Sandkranz.
- **Blender:** Rohr nach unten offen und 1 Stud länger als sichtbar. Der Sandkranz ist ein eigenes, flaches Teil in Bodenfarbe und verdeckt den Schnitt.

### Pebbo (`pebbo`), gewöhnlich
- **Bauplan:** Krabbler, Kugelassel, sechs Beine. 1,7 breit, 1,7 hoch, 2,2 lang.
- **Schattenriss:** Zu: ein flacher, schiefer Kiesel. Offen: ein gebänderter Buckel mit kurzem, stumpfem Kopf.
- **Anatomie:** Fünf breite Rückenplatten, die sich übereinanderschieben. Außen sehen sie aus wie Stein, sind aber weich wie dickes Leder. Sechs kurze Beine, zwei Fühler, die wie Kies aussehen.
- **Augen:** E1, winzig, unter der ersten Platte.
- **Farben:** `#6E6661` Platten · `#8F857C` Plattenkanten · `#DDBB9F` Haut · `#D8963A` Haut zwischen den Platten (Signal)
- **Bewegung:** Läuft in kurzen Stößen. Bei Gefahr rollt es sich ein und kullert den Hang hinab, dann wartet es.
- **Neugierig:** Eine Platte hebt sich, die Fühler tasten heraus. **Scheu:** Klappt zu und ist ein Stein.
- **Sympathie:** Es glaubt, man sehe es nicht, auch wenn es mitten auf dem Weg liegt.
- **Teile (5 Modelle, 15 Stück ohne Augen, bis 2.000 Dreiecke):** Kopf, Platte ×5, Bauch, Bein ×6, Fühler ×2.
- **Blender:** Alle fünf Platten aus einem Stück, nur verschieden groß. Im eingerollten Zustand muss eine geschlossene Form entstehen, das zuerst mit Grauformen testen.

### Breezlo (`breezlo`), gewöhnlich
- **Bauplan:** Schweber, Schirmflieger. 1,6 breit, 1,8 hoch, 1,6 lang.
- **Schattenriss:** Schirm aus feinen Speichen, darunter an einem Stiel ein kleiner Körper mit Hakenfüßen.
- **Anatomie:** Es wiegt fast nichts. Die Speichen sind steife Federn und stehen aus einem Knopf am Rücken. Der Körper ist hohl, vier Hakenfüße halten sich an Gras und Fels fest. Kein Hals.
- **Augen:** E1, seitlich, blicken nach unten.
- **Farben:** `#E6D8BF` Speichen · `#9E5843` Körper · `#5B3A35` Haken · `#F26A2A` Speichenspitzen (Signal)
- **Bewegung:** Lässt sich treiben, landet, hält sich fest und wartet auf die nächste Böe. Bei Windstille läuft es mit dem Schirm wie mit einem Regenschirm.
- **Neugierig:** Senkt den Schirm wie einen Hut und pendelt heran. **Scheu:** Klappt den Schirm zu und krallt sich fest.
- **Sympathie:** Es niest, und davon fliegt es weg. Danach kommt es zu Fuß zurück.
- **Teile (3 Modelle, 17 Stück ohne Augen, bis 1.700 Dreiecke):** Körper mit Stiel, Speiche ×12, Hakenfuß ×4.
- **Blender:** Zwölf gleiche Speichen, jede ein flacher, gebogener Streifen mit gefiederter Spitze. Drehpunkt am Knopf, damit der Schirm auf- und zuklappt.

### Palmoo (`palmoo`), ungewöhnlich
- **Bauplan:** Läufer, Höckertier, vier Beine. 1,6 breit, 2,3 hoch, 3,0 lang.
- **Schattenriss:** Schwerer Vierbeiner mit gesenktem Kopf, aus dem Nackenhöcker wächst ein Fächer aus sechs Wedeln.
- **Anatomie:** Der Höcker speichert Wasser, darin wurzeln die Wedel. Sie sind Teil des Tiers und klappen in der Mittagshitze über den Rücken. Rüsselartige Oberlippe, breite Sohlen, dicke Knie.
- **Augen:** E2, mit langen, sandigen Lidfalten statt Wimpern.
- **Farben:** `#AE744D` Fell · `#D8B68C` Höcker und Bauch · `#6B4532` Beine und Schnauze · `#8FA657` junge Wedel (Signal)
- **Bewegung:** Passgang: links beide, dann rechts beide Beine. Die Wedel wippen nach. Steht zum Dösen im eigenen Schatten.
- **Neugierig:** Hebt den Kopf und biegt einen Wedel zur Seite. **Scheu:** Lässt alle Wedel als Vorhang vor das Gesicht fallen.
- **Sympathie:** Es stellt sich so, dass sein Schatten auch auf dich fällt.
- **Teile (6 Modelle, 13 Stück ohne Augen, bis 2.800 Dreiecke):** Rumpf mit Höcker, Hals mit Kopf, Wedel ×6, Bein vorn ×2, Bein hinten ×2, Schwanz.
- **Blender:** Wedel mit gerolltem Rand und zwei Schlitzen, nie als flaches Blatt. Hals als eigenes Teil, tief in den Rumpf gesteckt.

### Boldozy (`boldozy`), ungewöhnlich
- **Bauplan:** Läufer, Panzergänger, vier Säulenbeine. 2,6 breit, 2,3 hoch, 3,2 lang.
- **Schattenriss:** Schiefer, geschichteter Felsbuckel mit Überhang vorn. Nur vier Stumpfbeine und ein Kinn verraten das Tier.
- **Anatomie:** Auf dem Rücken wächst jedes Jahr eine Schicht Sinter, die ältesten sind verwittert und tragen Flechten. Kurzer Hals mit Hautfalten, breites, zahnloses Maul, Beine wie bei einer Landschildkröte.
- **Augen:** E5, schwere Lider, meist nur ein Spalt offen.
- **Farben:** `#8D5D4D` Schicht 1 · `#BD8B70` Schicht 2 · `#413736` Haut · `#E3AA45` Iris und Flechten (Signal)
- **Bewegung:** Ein Schritt alle zwei Sekunden, nach jedem Schritt überlegt es. Sand rieselt von der Kante.
- **Neugierig:** Ein Lid geht ganz auf. Dann das zweite. **Scheu:** Senkt sich ab, bis der Panzer den Boden berührt.
- **Sympathie:** Seine unendliche Geduld. Auf dem Rücken nisten kleinere Tiere.
- **Teile (4 Modelle, 7 Stück ohne Augen, bis 2.600 Dreiecke):** Panzer, Kopf mit Hals, Unterkiefer, Bein ×4.
- **Blender:** Panzer aus gestapelten, versetzten Schichten fuseln, Bruchkanten an einer Seite. Wenig Teile, dafür das Netz in die Kanten stecken.

### Fennip (`fennip`), selten
- **Bauplan:** Hüpfer, Springmaus-Typ, zwei Beine. 1,7 breit, 2,2 hoch, 2,4 lang.
- **Schattenriss:** Zwei Ohrsegel, größer als der Körper, lange Springbeine, dünner Schwanz mit dunkler Quaste.
- **Anatomie:** Leichter Körper, winzige Vorderpfoten, sehr lange Hinterfüße mit Haarsohlen gegen heißen Sand. Die Ohren sind aus drei Falten gebaut, kühlen das Blut und drehen sich einzeln.
- **Augen:** E1, groß für ein Nachttier, aber dunkel und ohne Glanzpunkte.
- **Farben:** `#D9B27C` Fell · `#EAD5B4` Bauch · `#5A3B30` Quaste und Füße · `#B2463A` Ohrinnenseite (Signal)
- **Bewegung:** Steht still, nur ein Ohr dreht sich. Dann drei schnelle Haken, der Schwanz steuert gegen.
- **Neugierig:** Beide Ohren zeigen nach vorn, es richtet sich auf die Zehen auf. **Scheu:** Rollt die Ohren zu Röhren und legt sie an.
- **Sympathie:** Man sieht an den Ohren, was es denkt. Eines hört dir zu, das andere sucht schon den nächsten Snack.
- **Teile (7 Modelle, 11 Stück ohne Augen, bis 3.000 Dreiecke):** Rumpf mit Kopf, Ohr ×2, Vorderpfote ×2, Oberschenkel ×2, Fuß ×2, Schwanz vorn, Schwanzquaste.
- **Blender:** Ohren als gewölbte Schale mit drei Falten und gemalten Adern. Der rechte und linke Fuß dürfen dasselbe Modell sein, wenn er in sich gerade ist.

### Kitelo (`kitelo`), selten
- **Bauplan:** Flieger, Gleiter mit Flughaut. 4,4 breit, 2,4 hoch, 2,6 lang.
- **Schattenriss:** Eine Raute im Wind, die Ecken sind vier Pfoten, daran ein langer Schwanz mit drei Steuerblättern.
- **Anatomie:** Flacher Körper, zwischen Vorder- und Hinterbeinen eine feste Flughaut mit vier Fingerstreben. Kurzer, spitzer Kopf mit Nasenfurche für Windrichtung. An Felsen klettert es mit gefalteter Haut.
- **Augen:** E3, seitlich, mit dunklem Strich dahinter.
- **Farben:** `#AE4430` Rücken · `#E2BD87` Unterseite · `#3B2B2D` Streben und Rand · `#4AA9A6` Steuerblätter (Signal)
- **Bewegung:** Hängt fast still in der Böe, kippt über eine Ecke und schießt weg. Nach der Landung schüttelt es die Haut aus.
- **Neugierig:** Gleitet einen engen Kreis um dich. **Scheu:** Faltet sich zusammen und klebt flach am Fels.
- **Sympathie:** Reiner Übermut. Es fliegt dieselbe Kurve noch einmal, wenn sie gut war.
- **Teile (5 Modelle, 9 Stück ohne Augen, bis 3.000 Dreiecke):** Rumpf mit Kopf, Flughaut vorn ×2, Flughaut hinten ×2, Schwanz, Steuerblatt ×3.
- **Blender:** Flughaut leicht gewölbt modellieren, mit dickem Rand. Teilung genau an der mittleren Strebe, damit die Naht wie eine Falte wirkt.

### Melodune (`melodune`), episch
- **Bauplan:** Läufer, Sechsbeiner, flach, mit Rückenpfeifen. 1,8 breit, 2,6 hoch, 5,0 lang.
- **Schattenriss:** Langes, niedriges Tier, auf dem Rücken sieben Röhren, die zur Mitte hin höher werden.
- **Anatomie:** Sandskink mit sechs kurzen Beinen und glatten Schuppen. Die Röhren sind hohle Rückenstacheln mit Mundloch. Es drückt Luft hindurch, jede hat ihren Ton. Kiellose Schnauze zum Eintauchen in den Sand.
- **Augen:** E3, klein, mit klarem Lid.
- **Farben:** `#BD7466` Schuppen · `#E3CFB0` Röhren · `#6F3F40` Flanke · `#56C9BD` Glut in den Röhren (Signal)
- **Bewegung:** Schwimmt mehr durch den Sand, als dass es läuft. Zum Singen bleibt es stehen, stellt die Röhren auf und wiegt sich.
- **Neugierig:** Die Röhren richten sich auf, ein leiser Akkord. **Scheu:** Röhren klappen nach hinten, es sinkt bis zur Schulter in den Sand.
- **Sympathie:** Es wartet nach jedem Lied auf die Antwort der Düne.
- **Teile (8 Modelle, 24 Stück ohne Augen, bis 4.200 Dreiecke):** Kopf, Rumpf vorn, Rumpf hinten, Schwanz, Röhre groß ×3, Röhre klein ×4, Röhrenglut (N) ×7, Bein ×6.
- **Blender:** Röhren innen wirklich hohl (Tiefe 0,3 Studs), darin eine kleine Neonscheibe. Rumpf in zwei Teilen für die Schlängelbewegung.

### Duskaboo (`duskaboo`), episch, nur nachts
- **Bauplan:** Flieger, Mantelflieger. 4,6 breit, 2,6 hoch, 1,4 lang.
- **Schattenriss:** Ruhend ein schmaler, dunkler Kegel. Offen ein breiter Umhang mit zwei leuchtenden Augenflecken.
- **Anatomie:** Fledermausartig, aber der Mantel wächst rund um den Hals. Zwei lange Fingerstreben je Seite, unten Greiffüße. Die Flecken auf der Innenseite sind Leuchtzellen und täuschen ein großes Tier vor.
- **Augen:** E4, zwei, mit schmalem bernsteinfarbenem Ring.
- **Farben:** `#3F2E4B` Mantel außen · `#9C4E57` Mantel innen · `#221A2C` Gesicht · `#FFC46E` Augenflecken (Signal)
- **Bewegung:** Geht aufrecht mit geschlossenem Mantel, öffnet ihn plötzlich, schließt ihn wieder. Fliegt mit weichen, langsamen Schlägen.
- **Neugierig:** Der Mantel öffnet sich einen Spalt, ein Auge schaut heraus. **Scheu:** Wickelt sich ein, bis nur noch der Kegel dasteht.
- **Sympathie:** Sein Versteckspiel. Es wartet auf deine Reaktion und öffnet den Mantel dann noch einmal.
- **Teile (6 Modelle, 11 Stück ohne Augen, bis 4.200 Dreiecke):** Körper mit Kopf, Ohr ×2, Mantel oben ×2, Mantel unten ×2, Augenfleck (N) ×2, Fuß ×2.
- **Blender:** Zwei Haltungen prüfen: Kegel und offen. Mantelteile überlappen wie Fächer. Rand unregelmäßig gebuchtet.

### Mirajoo (`mirajoo`), legendär
- **Bauplan:** Läufer, Hochbeiniger Wüstenläufer. 1,6 breit, 3,5 hoch, 3,8 lang.
- **Schattenriss:** Schlankes, hohes Tier mit zwei nach hinten gebogenen Segelhörnern. Die Beine werden nach unten so dünn, dass es zu schweben scheint.
- **Anatomie:** Antilopenartig, langer Hals, schmaler Kopf. Zwischen den Hörnern spannt sich je ein Segel aus glasigen Schuppen. Das Fell besteht aus kleinen Spiegelplättchen, die den Himmel und den Sand zurückwerfen.
- **Augen:** E2, dunkel, ruhig, weit seitlich.
- **Farben:** `#DFC7A2` Fell · `#4A9A9C` Spiegelschuppen · `#BC6038` Beine und Rückenlinie · `#BFF3EA` Hornsegel (Signal)
- **Bewegung:** Geht ohne Geräusch und ohne Staub, die Füße berühren den Boden nie ganz. Bleibt oft stehen, als wäre es ein Bild.
- **Neugierig:** Senkt den Hals, die Segel fangen Licht und werfen Flecken auf den Sand. **Scheu:** Dreht sich schmal zu dir und ist fast unsichtbar. Dann steht es ein Stück weiter links.
- **Sympathie:** Es prüft, ob du echt bist, genau wie du es bei ihm tust.
- **Teile (7 Modelle, 14 Stück ohne Augen, bis 6.000 Dreiecke):** Rumpf, Hals, Kopf, Horn mit Segel ×2, Oberbein ×4, Unterbein ×4, Schwanz.
- **Blender:** Kein halb durchsichtiges Material. Das Verschwinden kommt aus Verjüngung und einem Farbverlauf zur Sandfarbe. Spiegelschuppen als eigenes Teil nur auf dem Rücken testen (Reflectance höchstens 0,2).

### Razkorn (`razkorn`), mythisch, nur nachts
- **Bauplan:** Läufer, Knöchelgänger, schwer. 4,6 breit, 4,0 hoch, 6,0 lang.
- **Schattenriss:** Hohe Schultern mit einer Krone aus abgebrochenen Basaltsäulen, abfallender Rücken, der Kopf hängt tief davor.
- **Anatomie:** Haut aus sechseckigen Basaltplatten, dazwischen glühende Fugen. Lange Arme, auf deren Knöcheln es geht, kurze Hinterbeine, schwerer Schwanz mit Steinkeule. Kein sichtbares Maul, nur eine Fuge.
- **Augen:** E8, vier schmale Glutspalten, zwei je Seite.
- **Farben:** `#211C21` Platten · `#4B3B3D` Bruchkanten · `#7A2E22` heiße Ränder · `#FF5A2E` Fugen und Augen (Signal)
- **Bewegung:** Sehr langsam, vollkommen lautlos. Der Wind an den Felsen hört auf, wenn es kommt. Beim Stehenbleiben sinkt es ein und ist ein Fels unter Felsen.
- **Neugierig:** Die Fugen werden heller, der Kopf dreht sich, der Körper nicht. **Scheu:** Es wird nicht scheu, es erstarrt: Die Glut erlischt bis auf einen Spalt.
- **Sympathie:** Respekt statt Niedlichkeit. Es geht um kleine Tiere herum und setzt die Hand daneben ab.
- **Teile (9 Modelle, 13 Stück ohne Augen, bis 9.000 Dreiecke):** Schulterblock mit Säulen, Hinterkörper, Kopf, Fugenglut (N) ×2, Oberarm ×2, Unterarm mit Knöchel ×2, Hinterbein ×2, Schwanz, Keule.
- **Blender:** Säulen wirklich sechseckig, verschieden hoch gebrochen. Harte Kanten sind hier Absicht und kommen nur bei den drei mythischen Arten vor. Fugen als eigenes Netz leicht unter der Oberfläche.

## 9. Crystal Hollow

Dunkler Schiefer, Licht nur aus Kristallen und Tieren. Die meisten hören und tasten besser, als sie sehen. Hier leuchtet fast jede Art, aber jede an einer anderen Stelle.

### Prizzle (`prizzle`), gewöhnlich
- **Bauplan:** Hüpfer, Schrecke mit Rückenprisma. 1,2 breit, 1,8 hoch, 2,4 lang.
- **Schattenriss:** Die Knie stehen höher als der Rücken, darüber ein dreieckiges, klares Rückensegel.
- **Anatomie:** Sechs Beine, das hintere Paar sehr lang. Auf dem Rücken wächst ein Prisma aus klarem Chitin, das Licht zerlegt. Lange, geknickte Fühler, kurzer Kopf mit Kauzangen.
- **Augen:** E7, zwei Bögen aus je sechs Punkten.
- **Farben:** `#434E68` Panzer · `#8A93A8` Beine · `#232A3C` Kopf · `#C4EEF2` Prisma (Signal)
- **Bewegung:** Putzt das Prisma mit den Vorderbeinen, stellt sich ins Licht und springt dann ohne Anlauf. Wo es sitzt, wandert ein kleiner Regenbogen über die Wand.
- **Neugierig:** Kippt das Prisma, bis der Lichtfleck auf dir liegt. **Scheu:** Legt das Prisma flach und zieht die Knie an.
- **Sympathie:** Es jagt seinem eigenen Lichtfleck nach.
- **Teile (6 Modelle, 12 Stück ohne Augen, bis 2.000 Dreiecke):** Rumpf mit Kopf, Prisma, Sprungbein oben ×2, Sprungbein unten ×2, Laufbein ×4, Fühler ×2.
- **Blender:** Prisma facettiert und deckend, helle Farbe mit gemalten Kanten. Der Regenbogenfleck ist ein Effekt im Spiel und gehört nicht ins Modell.

### Glintle (`glintle`), gewöhnlich
- **Bauplan:** Hüpfer, Einäugiger Federfuß. 1,1 breit, 1,7 hoch, 1,5 lang.
- **Schattenriss:** Ein Komma: oben ein einziges großes Auge, unten ein aufgerollter Springschwanz.
- **Anatomie:** Kein Arm, kein Bein. Der Schwanz ist eine Muskelspirale und zugleich Fuß. Das Auge nimmt den halben Kopf ein und hat drei Lidblätter, die sich wie eine Blende schließen.
- **Augen:** E4, nur eines, mit drei Lidblättern (Ausnahme bei der Größe: 40 % der Höhe).
- **Farben:** `#25406B` Haut · `#8397BE` Bauch · `#1A2140` Schwanzspitze · `#A6E07C` Iris (Signal)
- **Bewegung:** Federt auf der Stelle, um besser zu sehen, dann ein hoher Sprung nach oben. Zwinkert Lichtern zu und wartet auf Antwort.
- **Neugierig:** Die Blende geht ganz auf, es wippt höher. **Scheu:** Die Blende schließt sich, die Spirale zieht sich zusammen.
- **Sympathie:** Ein Auge, und trotzdem weiß man immer, was es fühlt.
- **Teile (6 Modelle, 8 Stück ohne Augen, bis 1.700 Dreiecke):** Kopf, Auge, Lidblatt ×3, Bauch, Spirale oben, Spirale unten.
- **Blender:** Eigenes großes Auge statt Baukasten. Iris mit gemalten Strahlen, Pupille leicht vertieft. Spirale in zwei Teilen, die sich ineinander schieben.

### Fungloo (`fungloo`), gewöhnlich
- **Bauplan:** Läufer, Zweibeiner mit Stützarmen. 2,0 breit, 1,9 hoch, 1,6 lang.
- **Schattenriss:** Ein breiter, schief sitzender Pilzhut mit einem zweiten am Rand, darunter zwei lange Arme bis zum Boden.
- **Anatomie:** Höhlentier in Symbiose mit einem Pilz, der aus seinem Rücken wächst und den Kopf überragt. Kurze Beine, lange Grabarme, statt Haaren hängen Lamellen wie ein Bart herab. Es füttert den Pilz mit Moos.
- **Augen:** E1, klein, tief im Schatten der Lamellen.
- **Farben:** `#6A4238` Hut · `#B5AE9F` Haut · `#7C6A5C` Arme · `#45C9B8` Lamellen (Signal)
- **Bewegung:** Geht auf den Fingerknöcheln wie ein kleiner Gorilla. Bleibt stehen und kratzt Moos von der Wand.
- **Neugierig:** Schiebt den Hut mit einer Hand hoch und schaut darunter hervor. **Scheu:** Setzt sich, der Hut sinkt bis zum Boden.
- **Sympathie:** Es trägt den Pilz nicht als Schmuck, es kümmert sich um ihn.
- **Teile (6 Modelle, 8 Stück ohne Augen, bis 2.000 Dreiecke):** Rumpf mit Gesicht, Hut groß, Hut klein, Lamellenkranz (N), Arm ×2, Bein ×2.
- **Blender:** Hut außen rissig und wellig, nie halbkugelig. Lamellen als ein Kranz aus dünnen Keilen, nur die Kanten leuchten.

### Chimbo (`chimbo`), ungewöhnlich
- **Bauplan:** Schweber, Glasglocke mit Klangstäben. 1,3 breit, 2,1 hoch, 1,3 lang.
- **Schattenriss:** Hohe, schmale Glocke, darunter fünf steife Stäbe in verschiedener Länge.
- **Anatomie:** Die Glocke ist eine dünne, harte Schale mit Rippen, darin der weiche Körper. Es schwebt mit Pumpstößen. Die Stäbe sind Kalknadeln, die aneinanderschlagen. Ein kurzer Klöppel dient als Greifarm.
- **Augen:** E7, acht Punkte rund um den Glockenrand.
- **Farben:** `#647D9C` Schale · `#3C4A66` Rippen · `#D0E5EC` Stäbe · `#8E68D6` Innenkörper (Signal)
- **Bewegung:** Steigt mit einem Stoß, sinkt langsam, die Stäbe schwingen nach. Bei Zugluft klingt die ganze Gruppe.
- **Neugierig:** Kommt in kleinen Stößen näher, ein Ton nach dem anderen. **Scheu:** Zieht die Stäbe in die Glocke und verstummt.
- **Sympathie:** Zwei Tiere stimmen sich aufeinander ein, bis der Klang passt.
- **Teile (5 Modelle, 8 Stück ohne Augen, bis 2.400 Dreiecke):** Glocke, Innenkörper (N), Stab lang ×2, Stab kurz ×3, Klöppel.
- **Blender:** Glocke deckend, mit fünf offenen Schlitzen, durch die man den Innenkörper sieht. So braucht es keine Durchsichtigkeit.

### Flapsi (`flapsi`), ungewöhnlich
- **Bauplan:** Flieger, Drehflügler, drei Blätter. 3,0 breit, 2,1 hoch, 3,0 lang.
- **Schattenriss:** Ein Y aus drei langen Flügeln, darunter hängt ein kleiner Körper mit gefalteter Nase.
- **Anatomie:** Es fliegt wie ein Ahornsamen. Die drei Flügel sitzen auf einem drehbaren Halsring, der Körper bleibt ruhig. Zwei Greiffüße zum Kopfüberhängen, blattförmige Nase zum Orten.
- **Augen:** E1, sehr klein, es hört besser, als es sieht.
- **Farben:** `#3D3654` Körper · `#877BA8` Flügel · `#221D33` Flügelspitzen · `#DB5E76` Nasenblatt (Signal)
- **Bewegung:** Schraubt sich hinauf, sinkt trudelnd. Nach zu vielen Runden taumelt es beim Landen und hält sich irgendwo fest.
- **Neugierig:** Kreist enger, das Nasenblatt zittert. **Scheu:** Hängt sich kopfüber hin und faltet die Flügel zu einer Knospe.
- **Sympathie:** Ihm ist nach jedem Flug schwindelig, und es startet sofort wieder.
- **Teile (5 Modelle, 8 Stück ohne Augen, bis 2.400 Dreiecke):** Körper, Halsring, Flügel ×3, Nasenblatt, Fuß ×2.
- **Blender:** Halsring als eigener Drehpunkt genau in der Mitte. Flügel mit dicker Vorderkante, dünner, welliger Hinterkante.

### Opalou (`opalou`), selten
- **Bauplan:** Krabbler, Kriecher mit Turmgehäuse. 1,4 breit, 2,3 hoch, 3,0 lang.
- **Schattenriss:** Ein schief stehender, spitzer Schneckenturm auf einem langen, flachen Fuß.
- **Anatomie:** Muskelfuß mit gewelltem Saum, vier Fühler, zwei davon mit Augen. Das Gehäuse hat sechs Windungen, jede jüngere ist glatter und farbiger. Eine Spitze ist abgebrochen und verheilt.
- **Augen:** E6, zwei Stielaugen.
- **Farben:** `#22505C` Gehäuse · `#5C6374` Fuß · `#7E6BC8` Opalflecken · `#E08A5C` Opalfeuer an der Mündung (Signal)
- **Bewegung:** Gleitet in einer langen Welle durch den Fuß. Der Turm neigt sich in jeder Kurve ein wenig zu spät.
- **Neugierig:** Alle vier Fühler strecken sich, das Opalfeuer wandert die Windungen hinauf. **Scheu:** Zieht sich zurück, die Mündung schließt mit einem Deckel.
- **Sympathie:** Es kehrt um, wenn es merkt, dass du nicht mitkommst.
- **Teile (5 Modelle, 8 Stück ohne Augen, bis 3.000 Dreiecke):** Fuß vorn mit Kopf, Fuß hinten, Gehäuse, Mündungsglut (N), Fühler ×4.
- **Blender:** Gehäuse als Spirale mit echter Naht. Der Farbwechsel ist ein langsamer Wechsel der Teilfarbe, die gemalten Flecken bleiben.

### Lumello (`lumello`), selten
- **Bauplan:** Gräber, Leuchtraupe am Faden. 0,8 breit, 2,3 hoch, 2,6 lang.
- **Schattenriss:** Ein hängender Bogen aus sechs prallen Gliedern an einem Faden, jedes mit einer Laterne am Bauch.
- **Anatomie:** Raupe mit kurzen Greiffüßen an den vorderen drei Gliedern. Am Bauch jedes Glieds ein Leuchtorgan hinter einer Hautblende. Am Schwanz spinnt sie den Faden, an dem sie sich ablässt.
- **Augen:** E1, drei je Seite, winzig.
- **Farben:** `#24403D` Haut · `#4E6E62` Glieder oben · `#B9A77C` Kopfkapsel · `#6CEBAE` Bauchlaternen (Signal)
- **Bewegung:** Spannt sich wie eine Raupe über Stein, seilt sich ab, pendelt. Die Laternen gehen von vorn nach hinten an.
- **Neugierig:** Lässt sich auf Augenhöhe herab und macht alle Laternen an. **Scheu:** Blenden zu, sie rollt sich am Faden nach oben.
- **Sympathie:** Sie leuchtet dir den Boden vor den Füßen aus, nicht sich selbst.
- **Teile (5 Modelle, 19 Stück ohne Augen, bis 3.000 Dreiecke):** Kopf, Glied ×5, Endglied mit Fadendrüse, Laterne (N) ×6, Greiffuß ×6.
- **Blender:** Ein Glied modellieren, fünfmal verwenden, je 6 % kleiner. Der Faden ist ein Beam im Spiel und kein Netz.

### Quartzel (`quartzel`), episch
- **Bauplan:** Hüpfer, Klettertier, vier Beine. 1,2 breit, 2,6 hoch, 2,6 lang.
- **Schattenriss:** Kompakte Kletterziege mit zwei parallelen Kristallhörnern, die nach vorn zeigen, und Kristallhufen.
- **Anatomie:** Kurzer, starker Körper, steile Schultern, sehr bewegliche Fesseln. Hörner, Hufe und eine Schulterplatte bestehen aus Quarz, der langsam nachwächst. Dichtes, kurzes Fell.
- **Augen:** E2, seitlich, hell.
- **Farben:** `#5D5678` Fell · `#BFB9CE` Bauch und Fesseln · `#34304A` Schnauze · `#7ADDEB` Hörner und Hufe (Signal)
- **Bewegung:** Steht mit allen vier Hufen auf einem Punkt, prüft, springt. Jeder Aufprall gibt einen Ton und einen Lichtring.
- **Neugierig:** Kommt einen Kristall näher und scharrt mit dem Huf. **Scheu:** Zwei Sprünge nach oben, dann schaut es herunter.
- **Sympathie:** Es springt schwierige Wege zweimal, offenbar weil es sie mag.
- **Teile (7 Modelle, 14 Stück ohne Augen, bis 4.200 Dreiecke):** Rumpf, Hals mit Kopf, Horn (N) ×2, Schulterplatte, Oberbein ×4, Unterbein mit Huf ×4, Schwanz.
- **Blender:** Fell weich, Kristall facettiert, dazwischen eine klare Grenze mit dunklem Rand. Nur die Hornspitzen leuchten.

### Starloom (`starloom`), episch, nur nachts
- **Bauplan:** Krabbler, Fadenweber, acht Beine. 3,6 breit, 2,8 hoch, 3,0 lang.
- **Schattenriss:** Kleiner Spindelkörper in der Mitte von acht hohen, dünnen Beinbögen, zwischen den Hinterbeinen ein Netzsegel.
- **Anatomie:** Der Körper ist länglich und dicht behaart, kein runder Hinterleib. Beine mit weichen Tastpolstern. Die Spinndrüse sitzt oben. Der Faden speichert Licht. Vorn zwei kurze Taster, die wie Hände arbeiten.
- **Augen:** E7, sechs Punkte im Halbkreis, warm statt rot.
- **Farben:** `#20264D` Körper · `#46558F` Beinringe · `#8F99C4` Tastpolster · `#FFEFAE` Faden und Netz (Signal)
- **Bewegung:** Geht sehr langsam und setzt jedes Bein einzeln ab. Webt nachts ein Muster und hängt es über kleine, schlafende Tiere.
- **Neugierig:** Hebt die beiden Taster und zeigt dir den Faden. **Scheu:** Zieht alle Beine an und hängt als Spindel am Faden.
- **Sympathie:** Seine Sorgfalt. Die Weichheit der Pfoten und das langsame Tempo nehmen die Angst vor Spinnen.
- **Teile (5 Modelle, 20 Stück ohne Augen, bis 4.400 Dreiecke):** Körper mit Kopf, Bein oben ×8, Bein unten ×8, Taster ×2, Netzsegel (N).
- **Blender:** Beine dicker als bei einer Spinne (mindestens 0,12 Studs), mit Polsterfuß. Netz als breite Streifen mit Lücken modellieren, keine Bildfläche.

### Kaleidoo (`kaleidoo`), legendär
- **Bauplan:** Flieger, Falter mit sechs Flügeln. 5,6 breit, 3,5 hoch, 2,4 lang.
- **Schattenriss:** Eine Rosette aus sechs Flügeln, die sich überlappen, mit zwei farnartigen Fühlern.
- **Anatomie:** Großer Nachtfalter mit pelziger Brust. Jeder Flügel trägt Reihen sechseckiger Schuppen, die einzeln umklappen und eine zweite Farbe zeigen. Langer, eingerollter Rüssel, sechs feine Beine.
- **Augen:** E7, zwei große, facettierte Halbkugeln ohne Pupille.
- **Farben:** `#38242E` Brust · `#3F3591` Schuppen Seite A · `#2AA9BB` Schuppen Seite B · `#EDAE55` Flügelsaum (Signal)
- **Bewegung:** Schlägt langsam und versetzt: oben, Mitte, unten. Alle paar Sekunden läuft eine Welle umklappender Schuppen über die Flügel.
- **Neugierig:** Öffnet alle sechs Flügel, das Muster wandert zu dir. **Scheu:** Klappt die Flügel zusammen, die Rückseite sieht aus wie dunkler Schiefer.
- **Sympathie:** Es ahmt Farben nach, die du trägst.
- **Teile (8 Modelle, 17 Stück ohne Augen, bis 6.500 Dreiecke):** Körper, Fühler ×2, Rüssel, Flügel oben ×2, Flügel Mitte ×2, Flügel unten ×2, Schuppenfeld (N) ×6, Beinbündel.
- **Blender:** Linke und rechte Flügel sind Rückseite und Vorderseite desselben Modells, wenn er beidseitig bemalt ist. Schuppenfelder als eigene Teile, die die Farbe wechseln.

## 10. Frost Lake

Eis, Schnee, heiße Quellen. Dichtes Fell, breite Füße, stromlinienförmige Taucher. Weiß tragen nur wenige, die anderen sind blaugrau, damit sie vor Schnee lesbar bleiben.

### Chillop (`chillop`), gewöhnlich
- **Bauplan:** Läufer, Dampfhocker, zwei Beine, lange Arme. 1,4 breit, 1,8 hoch, 1,4 lang.
- **Schattenriss:** Eine sitzende Birne aus Fell, vorn ein dunkles, freies Gesicht, die Arme um sich selbst geschlungen.
- **Anatomie:** Lebt an den heißen Quellen. Dickes Deckfell mit Reifspitzen, nackte Hände und nacktes Gesicht, die sich im warmen Wasser röten. Kurze Beine, lange Arme, kein Schwanz.
- **Augen:** E1, eng stehend, unter einem Fellwulst.
- **Farben:** `#879DAD` Fell · `#DCE7EB` Reifspitzen · `#5E4048` Gesicht · `#D4664A` Hände (Signal)
- **Bewegung:** Zittert in kurzen Wellen, das schüttelt den Reif ab. Rutscht sitzend näher an alles, was warm ist.
- **Neugierig:** Streckt beide Hände aus, als wärst du ein Feuer. **Scheu:** Zieht die Fellhaube über das Gesicht.
- **Sympathie:** Es teilt den warmen Platz und rückt eng an andere heran.
- **Teile (5 Modelle, 8 Stück ohne Augen, bis 2.100 Dreiecke):** Rumpf mit Fell, Kopf, Arm oben ×2, Arm unten mit Hand ×2, Fuß ×2.
- **Blender:** Fell als 3 Lagen großer Büschel, Reif nur in den Vertexfarben der Spitzen. Arme müssen vor dem Bauch übereinander passen.

### Flurrbo (`flurrbo`), gewöhnlich
- **Bauplan:** Läufer, Marderartiger Roller. 1,0 breit, 1,8 hoch, 2,8 lang.
- **Schattenriss:** Offen ein langer, niedriger Schlauch mit Buckellauf. Eingerollt eine unregelmäßige Schneekugel.
- **Anatomie:** Schlanker Körper mit sehr dichtem Fell, dessen Haken Schnee festhalten. Kurze Beine mit Grabkrallen, spitzer Kopf, runder Fettschwanz als Kissen beim Rollen.
- **Augen:** E1, klein, rund, lebhaft.
- **Farben:** `#D9CDB8` Fell · `#9A8E80` Bauch und Stirn · `#4B5665` Schnauze und Krallen · `#B2543A` Pfoten (Signal)
- **Bewegung:** Läuft im Buckelgalopp, nimmt am Hang Anlauf, rollt sich ein und wird beim Rollen größer. Unten platzt der Schnee ab.
- **Neugierig:** Steht auf den Hinterbeinen und reckt den Hals. **Scheu:** Rollt sich ein, nur ein Ohr steht heraus.
- **Sympathie:** Es läuft den Hang sofort wieder hinauf.
- **Teile (6 Modelle, 9 Stück ohne Augen, bis 2.000 Dreiecke):** Kopf, Rumpf vorn, Rumpf hinten, Schwanz, Bein ×4, Schneemantel.
- **Blender:** Der Schneemantel ist eine eigene Hülle, die nur beim Rollen sichtbar ist und wächst. Der Buckellauf braucht zwei Rumpfteile.

### Mittsy (`mittsy`), gewöhnlich
- **Bauplan:** Läufer, Flugloser Laufvogel mit Halskrause. 1,6 breit, 1,8 hoch, 1,6 lang.
- **Schattenriss:** Ein riesiger, runder Federkragen, oben ein schmaler Kopf mit gebogenem Schnabel, unten zwei feste Füße.
- **Anatomie:** Nestbauer ohne Flügel. Der rote Kragen aus dichten Federn wärmt Hals und Gelege. Mit dem langen, gebogenen Schnabel flicht es Zweige, Moos und verlorene Fäden zu Nestern.
- **Augen:** E4, klein, hellgrau, aufmerksam.
- **Farben:** `#4E637D` Gefieder · `#9FB0BF` Brust · `#D3C5A8` Schnabel und Füße · `#B03A38` Halskrause (Signal)
- **Bewegung:** Geht mit ruckendem Kopf, bleibt stehen, zupft den Kragen zurecht. Sammelt im Gehen Material auf.
- **Neugierig:** Plustert den Kragen auf doppelte Breite. **Scheu:** Der Kopf verschwindet im Kragen.
- **Sympathie:** Es ist sehr eigen mit seinem Kragen und zeigt ihn von allen Seiten.
- **Teile (6 Modelle, 7 Stück ohne Augen, bis 2.200 Dreiecke):** Rumpf, Kragen vorn, Kragen hinten, Hals mit Kopf, Bein ×2, Schwanzfedern.
- **Blender:** Kragen in zwei Hälften, die über die Größe aufplustern. Federn als Schichten von breiten Zungen, Rand unregelmäßig.

### Plungo (`plungo`), ungewöhnlich
- **Bauplan:** Schwimmer, Stoßtaucher. 1,8 breit, 2,1 hoch, 3,0 lang.
- **Schattenriss:** Ein Geschoss mit Helmplatte, seitlich zwei angelegte Flossen, hinten ein Kreuz aus vier Schwanzflossen.
- **Anatomie:** Fester, stromlinienförmiger Körper mit Fettschicht. Die harte Stirnplatte bricht dünnes Eis. Zwei kräftige Armflossen, auf denen es an Land robbt. Kurze Schnauze mit Tasthaaren.
- **Augen:** E4, seitlich unter dem Helmrand.
- **Farben:** `#244F78` Rücken · `#C9D7DC` Bauch · `#13304D` Flossen · `#DCA23A` Helmplatte (Signal)
- **Bewegung:** Schiebt sich an den Rand, zählt sichtbar an und wirft sich ins Loch. Kommt ruckartig wieder hoch und schüttelt sich.
- **Neugierig:** Legt den Kopf auf die Eiskante und schnaubt. **Scheu:** Dreht sich um, nur die Helmplatte zeigt noch zu dir.
- **Sympathie:** Es springt immer zuerst. Dass es kalt ist, merkt es jedes Mal neu.
- **Teile (5 Modelle, 9 Stück ohne Augen, bis 2.500 Dreiecke):** Rumpf mit Kopf, Helmplatte, Armflosse ×2, Schwanzstiel, Schwanzflosse ×4.
- **Blender:** Helmplatte mit Kratzern und einer Kerbe, klar abgesetzt vom Körper. Schwanzflossen viermal dasselbe Teil.

### Glissy (`glissy`), ungewöhnlich
- **Bauplan:** Schwimmer, Bauchgleiter mit Kufen. 1,5 breit, 2,1 hoch, 4,2 lang.
- **Schattenriss:** Ein langer, flacher Bogen, vorn und an den Seiten hochgebogene Kufenlappen wie bei einem Schlitten.
- **Anatomie:** Otterlanger Körper. Der Bauch ist glatt verhornt, zwei seitliche Hautkufen lenken. Kurze Beine liegen beim Gleiten an, der flache Schwanz bremst.
- **Augen:** E3, schräg, mit dunkler Maske gegen das Schneelicht.
- **Farben:** `#4B9382` Fell · `#E0EAE3` Hornbauch · `#25504A` Maske · `#8A4E9C` Rückenlinie und Kufenrand (Signal)
- **Bewegung:** Zwei Schritte Anlauf, dann gleitet es weit, legt sich in die Kurve und zieht eine Spur. Endet gern mit einer Drehung.
- **Neugierig:** Gleitet knapp vorbei und schaut zurück. **Scheu:** Stellt die Kufen hoch und duckt sich dahinter.
- **Sympathie:** Es gibt an. Wenn die Drehung misslingt, schaut es sich um, ob jemand zusieht.
- **Teile (5 Modelle, 9 Stück ohne Augen, bis 2.600 Dreiecke):** Kopf mit Hals, Rumpf, Schwanz, Kufe ×2, Bein ×4.
- **Blender:** Kufen als lange, gedrehte Lappen aus einem Stück, Drehpunkt an der Bauchkante. Die Linie von Nase bis Schwanz muss ein Schwung sein.

### Sealumi (`sealumi`), selten
- **Bauplan:** Schwimmer, Robbe mit Leuchtreihen. 2,2 breit, 2,4 hoch, 4,0 lang.
- **Schattenriss:** Aufgerichtete Brust, zwei lange Vorderflossen als Stützen, ein breiter Fächer aus Tasthaaren.
- **Anatomie:** Schwere Robbe mit kurzem Fell. Von den Backen bis zur Flanke laufen zwei Reihen Leuchtorgane, mit denen sie sich unter dem Eis verständigen. Dicke Tasthaare in zwei Fächern.
- **Augen:** E1, groß und dunkel, weil sie in der Tiefe lebt, nur ein schmaler Lichtrand.
- **Farben:** `#364A64` Fell · `#93A6B6` Flecken · `#1C2A3D` Flossen · `#62E8CB` Leuchtreihen (Signal)
- **Bewegung:** Robbt in Wellen, wirft sich auf die Seite, rollt sich auf den Rücken. Im Wasser plötzlich sehr elegant.
- **Neugierig:** Die Leuchtreihen laufen von hinten nach vorn zu den Backen. **Scheu:** Licht aus, sie legt das Kinn aufs Eis und schließt die Augen.
- **Sympathie:** Sie antwortet mit Licht. Wer sie streichelt, sieht, wo sie es mag.
- **Teile (7 Modelle, 11 Stück ohne Augen, bis 3.200 Dreiecke):** Kopf, Rumpf, Hinterkörper, Leuchtreihe (N) ×2, Vorderflosse ×2, Schwanzflosse ×2, Tasthaare ×2.
- **Blender:** Leuchtpunkte zu einem Netz je Seite zusammenfassen, leicht in die Haut gesenkt. Falten am Nacken in die Form modellieren.

### Hushoo (`hushoo`), selten
- **Bauplan:** Flieger, Lautloser Jäger mit Schallschüssel. 5,0 breit, 2,4 hoch, 2,0 lang.
- **Schattenriss:** Ein großer, flacher Gesichtsteller auf breiten Flügeln mit gefransten Kanten.
- **Anatomie:** Der Teller ist ein einziger, leicht hohler Schalltrichter aus steifen Federn. Kleiner Schnabel in der Mitte, die Augen sitzen außen am Rand. Vier Zehen, befiederte Beine, sehr weiche Schwungfedern.
- **Augen:** E4, zwei, weit außen am Tellerrand.
- **Farben:** `#A9AFBD` Gefieder · `#DDE1E6` Bänder · `#4A4F61` Tellerrand · `#E0942F` Iris (Signal)
- **Bewegung:** Ein Flügelschlag, dann langes, tiefes Gleiten ohne Ton. Dreht im Sitzen nur den Kopf, der Körper bleibt still.
- **Neugierig:** Neigt den Teller zur Seite, weiter als man erwartet. **Scheu:** Klappt den Teller schmal zusammen und sieht aus wie ein abgebrochener Ast.
- **Sympathie:** Es hört dir so aufmerksam zu, dass man leiser spricht.
- **Teile (7 Modelle, 11 Stück ohne Augen, bis 3.300 Dreiecke):** Rumpf, Kopfteller ×2, Schnabelkopf, Flügel innen ×2, Flügel außen ×2, Schwanz, Bein ×2.
- **Blender:** Teller in zwei Hälften mit Naht in der Mitte, damit er sich falten kann. Fransen als Zacken im Netz der Hinterkante.

### Lunafin (`lunafin`), episch, nur nachts
- **Bauplan:** Schwimmer, Sichelfisch. 0,9 breit, 2,7 hoch, 4,4 lang.
- **Schattenriss:** Eine Mondsichel: Rückenflosse und Schwanz bilden zusammen einen großen Halbkreis um einen schlanken Körper.
- **Anatomie:** Schmaler, hoher Fisch mit silbernen Flanken. Rücken- und Afterflosse sind lang ausgezogen und biegen sich zueinander. Zwei fadenförmige Brustflossen tasten voraus.
- **Augen:** E4, eines je Seite, silberner Ring.
- **Farben:** `#1D2C54` Rücken · `#B4C6DC` Flanken · `#4C648F` Flossen · `#FFF0BA` Flossensaum (Signal)
- **Bewegung:** Hebt sich nachts langsam aus dem Eisloch und schwimmt in der kalten Luft eine Schleife. Schnelle Bewegungen kennt es nicht.
- **Neugierig:** Umkreist dich einmal, der Saum wird heller. **Scheu:** Stellt sich schmal, von vorn ist es nur ein Strich.
- **Sympathie:** Es hält auf dem Weg zum Mond kurz an, um dich anzusehen.
- **Teile (7 Modelle, 9 Stück ohne Augen, bis 4.000 Dreiecke):** Körper, Schwanzstiel, Rückenflosse, Afterflosse, Schwanzflosse, Saumlicht (N) ×2, Fadenflosse ×2.
- **Blender:** Flossen dünn, aber mit Rippen und welligem Rand. Seitenansicht zuerst zeichnen, sie muss als Sichel lesbar sein.

### Auroo (`auroo`), episch
- **Bauplan:** Läufer, Hochbeiniger Rudelläufer. 1,3 breit, 2,7 hoch, 3,6 lang.
- **Schattenriss:** Schlanker Läufer mit erhobenem Kopf, vom Nacken bis zum Schwanz ein wehender Schleier.
- **Anatomie:** Hundeartig, aber mit langem Hals und einem weichen Kehlsack als Klangkörper. Der Schleier besteht aus acht dünnen Hautbändern voller Leuchtzellen. Schmale Pfoten mit gespreizten Zehen für Schnee.
- **Augen:** E3, hell, schräg, mit dunkler Umrandung.
- **Farben:** `#35505A` Fell · `#8FA8A8` Bauch und Beine · `#1B2E36` Gesicht · `#5ADB9E` Schleier (Signal)
- **Bewegung:** Trabt federnd, der Schleier läuft einen Takt später nach. Zum Heulen setzt es sich, legt den Kopf zurück, und der Kehlsack leuchtet.
- **Neugierig:** Senkt den Kopf auf deine Höhe, der Schleier breitet sich aus. **Scheu:** Der Schleier legt sich eng an, es weicht seitlich aus und umkreist dich.
- **Sympathie:** Es heult leise und schaut dann zum Himmel, ob es gewirkt hat.
- **Teile (8 Modelle, 21 Stück ohne Augen, bis 4.400 Dreiecke):** Rumpf, Hals, Kopf, Unterkiefer, Schleierband (N) ×8, Oberbein ×4, Unterbein ×4, Schwanz.
- **Blender:** Schleierband als ein geschwungenes Teil, achtmal in fallender Größe. Farbverlauf von Grün nach Violett in den Vertexfarben, Neon nur am Saum testen.

### Polaroo (`polaroo`), legendär
- **Bauplan:** Läufer, Schwerer Eisgänger, vier Beine. 3,4 breit, 3,6 hoch, 5,0 lang.
- **Schattenriss:** Massige Schultern, tiefer Kopf, darüber ein breites Geweih aus Eis, am Kinn ein Bart aus Eiszapfen.
- **Anatomie:** Zwischen Bär und Moschusochse. Das Fell hängt in schweren Platten bis zu den Knien. Das Geweih wächst jeden Winter aus gefrorenem Atem neu. Breite Tatzen, mit denen es Schneebälle schiebt.
- **Augen:** E2, klein, dunkel, unter schwerer Braue.
- **Farben:** `#C9D5DE` Fell · `#768DA4` Fellschatten · `#3B4757` Gesicht und Tatzen · `#1F9BD1` Geweih (Signal)
- **Bewegung:** Schreitet schwer, der Schnee sackt unter ihm. Schiebt mit der Schnauze eine Schneekugel an und stößt sie dir zu.
- **Neugierig:** Senkt das Geweih zur Seite und schiebt dir einen Schneeball hin. **Scheu:** Dreht dir den Rücken zu und tut, als wäre nichts.
- **Sympathie:** Ein Riese, der spielen will und sehr vorsichtig wirft.
- **Teile (8 Modelle, 16 Stück ohne Augen, bis 6.500 Dreiecke):** Rumpf vorn, Rumpf hinten, Kopf mit Bart, Unterkiefer, Geweih (N) ×2, Fellplatte ×6, Bein vorn ×2, Bein hinten ×2.
- **Blender:** Geweih facettiert wie Eis, mit Bruchstellen, nicht spiegelgleich. Fellplatten schwingen einzeln nach, das macht das Gewicht.

### Glaskrag (`glaskrag`), mythisch, nur beim Polarlicht
- **Bauplan:** Schweber, Splitterwesen ohne Beine. 3,6 breit, 4,0 hoch, 3,0 lang.
- **Schattenriss:** Hohe, vorgebeugte Gestalt, um den Hals ein Kragen aus neun langen Glasklingen, unten eine Spitze statt Füßen.
- **Anatomie:** Schwarzes Eis, von innen hohl. Der Kopf ist schmal wie bei einem Reiher und steckt tief im Kragen. Die Klingen berühren sich nicht, dazwischen steht Licht. Zwei dünne, lange Arme, die es fast nie bewegt.
- **Augen:** E8, zwei schmale Spalten, ohne Lidschlag.
- **Farben:** `#121B2C` Eis · `#2F6678` Kanten · `#5C7F8E` Reif · `#6BFFD0` Licht im Kragen (Signal)
- **Bewegung:** Hängt still in der Luft und dreht sich, ohne sich zu bewegen. Bei jedem Polarlichtwechsel verschieben sich die Klingen mit leisem Klirren.
- **Neugierig:** Die Klingen öffnen sich wie ein Fächer, das Licht wird stärker. **Scheu:** Der Kragen schließt sich über dem Kopf. Es bleibt nur ein dunkler Zapfen.
- **Sympathie:** Scheu vor dem Tag. Es bricht nichts und berührt nichts, der Schnee unter ihm bleibt unberührt.
- **Teile (8 Modelle, 22 Stück ohne Augen, bis 9.000 Dreiecke):** Körperzapfen, Kopf, Klinge lang ×5, Klinge kurz ×4, Kragenlicht (N), Arm oben ×2, Arm unten ×2, Splitter ×6.
- **Blender:** Harte, klare Bruchflächen, kaum Rundungen. Klingen deckend und dunkel mit hell gemalten Kanten. Splitter schweben versetzt am unteren Ende.

## 11. Starsea (Weltraum)

Kein Oben und Unten, kein Boden. Alle Arten schweben oder schwimmen. Vorbild ist die Tiefsee: Leuchtorgane, lange Fäden, Schalen und viel Geduld. Die Körper sind mittelhell, damit sie vor dem dunklen All lesbar bleiben.

### Twinkip (`twinkip`), gewöhnlich
- **Bauplan:** Schweber, Schlangenstern. 2,4 breit, 1,8 hoch, 1,0 lang.
- **Schattenriss:** Kleine Scheibe mit fünf langen, dünnen Armen, jeder anders gebogen.
- **Anatomie:** Verwandt mit Schlangensternen. Die Arme bestehen aus kleinen Wirbeln und fangen Staub. An jeder Armspitze sitzt eine Leuchtdrüse. Der Mund liegt unten in der Mitte.
- **Augen:** E7, je zwei Punkte am Ansatz jedes Arms.
- **Farben:** `#8F5E3C` Scheibe · `#5C3A2A` Armringe · `#D8BC82` Armunterseite · `#FFE08C` Armspitzen (Signal)
- **Bewegung:** Rudert mit zwei Armen, die anderen schleppen nach. Abends blinkt es in Mustern, macht Fehler und fängt von vorn an.
- **Neugierig:** Blinkt dein Tempo nach und streckt einen Arm vor. **Scheu:** Rollt alle Arme zu Spiralen ein.
- **Sympathie:** Es übt jeden Abend, und man hofft, dass das Muster diesmal klappt.
- **Teile (4 Modelle, 16 Stück ohne Augen, bis 1.900 Dreiecke):** Scheibe, Arm innen ×5, Arm außen ×5, Spitzenlicht (N) ×5.
- **Blender:** Arme mit Wirbelringen und Stummeln an der Seite. Die Arme nie gleichmäßig verteilen, sonst wird es ein gemalter Stern.

### Moofin (`moofin`), gewöhnlich
- **Bauplan:** Schwimmer, Weltraum-Seekuh. 2,0 breit, 1,9 hoch, 3,6 lang.
- **Schattenriss:** Schwere Tonne mit breitem Maul und zwei Paddelflossen, auf dem Rücken ein Bewuchs wie ein kleines Riff.
- **Anatomie:** Dicke, faltige Haut, hängende Oberlippe mit Borsten zum Abweiden von Staub und Moos. Eine Gasblase im Rücken hält sie in der Schwebe. Auf dem Rücken wachsen Flechten.
- **Augen:** E1, klein, in einem Faltenkranz.
- **Farben:** `#8C7074` Haut · `#CDBBAE` Bauch · `#5D4A50` Falten · `#57A08E` Rückenflechten (Signal)
- **Bewegung:** Treibt, weidet, dreht sich dabei langsam um die eigene Achse. Ein tiefer Ton, dann ein Schlag mit dem Schwanz.
- **Neugierig:** Schiebt das breite Maul heran und schnuppert. **Scheu:** Dreht dir langsam den Rücken zu und tut wie ein Felsen.
- **Sympathie:** Sie hat es nie eilig und stört sich an nichts.
- **Teile (5 Modelle, 6 Stück ohne Augen, bis 2.000 Dreiecke):** Rumpf mit Kopf, Oberlippe, Rückenriff, Paddel ×2, Schwanzfläche.
- **Blender:** Falten an Hals und Achseln modellieren. Rückenriff als eigenes Teil, so lassen sich drei Bewuchsformen tauschen.

### Crumbit (`crumbit`), gewöhnlich
- **Bauplan:** Krabbler, Asteroiden-Einsiedler. 2,0 breit, 1,8 hoch, 2,2 lang.
- **Schattenriss:** Ein kantiger Brocken mit Kratern und einer Kerbe, aus der vier gebogene Beine ragen.
- **Anatomie:** Ein weiches Tier, das sich in einen kleinen Asteroiden gebohrt hat. Außen echter Stein, innen warme Glut aus seinem Stoffwechsel. Vier Klammerbeine, zwei Tasthaare, winzige Gasdüsen an der Unterseite.
- **Augen:** E1, zwei, tief in einem Krater.
- **Farben:** `#77604F` Stein · `#3B302B` Krater · `#A58A72` Bruchkanten · `#E27F38` Glut in den Rissen (Signal)
- **Bewegung:** Dreht sich mit kleinen Gasstößen. Klammert sich an größere Brocken, manchmal auch an ein Schiff.
- **Neugierig:** Zwei Augen glimmen im Krater auf, ein Bein winkelt sich heraus. **Scheu:** Beine rein, Glut aus: ein Brocken unter vielen.
- **Sympathie:** Es sucht etwas Warmes zum Festhalten.
- **Teile (5 Modelle, 12 Stück ohne Augen, bis 1.800 Dreiecke):** Brocken, Risslicht (N), Bein oben ×4, Bein unten ×4, Tasthaar ×2.
- **Blender:** Brocken mit flachen Bruchflächen und einer echten Kerbe. Nicht mit Pebbo verwechseln: hier rau, eckig, ohne Platten.

### Zippet (`zippet`), gewöhnlich
- **Bauplan:** Schwimmer, Pfeilkalmar. 1,8 breit, 1,8 hoch, 3,4 lang.
- **Schattenriss:** Eine Pfeilspitze mit zwei nach hinten gezogenen Flossen und zwei langen Fangarmen als Schweif.
- **Anatomie:** Kleiner Kalmar mit Rückstoßdüse. Der Mantel ist fest und spitz, acht kurze Arme liegen als Bündel an, zwei lange schleppen nach. Haut mit rasch wechselnden Streifen.
- **Augen:** E3, groß für den Kopf, seitlich.
- **Farben:** `#A5442F` Mantel · `#E1C29C` Unterseite · `#4D211D` Flossen · `#9FE3F2` Düse (Signal)
- **Bewegung:** Steht zitternd still und ist dann weg. Bremst mit gespreizten Flossen und schaut, wo du bleibst.
- **Neugierig:** Kommt in drei Sprüngen näher und stoppt genau vor dir. **Scheu:** Schießt rückwärts weg, eine Staubwolke bleibt.
- **Sympathie:** Seine Ungeduld. Es fliegt vor und kommt zurück, um dich zu holen.
- **Teile (5 Modelle, 7 Stück ohne Augen, bis 1.700 Dreiecke):** Mantel, Kopf mit Armbündel, Flosse ×2, Fangarm ×2, Düsenlicht (N).
- **Blender:** Alle Linien laufen nach hinten. Mantel vorn dünn und hart, hinten weich. Fangarme als gebogene, flache Bänder.

### Glimsy (`glimsy`), gewöhnlich
- **Bauplan:** Schweber, Perlboot. 1,2 breit, 1,8 hoch, 2,2 lang.
- **Schattenriss:** Aufgerollte Schale mit großer, dunkler Mündung, daraus ein Bündel kurzer Fangarme.
- **Anatomie:** Nautilusartig. Die Schale hat Gaskammern und eine letzte, offene Kammer, die innen tiefschwarz ist und kleine Leuchtpunkte trägt. Zwanzig kurze Arme unter einer ledrigen Kappe.
- **Augen:** E3, waagerecht geschlitzt, seitlich unter der Kappe.
- **Farben:** `#877F9E` Schale · `#473C5E` Bänder · `#14112E` Kammer innen · `#86EBC4` Punkte in der Kammer (Signal)
- **Bewegung:** Schaukelt rückwärts, stößt sich mit Gas ab. Dreht sich ab und zu so, dass man in die Kammer sehen kann.
- **Neugierig:** Die Kappe hebt sich, die Punkte in der Kammer gehen an. **Scheu:** Die Kappe schließt die Mündung.
- **Sympathie:** Es zeigt dir seine Nacht wie ein Geheimnis.
- **Teile (4 Modelle, 6 Stück ohne Augen, bis 2.000 Dreiecke):** Schale, Kammerpunkte (N), Kappe mit Kopf, Armbündel ×3.
- **Blender:** Kammer wirklich vertiefen, Punkte als kleine Scheiben mit Abstand zur Wand. Spirale liegt in einer Ebene, anders als bei Opalou.

### Snoozle (`snoozle`), gewöhnlich
- **Bauplan:** Krabbler, Bärtierchen, acht Beine. 1,6 breit, 1,9 hoch, 2,6 lang.
- **Schattenriss:** Eine gekrümmte, faltige Walze mit acht Stummelbeinen und stumpfer Rüsselnase.
- **Anatomie:** Ein riesiges Bärtierchen. Lederhaut in fünf Wülsten, an jedem Bein vier Krallen, vorn eine runde Mundröhre. In Kälte trocknet es ein und wird zur Tonne, das kann sehr lange dauern.
- **Augen:** E1, zwei Punkte, meist geschlossen.
- **Farben:** `#B3AC97` Haut · `#787159` Falten · `#D6D0BC` Bauch · `#CF8763` Mundring (Signal)
- **Bewegung:** Treibt schlafend und strampelt im Traum. Wacht auf, geht drei Schritte ins Leere und schläft weiter.
- **Neugierig:** Der Mundring öffnet sich, zwei Beine greifen nach dir. **Scheu:** Zieht alle Beine ein und wird zur Tonne.
- **Sympathie:** Es ist das zäheste Tier im All und benutzt das nur zum Schlafen.
- **Teile (4 Modelle, 14 Stück ohne Augen, bis 2.100 Dreiecke):** Kopf, Rumpfwulst ×4, Hinterteil, Bein ×8.
- **Blender:** Wülste überlappen, damit keine Spalten entstehen. Beine sind immer dasselbe Modell, je Paar etwas anders gedreht.

### Floofel (`floofel`), ungewöhnlich
- **Bauplan:** Schweber, Segelträger. 2,2 breit, 2,1 hoch, 2,0 lang.
- **Schattenriss:** Ein einziges großes, gebogenes Blattsegel, darunter an zwei Fäden eine kleine Samenkapsel.
- **Anatomie:** Die Kapsel ist das Tier. Es hält sein Segel mit zwei Fangfäden und wechselt es, wenn es zerschlissen ist. Das Segel fängt Licht und Sonnenwind. An der Kapsel sitzen vier Greifhaken.
- **Augen:** E6, zwei kurze Stiele oben auf der Kapsel.
- **Farben:** `#8E9F48` Segel · `#586540` Segeladern · `#6D5A41` Kapsel · `#BC5488` Fäden (Signal)
- **Bewegung:** Lässt das Segel los, fällt ein Stück, wirft die Fäden aus und fängt es wieder.
- **Neugierig:** Zieht das Segel zur Seite, damit es dich sieht. **Scheu:** Wickelt sich in das Segel ein.
- **Sympathie:** Es spielt mit seinem einzigen Besitz.
- **Teile (4 Modelle, 8 Stück ohne Augen, bis 2.000 Dreiecke):** Kapsel, Segel, Faden ×2, Haken ×4.
- **Blender:** Segel mit eingerissenem Rand und dicker Mittelader. Fäden als dünne, gebogene Teile mit Drehpunkt an der Kapsel.

### Orbitoo (`orbitoo`), ungewöhnlich
- **Bauplan:** Schweber, Doppeltier. 3,0 breit, 2,1 hoch, 1,4 lang.
- **Schattenriss:** Zwei ungleiche Halbkörper, die an einem dünnen Band umeinander kreisen.
- **Anatomie:** Zwei Tiere, die ihr Leben lang verbunden bleiben. Das größere ist kupfern und frisst, das kleinere ist petrolfarben und steuert. Jedes hat einen Flossenkranz und ein Auge, das Band leitet Wärme.
- **Augen:** E4, je Hälfte eines.
- **Farben:** `#B4693A` große Hälfte · `#2C6F73` kleine Hälfte · `#E3C49B` Bauchseiten · `#E3EE7C` Band (Signal)
- **Bewegung:** Kreist gleichmäßig um einen Punkt zwischen beiden. Beim Anhalten schwingt die kleine Hälfte noch zweimal vorbei.
- **Neugierig:** Die Kreise werden enger, beide Augen bleiben bei dir. **Scheu:** Beide klappen aneinander zu einer Linse.
- **Sympathie:** Sie sind sich nicht immer einig, wohin es geht.
- **Teile (4 Modelle, 11 Stück ohne Augen, bis 2.300 Dreiecke):** Körper groß, Körper klein, Band (N), Flossenlappen ×8.
- **Blender:** Beide Hälften haben innen eine flache Seite, die zusammenpasst. Drehpunkt des ganzen Modells ist die Mitte des Bands.

### Cometot (`cometot`), ungewöhnlich
- **Bauplan:** Schwimmer, Kometenlarve. 1,4 breit, 2,1 hoch, 5,4 lang.
- **Schattenriss:** Kleiner, runder Kopf und ein ausgefranster Schleierschwanz, dreimal so lang wie der Körper.
- **Anatomie:** Eine Larve. Der Kopf ist fest und heiß, zwei Knospen zeigen, wo später Flossen wachsen. Der Schwanz aus vier Hautschleiern verliert ständig Staub.
- **Augen:** E1, zwei, weit vorn.
- **Farben:** `#7E3539` Kopf · `#C9683A` Schleier vorn · `#E6C07F` Schleier hinten · `#FFF0C4` Kern in der Kehle (Signal)
- **Bewegung:** Schwimmt los, der Schwanz überholt es in jeder Kurve und zieht es herum.
- **Neugierig:** Kommt im Bogen heran, der Kern wird heller. **Scheu:** Rollt sich in den eigenen Schwanz.
- **Sympathie:** Es ist noch nicht fertig gewachsen und will trotzdem mit den Großen fliegen.
- **Teile (6 Modelle, 9 Stück ohne Augen, bis 2.500 Dreiecke):** Kopf, Kernlicht (N), Schwanzwurzel, Schleier vorn ×2, Schleier hinten ×2, Flossenknospe ×2.
- **Blender:** Schleier als gewölbte Bänder mit Zacken am Ende. Drei Gelenke hintereinander ergeben die Nachlaufbewegung.

### Noodlune (`noodlune`), ungewöhnlich
- **Bauplan:** Schwimmer, Bandfisch. 0,7 breit, 2,2 hoch, 7,0 lang.
- **Schattenriss:** Ein sehr langes Band in weiten Schlaufen, oben eine durchgehende Flosse, vorn ein kleiner Kamm.
- **Anatomie:** Riemenfisch mit flachem Körper. Die Rückenflosse wellt sich über die ganze Länge. Vorn stehen fünf lange Flossenstrahlen als Kamm, darunter zwei Tastfäden.
- **Augen:** E4, rund, silbern umrandet.
- **Farben:** `#2B7065` Körper · `#C7D2B2` Unterseite · `#1A443F` Querbänder · `#C0526A` Flosse und Kamm (Signal)
- **Bewegung:** Die Welle läuft von vorn nach hinten durch. Es verknotet sich fast und löst sich elegant.
- **Neugierig:** Der Kopf kommt zu dir, der Rest ist noch hinter einem Felsen. **Scheu:** Rollt sich zu einer flachen Scheibe auf.
- **Sympathie:** Es begrüßt dich, und der Schwanz kommt eine halbe Minute später an.
- **Teile (4 Modelle, 11 Stück ohne Augen, bis 2.800 Dreiecke):** Kopf mit Kamm, Bandglied ×7, Endglied, Tastfaden ×2.
- **Blender:** Ein Bandglied mit Flosse, siebenmal, leicht kleiner. Glieder überlappen um ein Fünftel. Bei Größe Giant stärker einrollen, sonst wird es 21 Studs lang.

### Nebbit (`nebbit`), selten
- **Bauplan:** Schwimmer, Springkrebs. 1,4 breit, 2,3 hoch, 3,2 lang.
- **Schattenriss:** Gekrümmter Krebs auf dem Sprung: zwei lange, blattförmige Antennen nach oben, hinten ein Schwanzfächer.
- **Anatomie:** Durchgliederter Panzer aus sieben Ringen. Es schnellt sich mit dem Schwanz durch die Wolken. Die Antennenblätter steuern und stehen wie Ohren hoch. Viele feine Beinchen kämmen Staub aus.
- **Augen:** E6, zwei kurze, bewegliche Stiele.
- **Farben:** `#9E4F58` Panzer · `#DDB9A0` Ringkanten · `#57303E` Rücken · `#E58BB0` Schwanzfächer (Signal)
- **Bewegung:** Spannt sich, schnellt rückwärts durch eine Wolke, ein rundes Loch bleibt zurück. Dann schaut es durch das Loch.
- **Neugierig:** Schaut durch das Loch und stellt beide Antennenblätter auf. **Scheu:** Antennen flach, ein Schlag, weg.
- **Sympathie:** Es spielt mit den Löchern, die es macht.
- **Teile (5 Modelle, 10 Stück ohne Augen, bis 3.000 Dreiecke):** Kopf mit Brust, Antennenblatt ×2, Panzerring ×4, Schwanzfächer (N), Beinkamm ×2.
- **Blender:** Panzerringe schieben sich ineinander, Grundform einmal modellieren. Fächer aus fünf Blättern in einem Stück.

### Flarepup (`flarepup`), selten
- **Bauplan:** Schwimmer, Verfolger mit vier Paddeln. 1,8 breit, 2,3 hoch, 4,0 lang.
- **Schattenriss:** Langer Hals, spitze Schnauze, vier kräftige Paddel, vom Scheitel bis zum Rücken eine flackernde Mähne.
- **Anatomie:** Zwischen Seelöwe und Otter. Die Mähne besteht aus Hautzungen, unter denen heißes Gas austritt und schiebt. Kräftiger Kiefer mit weichen Lippen, in dem es Kometeneis trägt.
- **Augen:** E4, bernsteinfarben, nach vorn gerichtet.
- **Farben:** `#433532` Fell · `#A9805F` Brust und Paddelkanten · `#231B1C` Schnauze · `#FF5E3A` Mähne (Signal)
- **Bewegung:** Jagt in engen Bögen, bremst mit allen vier Paddeln, legt dir einen Eisbrocken vor das Schiff und wartet.
- **Neugierig:** Legt den Kopf schief, die Mähne flackert schneller. **Scheu:** Mähne aus, es zieht den Hals ein und schwimmt rückwärts.
- **Sympathie:** Es will spielen, nicht nur gefallen. Den Eisbrocken gibt es erst beim dritten Mal her.
- **Teile (8 Modelle, 15 Stück ohne Augen, bis 3.200 Dreiecke):** Rumpf, Hals mit Kopf, Unterkiefer, Mähnenzunge (N) ×6, Paddel vorn ×2, Paddel hinten ×2, Schwanz, Eisbrocken.
- **Blender:** Mähne aus sechs gleichen, gebogenen Zungen in fallender Größe. Der Eisbrocken ist ein eigenes, abnehmbares Teil.

### Shelluna (`shelluna`), selten
- **Bauplan:** Schwimmer, Mondschildkröte. 4,0 breit, 2,4 hoch, 3,6 lang.
- **Schattenriss:** Halbkugeliger Kraterpanzer mit vier langen, flügelartigen Flossen und einem kleinen Kopf.
- **Anatomie:** Der Panzer sammelt über Jahrhunderte Mondstaub und Einschläge. Die Vorderflossen sind doppelt so lang wie der Körper breit ist. Schnabelmaul, ledrige Halsfalten.
- **Augen:** E2, dunkel, in ledrigen Lidern.
- **Farben:** `#9FA3A6` Panzer · `#6E7277` Krater · `#3F5C54` Haut · `#7CCFB0` Moos in den Kratern (Signal)
- **Bewegung:** Ein Flossenschlag, dann gleitet sie lange. Weicht anderen aus und lässt sie vor.
- **Neugierig:** Neigt sich zur Seite, um dich mit einem Auge anzusehen. **Scheu:** Zieht Kopf und Flossen ein und ist ein kleiner Mond.
- **Sympathie:** Ihre Höflichkeit. Sie nickt, bevor sie weiterschwimmt.
- **Teile (6 Modelle, 9 Stück ohne Augen, bis 3.200 Dreiecke):** Panzer, Bauchplatte, Kopf mit Hals, Vorderflosse innen ×2, Vorderflosse außen ×2, Hinterflosse ×2.
- **Blender:** Krater einmodellieren, mit aufgeworfenem Rand und verschiedenen Größen. Keine Schildkrötenplatten auf dem Panzer.

### Wispern (`wispern`), selten
- **Bauplan:** Schweber, Seefeder mit Laterne. 1,4 breit, 2,4 hoch, 2,6 lang.
- **Schattenriss:** Ein vorgebeugter Schaft mit Federrippen, vorn an einem gebogenen Stiel eine Laterne.
- **Anatomie:** Verwandt mit Seefedern. An beiden Seiten des Schafts sitzen Rippen mit kleinen Filterarmen. Die Laterne ist ein Leuchtorgan in einer Haut wie ein Kokon. Unten endet es in einem Greifende.
- **Augen:** E7, vier Punkte unter dem Stielansatz.
- **Farben:** `#2E4A62` Schaft · `#5B89A0` Rippen · `#B5CBD2` Rippenspitzen · `#FFC369` Laterne (Signal)
- **Bewegung:** Schwebt aufrecht und langsam, die Rippen wellen sich. Hält die Laterne immer dorthin, wo es dunkel ist.
- **Neugierig:** Hält die Laterne neben dich, nicht vor deine Augen. **Scheu:** Legt die Rippen um die Laterne, das Licht wird klein.
- **Sympathie:** Es wartet auf Langsame. Wenn du anhältst, hält es auch an.
- **Teile (6 Modelle, 15 Stück ohne Augen, bis 3.200 Dreiecke):** Schaft oben, Schaft unten, Rippe ×10, Laternenstiel, Laternenhaut, Licht (N).
- **Blender:** Rippen als geschwungene Kämme, unten kleiner. Laternenhaut mit Schlitzen, dahinter das Neonteil.

### Mooncalf (`mooncalf`), episch
- **Bauplan:** Schwimmer, Walkalb. 3,6 breit, 2,8 hoch, 6,2 lang.
- **Schattenriss:** Junger Wal mit zu großen Brustflossen und einem Rücken voller flacher Buckel.
- **Anatomie:** Bartenwal mit Kehlfurchen. Auf der Haut Flecken wie Mondmeere. Kleiner Rückenhöcker, breite Fluke. Auf der Stirn sitzen Leuchtpunkte, mit denen es die Mutter findet.
- **Augen:** E2, klein, tief hinter dem Mundwinkel.
- **Farben:** `#5A6076` Rücken · `#CEC7BC` Kehle und Bauch · `#3E4358` Flecken · `#E0A074` Stirnpunkte (Signal)
- **Bewegung:** Schwimmt in Wellen, rollt sich auf die Seite, streckt eine Flosse hoch. Antwortet auf Töne mit einem tieferen Ton.
- **Neugierig:** Kommt von unten heran und bleibt neben dem Schiff. **Scheu:** Taucht einen Bogen ab und schaut von weiter weg.
- **Sympathie:** Es ist schon riesig und benimmt sich wie ein Kleines.
- **Teile (7 Modelle, 8 Stück ohne Augen, bis 4.500 Dreiecke):** Kopf mit Kehle, Unterkiefer, Rumpf, Schwanzstiel, Fluke, Brustflosse ×2, Stirnpunkte (N).
- **Blender:** Gleiche Familie wie der Sternwal Luma, darum zusammen entwerfen. Kehlfurchen als echte Rillen.

### Saturnip (`saturnip`), episch
- **Bauplan:** Schweber, Kreisel mit Ring. 4,4 breit, 2,7 hoch, 4,4 lang.
- **Schattenriss:** Ein rübenförmiger Körper mit Wurzelschwanz, schief darum ein breiter, flacher Ring.
- **Anatomie:** Der Körper verjüngt sich nach unten zu einem Bündel Wurzelfäden. Der Ring besteht aus Schuppen und Staub, die es selbst abgestoßen hat und mit Magnetfeldern hält. Er hat eine Lücke.
- **Augen:** E5, zwei Kegel über dem Ring, die sich einzeln drehen.
- **Farben:** `#B9833B` Körper · `#7D5129` Querbänder · `#DCC69A` Ring · `#9A5380` Wurzelfäden (Signal)
- **Bewegung:** Dreht sich langsam, der Ring dreht schneller und gegenläufig. Beim Anhalten schwappt der Ring nach.
- **Neugierig:** Kippt den Ring wie einen Hut. **Scheu:** Zieht den Ring eng an den Körper.
- **Sympathie:** Es hat lange an diesem Ring gearbeitet, und man soll ihn sehen.
- **Teile (5 Modelle, 14 Stück ohne Augen, bis 4.200 Dreiecke):** Körper, Ringstück ×5, Kegelauge ×2, Wurzelfaden ×5, Bandglut (N).
- **Blender:** Ring aus fünf gleichen Bogenstücken mit einer Lücke, Oberfläche aus groben Schuppen. Der Ring dreht um eine eigene, gekippte Achse.

### Veiloo (`veiloo`), episch
- **Bauplan:** Schweber, Faltvorhang. 4,4 breit, 2,8 hoch, 1,6 lang.
- **Schattenriss:** Ein gefalteter Lichtvorhang mit fünf Bahnen, oben ein dünner, dunkler Rückenstab.
- **Anatomie:** Fast nur Haut: eine Bahn, dünn wie Papier, die sich nach Mustern falten kann. Der Stab trägt Nerven und Sinnesorgane. Es lebt vom Licht und kennt kein Vorn und Hinten.
- **Augen:** E7, eine Reihe aus sieben Punkten auf dem Stab.
- **Farben:** `#1C4039` Rückenstab · `#3CB982` Bahnen oben · `#2C7F78` Faltenschatten · `#BE52AC` Saum (Signal)
- **Bewegung:** Faltet sich zu einer neuen Form, hält sie zwei Atemzüge, entfaltet sich. In Ruhe wellt es sich wie Stoff im Wasser.
- **Neugierig:** Faltet sich in die Umrisse deines Schiffs. **Scheu:** Faltet sich zu einem schmalen Streifen und steht still.
- **Sympathie:** Es versteht dich über Formen, und man möchte antworten.
- **Teile (4 Modelle, 16 Stück ohne Augen, bis 4.000 Dreiecke):** Rückenstab, Bahn oben ×5, Bahn unten ×5, Saum (N) ×5.
- **Blender:** Bahnen mit Drehpunkt am Stab und einem zweiten Gelenk in der Mitte. Deckend, mit hell gemalten Falzen. Rückseite nicht vergessen.

### Novabun (`novabun`), legendär
- **Bauplan:** Hüpfer, Weltenspringer. 2,2 breit, 3,5 hoch, 5,0 lang.
- **Schattenriss:** Ein langer, gestreckter Springer mit riesigen Hinterläufen und zwei Sensenblättern, die über den Rücken nach hinten schwingen.
- **Anatomie:** Zwischen Känguru und Antilope. Die Ohren sind harte Sonnensegel und länger als der Körper. Durch die Brust laufen Risse, unter denen es glüht. Feines, kurzes Kupferfell.
- **Augen:** E3, bernsteinfarben, ruhig.
- **Farben:** `#6E352C` Fell · `#D98E53` Bauch und Läufe · `#3E1F20` Segelkanten · `#FFD0B0` Brustrisse und Segel (Signal)
- **Bewegung:** Duckt sich, die Segel spannen sich, dann ein einziger, sehr weiter Sprung. Dahinter läuft ein Streifen Morgenlicht nach.
- **Neugierig:** Richtet sich ganz auf, die Segel öffnen sich, Licht fällt auf dich. **Scheu:** Legt die Segel an und dämpft die Glut.
- **Sympathie:** Es schaut nach jedem Sprung zurück, ob du noch da bist.
- **Teile (10 Modelle, 15 Stück ohne Augen, bis 6.500 Dreiecke):** Brust, Hinterleib, Hals mit Kopf, Segelohr ×2, Vorderlauf ×2, Oberschenkel ×2, Unterschenkel ×2, Fuß ×2, Schwanz, Brustglut (N).
- **Blender:** Die Sprunghaltung zuerst bauen, sie ist das Bild auf der Karte. Segelohren mit Grat und Kerben wie alte Klingen, nicht wie Hasenohren.

### Eclipsoo (`eclipsoo`), legendär
- **Bauplan:** Schwimmer, Schattenrochen. 6,4 breit, 3,6 hoch, 4,6 lang.
- **Schattenriss:** Ein riesiger, schwarzer Rochen mit Peitschenschwanz. Klappt er die Flügel ein, wird er zur Scheibe mit brennendem Rand.
- **Anatomie:** Breite Brustflossen, zwei gerollte Kopflappen, Kiemenspalten unten. Der Rücken schluckt Licht. Am Rand sitzen Zellen, die Sonnenlicht wieder abgeben. Der Schwanz hat eine kleine Laterne.
- **Augen:** E3, weit außen an den Kopflappen.
- **Farben:** `#1E1A1C` Rücken · `#4C3A63` Rückenzeichnung · `#C9B394` Unterseite · `#FFAE4A` Randkorona (Signal)
- **Bewegung:** Schiebt sich langsam vor die Sonne, es wird dunkel, der Rand flammt auf. Dann kippt er zur Seite, und das Licht ist zurück.
- **Neugierig:** Rollt die Kopflappen aus und fliegt eine Schleife über dich. **Scheu:** Schließt die Flügel zur Scheibe, die Korona wird dünn.
- **Sympathie:** Er spielt mit dem Licht und gibt es jedes Mal zurück.
- **Teile (7 Modelle, 13 Stück ohne Augen, bis 6.500 Dreiecke):** Körper, Kopflappen ×2, Flügel innen ×2, Flügel außen ×2, Randkorona (N) ×4, Schwanz vorn, Schwanz hinten.
- **Blender:** Zwei Haltungen prüfen: Flug und Scheibe. In der Scheibe müssen die vier Koronabögen einen Kreis bilden, der nicht ganz rund ist.

### Vastara (`vastara`), mythisch, nur beim Comet Pass
- **Bauplan:** Schweber, Mantelwesen, uralt. 3,2 breit, 4,0 hoch, 2,4 lang.
- **Schattenriss:** Eine hohe, nach vorn gebeugte Säule in einem Mantel aus sechs langen Schwingen, über dem Kopf ein gebrochener Lichtbogen.
- **Anatomie:** Kein Gesicht, nur eine glatte, dunkle Kopfplatte. Der Mantel öffnet sich wie ein Altar: Innen ist es hohl, darin steht ein kleiner, weißer Stern. Keine Hörner, keine Stacheln, keine Hände.
- **Augen:** E8, sechs schmale Spalten in zwei Reihen, die nacheinander aufgehen.
- **Farben:** `#1F1738` Mantel außen · `#4A3A78` Mantelkanten · `#C9A8F0` Mantel innen · `#FFE2AA` Stern und Bogen (Signal)
- **Bewegung:** Kommt nicht näher, sondern ist beim nächsten Hinsehen näher. Alle Sterne ringsum werden schwächer, solange es da ist.
- **Neugierig:** Verneigt sich tief, der Mantel öffnet sich einen Spalt. **Scheu:** Schließt den Mantel, das Licht wird zu einem Strich.
- **Sympathie:** Es erwidert deinen Gruß. Mehr Nähe gibt es nicht, und das genügt.
- **Teile (7 Modelle, 20 Stück ohne Augen, bis 9.000 Dreiecke):** Säule, Kopfplatte, Schwinge lang ×4, Schwinge kurz ×2, Innenlicht (N), Bogenstück (N) ×5, Augenspalt (N) ×6.
- **Blender:** Lange, ruhige Linien, wenige Details, Mantelsaum zerschlissen. Mantel innen deutlich heller, damit das Öffnen auch auf dem Handy lesbar ist.

## 12. Texte, die nicht mehr passen

Die Sprüche im Buch stehen in `Config/Aliens` und `Config/SpaceAliens`. Die Formen oben sind so entworfen, dass 59 Sprüche bleiben können. Drei Vorschläge:

| Art | Bisher | Vorschlag | Grund |
|---|---|---|---|
| Mittsy | Knitted its own scarf. It is very proud. | Combs its red ruff all day. It is very proud. | keine Kleidung mehr |
| Crumbit | A tiny asteroid that wants a cuddle. | Looks like an asteroid until it blinks. | zu süß, neuer Körperbau |
| Nebbit | Hops through clouds and leaves pink holes. | Hops through clouds and leaves round holes. | der Nebel ist nicht mehr rosa |

Namen wie Floofel, Novabun oder Flarepup klingen noch nach dem alten Stil. Sie stehen im Buch, in Texten und Tests. Ich habe sie nicht geändert.

## 13. Reihenfolge und Prüfung

1. **Testtier Tuftle** (einfach, wenig Teile): Upload-Weg, Vertexfarben, Knochen oder getrennte Teile, Bewegung, Handy.
2. **Stilprobe, drei Tiere für Jacob:** Tuftle (ruhiger Weidegänger), Hummbo (Flieger mit Licht), Glubbin (Wasser). Sie zeigen drei Gruppen und drei Stufen von schlicht bis auffällig.
3. Erst nach Jacobs Ja: Rest von Bubble Meadow, dann Razkorn als Gegenprobe für „hart“, danach Ort für Ort.

**Ein Tier ist fertig, wenn:**
- [ ] ein neuer Prüfer es am schwarzen Umriss (64 Pixel) aus zehn Arten desselben Orts herausfindet
- [ ] neugierig, Warnung und scheu ohne Symbol erkennbar sind, auch in 15 Studs Abstand auf dem Handy
- [ ] in keiner Haltung eine Lücke, ein Durchstoßen oder ein schwebendes Teil zu sehen ist
- [ ] es bei Tag, Nacht und Wetter vor dem Boden seines Orts lesbar bleibt
- [ ] es kein Lächeln, kein Wangenrot und keine Kleidung hat
- [ ] Teile und Dreiecke gezählt sind

## 14. Offen für den Kopf

- **Uploads:** Weg A, B oder C aus Abschnitt 4.
- **Code:** `AlienBuilder` baut aus Körperform, Augen und Extras. Für echte Modelle braucht er einen zweiten Weg (Modell nach `id` laden, Gelenke nach Namen bewegen). Der alte bleibt als Ersatz, bis eine Art fertig ist.
- **Bewohner:** Viele sind heute Aliens mit Schürze, Hut oder Brille. Vorschlag in [welten.md](welten.md), Abschnitt 1: Werkzeug und Tragegurt ja, Verkleidung nein.
- **KONZEPT.md, Abschnitt 4** beschreibt noch das alte Aussehen („großer Kopf, große glänzende Augen, Bonbonfarben“). Bitte dort auf diese Datei verweisen.
