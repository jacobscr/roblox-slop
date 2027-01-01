# Vorlagen für die Aliens

Ablauf und Maßstäbe: [heldenstuecke.md](../stil/heldenstuecke.md). Arten: [kreaturen.md](../stil/kreaturen.md). Werkzeuge: [README.md](README.md).

Diese Datei wird erzeugt (`tools/concept/readme.py`), nicht von Hand ändern. Die Texte stehen in `tools/concept/species/<id>.py`.

**Wie die Blätter entstehen:** Jedes Tier ist einmal räumlich beschrieben, in Studs, vorn ist +z. Daraus werden alle Ansichten, der Umriss und die Maße gezeichnet.
Darum passen vorn, Seite, hinten und schräg genau zusammen. Die Beschreibung ist Zeichenhilfe und keine Spielgeometrie (zu viele Dreiecke, Teile stecken ineinander).

**Maße:** gemessen an der stehenden Zeichnung, Zeilen mit „ca.“ sind geschätzt, weil das Teil mit dem Rumpf verschmolzen ist. Die Höhe entspricht `look.scale` im Spiel.
Ausnahme Glubbin: auf 4,0 Studs Länge gezeichnet, dabei 2,0 statt 2,3 hoch. Breite und Länge weichen bei einigen Arten von kreaturen.md ab, es gilt das Blatt.

**Merkmal, das hängen bleibt,** haben nur die Arten ab „selten“ (Jacob, 01.01.2027, 17:41).

**Razkorn** lebt in Pink Dunes. Bubble Meadow hat kein eigenes mythisches Tier, darum steht es auch auf dessen Sammelblatt.

Neu zeichnen: `python tools/concept/sheet.py tuftle`, Sammelblatt: `python tools/concept/overview.py dunes` (Orte in `overview_order.py`), schnelle Ansicht mit Umriss: `python tools/concept/look.py tuftle`. Braucht numpy, numba, scikit-image, opencv-python-headless und Playwright für das PNG.

# Bubble Meadow
Alle auf einen Blick: [sammelblatt.png](sammelblatt.png)

## Tuftle (`tuftle`), gewöhnlich
![Tuftle](tuftle.png)

Ein Weidegänger des Hochlands, der unter seinen langen Borsten aussieht wie ein Grasbüschel. Der Rücken ist höher als der Kopf, die Borsten fallen vom Scheitel breit nach beiden Seiten, vorn schaut nur die stumpfe Schaufellippe heraus. Er rupft Gras, zwei Schritte, Pause, und vergisst beim Kauen, dass er sich verstecken wollte.

- **Beim Fang:** Ein Grasbüschel, das kaut. Zuerst rupft nur die rosa Lippe, dann hebt sich der Kopf aus dem hohen Gras.
- **Bewegung:** *Borstenmatte, links und rechts:* Dreht am Scheitel: liegt beim Grasen, stellt sich bei Warnung halb auf. *Lippe:* Tastet nach vorn und rupft, sie allein macht das Tier neugierig. *Kopf am Hals:* Kommt unter den Borsten hervor oder zieht sich ganz darunter.
- **Maße (Breite × Höhe × Länge):** 1,7 × 1,8 × 2,8 Studs
- **Farben:** `#6B7A3C` Borsten · `#A8AE62` Borstenspitzen · `#5B4936` Haut, Beine · `#C08A97` Lippe (Signal) · `#D9A441` Auge

## Blibbo (`blibbo`), gewöhnlich
![Blibbo](blibbo.png)

Ein zweibeiniger Springer vom Ufer, ohne Arme, mit langen gefalteten Hinterbeinen und kurzem Stützschwanz. Unter dem breiten Maul sitzt ein dehnbarer Kehlsack, aufgeblasen fast so groß wie der Körper. Er wartet lange, springt dann weit und flach, und manchmal erschrickt er vor der eigenen Blase und schaut ihr nach.

- **Beim Fang:** Zwei Augenhöcker über dem Halm, dann bläht sich zwischen den Stängeln der türkise Sack.
- **Bewegung:** *Kehlsack:* Wächst und pulsiert bei Neugier, fällt bei Scheu zusammen, blitzt bei Warnung. *Ober- und Unterschenkel:* Falten sich in der Pause ganz zusammen und strecken sich beim Sprung. *Augenhöcker:* Sinken beim Blinzeln in den Kopf, blicken sonst einzeln umher.
- **Maße (Breite × Höhe × Länge):** 1,4 × 1,7 × 2,1 Studs
- **Farben:** `#3E7A6E` Rücken · `#C6CFA6` Bauch · `#25493F` Flecken, Zehen · `#5CCFC4` Kehlsack (Signal)

## Wadlo (`wadlo`), gewöhnlich
![Wadlo](wadlo.png)

Ein Watläufer aus dem Flachwasser mit bootsförmigem Rumpf, Löffelschnabel und steifen Ruderlappen statt Flügeln. Seine Schwimmfüße sind ihm sichtbar zu groß, darum hebt er bei jedem Schritt das Knie bis an den Bauch. Er schwenkt den Löffel links und rechts durch Pfützen, siebt Kleintiere heraus und kommt trotz der Füße überall hin.

- **Beim Fang:** Steht bis zum Bauch im Flachwasser, der Löffel zieht Ringe. Der Kopf mit dem Schopf ragt neben dem Schilf heraus.
- **Bewegung:** *Hals und Löffel:* Schwenkt flach links und rechts, der Unterschnabel klappert leise. *Bein an der Hüfte:* Knie bis an den Bauch, der Fuß klappt beim Aufsetzen platt auf. *Hautlappen:* Rudern beim Gleichgewicht, bei Scheu verschwindet der Löffel darunter.
- **Maße (Breite × Höhe × Länge):** 1,4 × 1,8 × 2,7 Studs
- **Farben:** `#4A6678` Rücken · `#D6CBAC` Bauch · `#2C3D49` Kappe, Schwanz · `#DE8A3A` Füße, Löffel (Signal)

## Blumsy (`blumsy`), ungewöhnlich
![Blumsy](blumsy.png)

Ein kleiner Körper hoch oben auf drei zu langen Beinen, um den Hals ein Fächer aus sieben Hautlappen wie ein Blütenkranz. Der Fächer lockt Bestäuber an, von denen es mit dem langen Rüssel lebt, zwei kurze Stielaugen schauen darüber. Es setzt immer nur ein Bein um, verheddert sich dabei und steht danach betont gerade.

- **Beim Fang:** Eine Blüte zu viel im Feld. Erst wenn sie sich dreht und zwei Stielaugen darüber auftauchen, ist es ein Tier.
- **Bewegung:** *Drei Beine mit je zwei Gelenken:* Immer nur ein Bein in der Luft, ein weiter Ausfallschritt fängt den Sturz ab. *Sieben Fächerlappen:* Öffnen sich zu dir, bei Scheu klappen sie als Tüte über den Kopf. *Rüssel:* Tastet, rollt sich ein und richtet umgeknickte Blumen wieder auf.
- **Maße (Breite × Höhe × Länge):** 1,5 × 2,1 × 1,8 Studs
- **Farben:** `#8A9468` Körper · `#E0AE3C` Fächer · `#8C5A22` Adern, Rand · `#8E3F73` Rüsselspitze (Signal)

## Lillop (`lillop`), ungewöhnlich
![Lillop](lillop.png)

Ein flacher Wasserkrabbler, der seinen lebenden Rückenschild wie ein schiefes Seerosenblatt über sich trägt. Der Schild hat Blattadern, einen hochgebogenen Rand und hinten eine Kerbe, durch die das Atemrohr ragt, darunter sitzen vier Augen in einer Reihe. Es rudert in ruhigen Zügen und lässt kleine Tiere mitfahren, dann fährt es vorsichtiger.

- **Beim Fang:** Ein Seerosenblatt treibt gegen den Wind. Der Rand hebt sich, darunter glänzt eine Reihe dunkler Augen.
- **Bewegung:** *Schild am hinteren Gelenk:* Kippt wie ein Deckel hoch, bis man die Augenreihe sieht, klappt bei Scheu flach auf den Boden. *Vier Ruderbeine:* Ziehen paarweise durch, treiben dann. An Land hüpft es mit allen vieren zugleich. *Atemrohr:* Dreht sich und bleibt als Letztes draußen.
- **Maße (Breite × Höhe × Länge):** 2,6 × 2,0 × 2,6 Studs
- **Farben:** `#2F664C` Schild · `#93A65A` Schildrand, Adern · `#7A5A4A` Körper · `#B8486A` Unterseite (Signal)

## Hummbo (`hummbo`), selten
![Hummbo](hummbo.png)

Ein schwerer Käferverwandter mit vier schmalen Flügeln und sechs Beinen, die er im Flug einfach hängen lässt. Unter dem kleinen Kopf hängt ein hohler Trommelbauch, zwischen den Panzerringen spannt sich Haut, die beim Summen schwingt. Er sackt nach jedem Ton etwas ab, fliegt in Bögen von Blüte zu Blüte und singt immer einen Ton daneben.

- **Merkmal:** Der Bauch ist eine echte Trommel: Vorn spannt sich ein großes rundes Fell, das im Takt des Summens aufglüht.
- **Beim Fang:** Die Blüten zittern im Takt. Dann hebt sich ein kleiner Kopf heraus, und unten glimmt die Trommel zwischen den Stielen.
- **Bewegung:** *Trommelfell und Spalten:* Glühen und wölben sich im Takt, bei Scheu dunkel und still. *Trommelbauch am Brustgelenk:* Schwingt beim Fliegen nach, kippt beim Landen nach vorn. *Vier Flügel:* Schlagen paarweise versetzt, ein Drittel schlagen, zwei Drittel gleiten.
- **Maße (Breite × Höhe × Länge):** 2,8 × 2,2 × 1,5 Studs
- **Farben:** `#B87F2C` Panzerringe · `#3A2A20` Kopf, Beine · `#7F5A2A` Schulter, Flügel · `#D9C48E` Flügelhaut · `#E8743A` Trommelhaut (Signal)

## Glubbin (`glubbin`), selten
![Glubbin](glubbin.png)

Ein langer, flacher Molch aus dem Bach, der auf langen Fingern über den Grund läuft. Der Flossensaum wächst aus dem Rücken und läuft hoch um den ganzen Schwanz, der Kopf ist breit und flach mit weitem Maul. Er legt den Kopf schief, hört zu und vergisst dabei, den Mund zuzumachen.

- **Merkmal:** Sechs Kiemenäste stehen wie ein Geweih aus rotem Farn um den Kopf, an den Spitzen glimmen Lichtpunkte.
- **Beim Fang:** Unter dem Überhang wedelt roter Farn, der keiner ist. Dann schiebt sich der breite Kopf aus dem Bach, Blasen steigen auf.
- **Bewegung:** *Sechs Kiemenäste am Kopf:* Fächern bei Neugier nach vorn, liegen bei Scheu flach am Hals. *Schwanz in vier Gliedern:* Welle von vorn nach hinten, jedes Glied etwas später und weiter. *Unterkiefer und Kopf:* Der Kopf kippt schief, das Maul steht einen Spalt offen.
- **Maße (Breite × Höhe × Länge):** 2,7 × 2,0 × 4,0 Studs
- **Farben:** `#206A6B` Rücken · `#DCD2B4` Bauch · `#123E43` Marmorierung · `#D6583C` Kiemen (Signal) · `#FFB48A` Kiemenlicht

## Noctulip (`noctulip`), episch
![Noctulip](noctulip.png)

Halb Tier, halb Pflanze: ein Bündel aus sechs Wurzelfüßen, ein biegsamer Stiel und ein Kopf aus fünf ledrigen Lappen. Hinter den Lappen sitzen die Lichtorgane, mit denen es Nachtfalter anlockt, zwischen ihnen liegen fünf Augenpunkte. Es gleitet ohne zu schwanken, gähnt mit dem ganzen Kopf und hält still, wenn Falter auf ihm sitzen.

- **Merkmal:** Der Kopf klappt auf wie eine Blüte, und darin schlägt ein grün leuchtendes Herz an Fäden, das man weit durch den Wald sieht.
- **Beim Fang:** Im dunklen Farn geht ein grüner Spalt auf. Falter kreisen darum, dann öffnet sich Lappen für Lappen der Kopf.
- **Bewegung:** *Fünf Lappen am Kelch:* Öffnen sich nachts einzeln nacheinander, bei Scheu bleibt nur ein Lichtspalt. *Stiel in zwei Gelenken:* Neigt den Kopf zu dir herunter, folgt dir langsam. *Sechs Wurzelfüße:* Kriechen wellenförmig, der Stiel bleibt dabei ruhig.
- **Maße (Breite × Höhe × Länge):** 1,7 × 2,5 × 2,1 Studs
- **Farben:** `#4B3050` Lappen außen · `#8C5B86` Lappen innen · `#3D5A3E` Stiel · `#8A6A3C` Wurzelfüße · `#CFE88A` Leuchtherz (Signal)

## Pearlo (`pearlo`), episch
![Pearlo](pearlo.png)

Ein Krebstier, das mit einer großen, schief getragenen Doppelschale verwachsen ist. Innen überzieht es ein Leuchtorgan mit Kalk, das ist die Perle, zwei lange Stielaugen spähen über den Schalenrand. Es geht seitlich, setzt die Beine sehr genau und putzt die Perle mit zwei Bürstenarmen. Sein Stolz: Du sollst sie gut sehen.

- **Merkmal:** In der aufgeklappten Schale liegt eine Perle, groß wie ein Kopf, und ihr warmes Licht streift über Rippen aus Perlmutt.
- **Beim Fang:** Zwischen den Steinen der Höhle steht ein warmer Lichtspalt. Die Schale geht auf, und zwei Stielaugen schieben sich hoch.
- **Bewegung:** *Obere Schale am Schloss hinten:* Geht bei Neugier weiter auf, das Licht fällt auf dich. Bei Scheu klappt sie zu. *Zwei Bürstenarme:* Putzen die Perle in kleinen Kreisen, auch im Stehen. *Stielaugen:* Drehen einzeln und rutschen beim Schließen als Letztes hinein.
- **Maße (Breite × Höhe × Länge):** 2,5 × 2,4 × 1,8 Studs
- **Farben:** `#5C5A45` Schale außen · `#E2D6BF` Schale innen · `#6E9FA3` Perlmuttrand · `#9A5F4B` Körper, Beine · `#FFE9B0` Perle (Signal)

## Solmellow (`solmellow`), legendär
![Solmellow](solmellow.png)

Ein schwebender Verwandter des Faultiers ohne Beine, dessen Kragen aus elf dicken Hautstrahlen tagsüber Sonne sammelt. Die warme Luft unter dem Kragen trägt ihn, der Körper läuft nach unten in einen Fellschweif aus, die Arme sind länger als der ganze Rumpf. Nichts an ihm ist hastig, und doch wird es still, wenn er kommt: Steine werden warm, die Luft flimmert.

- **Merkmal:** Ein Kranz aus elf rissigen Glutstrahlen, und in der offenen Brust brennt hinter Rippen aus Horn eine kleine Sonne.
- **Beim Fang:** Man sieht es nicht. Zwischen den Felsen glüht es, die Luft flimmert und kleine Steine steigen auf.
- **Bewegung:** *Elf Strahlen:* Atmen einzeln nacheinander: auf beim Einatmen, zu beim Ausatmen. *Arme: Schulter und Ellbogen:* Hängen und schwingen nach, breiten sich aus, wenn es neugierig wird. *Hornrippen:* Öffnen sich bei Zutrauen und geben die Sonne frei, bei Scheu schließen sie.
- **Maße (Breite × Höhe × Länge):** 3,5 × 3,4 × 1,5 Studs
- **Farben:** `#6A3B20` Fell · `#D8902E` Strahlen · `#F3C566` Strahlenspitzen · `#35252A` Gesicht, Hände · `#FFC65A` Glut, Adern (Signal)

# Pink Dunes
Alle auf einen Blick: [sammelblatt_pink_dunes.png](sammelblatt_pink_dunes.png)

## Razkorn (`razkorn`), mythisch
![Razkorn](razkorn.png)

Ein Knöchelgänger aus den Rosenfelsen, mit hohen Schultern, abfallendem Rücken und einem Kopf, der tief davor hängt. Seine Haut sind Platten aus Basalt, dazwischen glühen die Fugen, ein Maul sieht man nicht, nur eine Naht. Es geht sehr langsam und völlig lautlos, der Wind hört auf, und es setzt die Hand neben kleinen Tieren ab, nie darauf.

- **Merkmal:** Auf den Schultern trägt es eine Krone aus abgebrochenen Basaltsäulen. Steht es still, ist es ein Fels unter Felsen.
- **Beim Fang:** Ein Felsen zu viel zwischen den Felsen. Vier schmale Glutspalte gehen auf, und der Wind hört auf.
- **Bewegung:** *Kopf am tiefen Hals:* Dreht sich allein zu dir, der Körper bleibt stehen. Kein Blinzeln. *Arme: Schulter, Ellbogen, Knöchel:* Passgang, jede Faust wird erst abgelegt, dann belastet. *Fugenglut:* Atmet langsam, bei Scheu erlischt sie bis auf einen Spalt.
- **Maße (Breite × Höhe × Länge):** 4,8 × 4,0 × 6,1 Studs
- **Farben:** `#2A242B` Platten · `#54454A` Bruchkanten · `#7A2E22` Heiße Ränder · `#FF5A2E` Fugen, Augen (Signal)

# Crystal Hollow
Alle auf einen Blick: [sammelblatt_crystal_hollow.png](sammelblatt_crystal_hollow.png)

## Prizzle (`prizzle`), gewöhnlich
![Prizzle](prizzle.png)

Eine kräftige Höhlenschrecke, deren Knie im Sitzen höher stehen als der Rücken. Auf dem Rücken wächst ein Prisma aus klarem Chitin, das jedes Licht zerlegt, sie putzt es ständig mit den Vorderbeinen. Sie stellt sich ins Licht, lässt den Fleck über die Wand wandern und springt ihm ohne Anlauf hinterher.

- **Beim Fang:** Ein Lichtfleck läuft über die Wand. Zwischen den Kristallen steht einer, der sich putzt.
- **Bewegung:** *Prisma am Rücken:* Kippt zur Seite, bis der Lichtfleck auf dir liegt, bei Scheu klappt es flach nach hinten. *Sprungbein: Hüfte und Knie:* Zusammengefaltet im Sitzen, beim Sprung in einem Zug gestreckt. *Fühler:* Tasten einzeln, zucken bei Warnung steil nach oben.
- **Maße (Breite × Höhe × Länge):** 1,4 × 1,8 × 2,6 Studs
- **Farben:** `#434E68` Panzer · `#8A93A8` Beine · `#232A3C` Kopf, Gelenke · `#C4EEF2` Prisma (Signal)

## Glintle (`glintle`), gewöhnlich
![Glintle](glintle.png)

Ein Tier ohne Arme und Beine: oben ein einziges großes Auge, unten ein aufgerollter Schwanz, der zugleich Fuß und Feder ist. Drei Lidblätter schließen sich um das Auge wie die Blende einer Kamera. Es federt auf der Stelle, um besser zu sehen, zwinkert Lichtern zu und wartet ernsthaft auf Antwort.

- **Beim Fang:** Zwischen den Spitzen geht ein grünes Auge auf, schließt sich drehend und geht wieder auf.
- **Bewegung:** *Drei Lidblätter:* Gehen bei Neugier ganz auf, blinzeln drehend und schließen sich bei Scheu bis auf einen Punkt. *Schwanzspirale, zwei Windungen:* Staucht sich und schnellt hoch, oben und unten etwas versetzt. *Kopf am Hals:* Bleibt beim Federn fast still, der Körper arbeitet darunter.
- **Maße (Breite × Höhe × Länge):** 1,4 × 1,7 × 1,6 Studs
- **Farben:** `#25406B` Haut · `#8397BE` Bauch · `#1A2140` Schwanzspitze · `#A6E07C` Iris (Signal)

## Fungloo (`fungloo`), gewöhnlich
![Fungloo](fungloo.png)

Ein Höhlentier, das mit einem Pilz zusammenlebt: Er wächst ihm aus dem Rücken und sitzt schief über dem Kopf, am Rand ein zweiter, kleiner. Es geht auf den Fingerknöcheln, die langen Arme tragen mehr Gewicht als die kurzen Beine. Es kratzt Moos von der Wand und füttert den Pilz damit, bevor es selbst frisst.

- **Beim Fang:** Ein Pilz zu viel im Pilzhain. Eine Hand schiebt den Hut hoch, und darunter schaut jemand heraus.
- **Bewegung:** *Großer Hut am Nacken:* Wird bei Neugier mit einer Hand hochgeschoben, sinkt bei Scheu bis auf den Boden. *Arme: Schulter und Ellbogen:* Setzen die Knöchel auf und ziehen den Körper nach. *Lamellenbart:* Schwingt beim Gehen nach, zittert bei Warnung.
- **Maße (Breite × Höhe × Länge):** 2,0 × 1,9 × 1,6 Studs
- **Farben:** `#6A4238` Hut · `#B5AE9F` Haut · `#7C6A5C` Arme · `#45C9B8` Lamellen (Signal)

## Chimbo (`chimbo`), ungewöhnlich
![Chimbo](chimbo.png)

Ein Schweber mit harter, hoher Glocke, in der geschützt der weiche Körper sitzt, durch fünf Schlitze sieht man ihn arbeiten. Darunter hängen fünf steife Kalknadeln in verschiedener Länge, und ein Klöppel, der zugleich Greifarm ist. Er steigt mit einem Stoß, sinkt langsam, und wo zwei sich treffen, stimmen sie sich aufeinander ein.

- **Beim Fang:** Ein Ton, dann noch einer. Zwischen den Kristallen steigt eine Glocke auf und sinkt langsam zurück.
- **Bewegung:** *Glocke:* Zieht sich beim Stoß kurz zusammen, kippt leicht in die Flugrichtung. *Fünf Stäbe am Rand:* Schwingen einzeln nach und schlagen an. Bei Scheu verschwinden sie in der Glocke. *Klöppel:* Greift, tastet und schlägt den nächsten Ton an.
- **Maße (Breite × Höhe × Länge):** 1,1 × 2,1 × 1,1 Studs
- **Farben:** `#647D9C` Schale · `#3C4A66` Rippen · `#D0E5EC` Stäbe · `#8E68D6` Innenkörper (Signal)

## Flapsi (`flapsi`), ungewöhnlich
![Flapsi](flapsi.png)

Ein Höhlenflieger, der wie ein Ahornsamen fliegt: Drei lange Flügel sitzen auf einem drehbaren Ring im Nacken, der Körper darunter bleibt ruhig. Er sieht schlecht und hört sehr gut, das gefaltete Nasenblatt schickt die Töne aus, die großen Ohren fangen sie wieder ein. Er schraubt sich hinauf, sinkt trudelnd zurück, und nach jeder Landung ist ihm kurz schwindelig.

- **Beim Fang:** Etwas trudelt zwischen die Pilze und hält sich fest. Über den Hüten drehen sich noch langsam drei Flügel aus.
- **Bewegung:** *Halsring mit drei Flügeln:* Dreht sich als Ganzes, schnell beim Steigen, langsam beim Trudeln. *Flügel am Ring:* Kippen einzeln, bei Scheu falten sie sich zu einer Knospe um den Körper. *Nasenblatt und Ohren:* Zittern beim Orten, drehen sich bei Warnung steil nach vorn.
- **Maße (Breite × Höhe × Länge):** 3,0 × 2,1 × 2,6 Studs
- **Farben:** `#3D3654` Körper · `#877BA8` Flügel · `#221D33` Flügelspitzen · `#DB5E76` Nasenblatt (Signal)

## Opalou (`opalou`), selten
![Opalou](opalou.png)

Ein Kriecher der nassen Kristallgänge, der ein schief stehendes Turmgehäuse auf einem langen, gewellten Muskelfuß trägt. Jede jüngere Windung ist glatter und farbiger als die davor, die alte Spitze ist abgebrochen und verheilt. Es gleitet in einer einzigen langen Welle, der Turm neigt sich in Kurven etwas zu spät, und es kehrt um, wenn du nicht mitkommst.

- **Merkmal:** In der Mündung brennt Opalfeuer, und es wandert durch die Nähte Windung für Windung den Turm hinauf.
- **Beim Fang:** Ein Kristall, der wandert. Erst glimmen seine Nähte auf, dann schieben sich zwei Stielaugen zwischen den Spitzen hervor.
- **Bewegung:** *Fuß, vorn und hinten:* Eine Welle läuft durch den Saum, der Kopf hebt sich und sucht. *Turm auf dem Fuß:* Neigt sich in der Kurve und pendelt langsam nach. *Vier Fühler:* Strecken sich bei Neugier, bei Scheu zieht sich alles ein und ein Deckel schließt die Mündung.
- **Maße (Breite × Höhe × Länge):** 1,4 × 2,3 × 3,0 Studs
- **Farben:** `#22505C` Gehäuse · `#5C6374` Fuß · `#7E6BC8` Opalflecken · `#9FB3B8` Lippe, Saum · `#E08A5C` Opalfeuer (Signal)

## Lumello (`lumello`), selten
![Lumello](lumello.png)

Eine pralle Höhlenraupe aus sechs Gliedern, die sich an einem einzigen Faden von der Decke abseilt. Am Bauch jedes Glieds sitzt ein Leuchtorgan hinter einer Hautblende, vorn halten sechs kurze Greiffüße alles fest, was sie berühren. Sie spannt sich über den Stein, lässt sich auf Augenhöhe herab und leuchtet dir den Boden vor den Füßen aus, nicht sich selbst.

- **Merkmal:** Sechs Laternen hängen unter ihrem Bauch wie eine Perlenkette und gehen von vorn nach hinten einzeln an.
- **Beim Fang:** Im dunklen Pilzhain geht ein grünes Licht an, dann noch eins. Sie hängt am Faden und beleuchtet deinen Weg.
- **Bewegung:** *Sechs Glieder:* Stauchen und strecken sich nacheinander, jedes etwas später als das davor. *Laternen:* Blenden öffnen sich einzeln von vorn nach hinten, bei Scheu schließen alle. *Faden am Hinterende:* Lässt sie sinken und pendeln, bei Scheu rollt sie sich daran nach oben.
- **Maße (Breite × Höhe × Länge):** 1,2 × 2,3 × 2,3 Studs
- **Farben:** `#24403D` Haut · `#4E6E62` Glieder oben · `#B9A77C` Kopfkapsel, Faden · `#6CEBAE` Bauchlaternen (Signal)

## Quartzel (`quartzel`), episch
![Quartzel](quartzel.png)

Ein Kletterer der Kristallwände mit kurzem, starkem Rumpf, steilen Schultern und sehr beweglichen Fesseln. Hörner, Hufe und Schulterplatte sind Quarz, der langsam nachwächst und bei jedem Aufprall klingt. Es stellt alle vier Hufe auf einen Punkt, prüft, springt, und schwierige Wege nimmt es zweimal, offenbar weil es sie mag.

- **Merkmal:** Aus den Schultern wachsen Quarzspitzen wie ein Panzer, und die zwei Hörner zeigen nach vorn wie Lanzen, in denen Licht steht.
- **Beim Fang:** Ein heller Ton, ein Lichtring auf dem Stein. Zwei Spitzen zwischen den Kristallen drehen sich um und schauen dich an.
- **Bewegung:** *Beine: vier Hufe auf einem Punkt:* Zusammenziehen, strecken, mit weichen Fesseln landen. *Kopf am steilen Hals:* Senkt die Hörner zum Prüfen, schaut nach dem Sprung zurück. *Horn- und Plattenlicht:* Blitzt bei jedem Aufprall auf und klingt dann langsam ab.
- **Maße (Breite × Höhe × Länge):** 1,1 × 2,6 × 2,9 Studs
- **Farben:** `#5D5678` Fell · `#BFB9CE` Bauch, Fesseln · `#34304A` Schnauze, Kiefer · `#7ADDEB` Quarz (Signal) · `#C9FBFF` Hornspitzen, Adern

## Starloom (`starloom`), episch
![Starloom](starloom.png)

Ein Weber der tiefen Höhlen: ein kleiner, pelziger Spindelkörper, getragen von acht hohen Beinbögen mit weichen Tastpolstern. Sein Faden speichert Sternenlicht, zwischen den Hinterbeinen spannt er daraus ein Netz wie ein Segel. Er geht sehr langsam, setzt jedes Bein einzeln ab und legt nachts Decken aus Licht über kleine schlafende Tiere.

- **Merkmal:** Zwischen den Hinterbeinen steht ein leuchtendes Netz wie ein Segel, das man durch die ganze Höhle sieht.
- **Beim Fang:** Über den schlafenden Pilzen hängt auf einmal ein Netz aus Licht. Zwei kleine Hände ziehen den Faden nach.
- **Bewegung:** *Acht Beine, je Hüfte und Knie:* Immer nur ein Bein in der Luft, das Polster tastet, bevor es steht. *Zwei Taster vorn:* Arbeiten wie Hände und spannen einen Faden, den sie dir zeigen. *Netzsegel:* Spannt sich beim Weben, fällt bei Scheu zusammen, das Licht geht aus.
- **Maße (Breite × Höhe × Länge):** 4,1 × 2,8 × 3,6 Studs
- **Farben:** `#2B3468` Körper · `#5364A6` Beinringe · `#9DA8D2` Tastpolster · `#FFEFAE` Faden, Netz (Signal)

## Kaleidoo (`kaleidoo`), legendär
![Kaleidoo](kaleidoo.png)

Ein riesiger Nachtfalter mit pelziger Brust, eingerolltem Rüssel und sechs Flügeln, die sich überlappen wie eine Rosette. Jeder Flügel trägt Reihen sechseckiger Schuppen, die einzeln umklappen und eine zweite Farbe zeigen. Schlägt er auf, läuft eine Welle aus Farben über die Höhlenwände, und nach einer Weile trägt das Muster die Farben, die du trägst.

- **Merkmal:** Sechs Flügel voller Sechseckschuppen, und über alle läuft eine Welle, in der jede Schuppe einzeln von Violett nach Türkis umklappt.
- **Beim Fang:** Eine Schieferplatte an der Wand klappt auf. Dahinter dreht sich ein Muster aus Licht, und die ganze Höhle bekommt Farben.
- **Bewegung:** *Sechs Flügel: oben, Mitte, unten:* Schlagen langsam und versetzt, bei Neugier gehen alle sechs auf. *Schuppenfelder:* Klappen reihenweise um, die Welle wandert von der Brust zum Saum. *Fühler und Rüssel:* Fühler fächern zu dir, der Rüssel rollt sich aus und tastet.
- **Maße (Breite × Höhe × Länge):** 5,0 × 3,5 × 1,3 Studs
- **Farben:** `#38242E` Brust, Rückseite · `#3F3591` Schuppen, Seite A · `#2AA9BB` Schuppen, Seite B · `#9CC6DC` Schuppenkanten · `#EDAE55` Flügelsaum (Signal)

# Frost Lake
Alle auf einen Blick: [sammelblatt_frost_lake.png](sammelblatt_frost_lake.png)

## Chillop (`chillop`), gewöhnlich
![Chillop](chillop.png)

Ein Quellenhocker, der den halben Tag bis zur Brust im warmen Wasser sitzt und die langen Arme um sich selbst schlingt. Das Deckfell hängt als Haube weit über das nackte dunkle Gesicht, an den Spitzen sitzt Reif, und die nackten Hände sind vom warmen Wasser rot. Er rutscht im Sitzen an alles heran, was warm ist, und macht anderen dabei Platz.

- **Beim Fang:** Im Dampf über dem warmen Becken sitzt ein Fellberg. Zwei rote Hände strecken sich dir entgegen wie zu einem Feuer.
- **Bewegung:** *Arme an Schulter und Ellbogen:* Liegen gekreuzt vor dem Bauch, bei Neugier strecken sich beide Hände flach nach vorn. *Fellhaube am Scheitel:* Hängt über die Brauen, bei Scheu zieht er sie mit einer Hand ganz über das Gesicht. *Rumpf:* Zittert in kurzen Wellen von unten nach oben, dabei fällt der Reif ab.
- **Maße (Breite × Höhe × Länge):** 1,8 × 1,8 × 1,8 Studs
- **Farben:** `#879DAD` Fell · `#DCE7EB` Reifspitzen · `#5E4048` Gesicht, Füße · `#D4664A` Hände (Signal)

## Flurrbo (`flurrbo`), gewöhnlich
![Flurrbo](flurrbo.png)

Ein schlanker Schneemarder mit krummem Rücken, kurzen Grabbeinen und einem runden Fettschwanz. Sein dichtes Fell hält Schnee fest, darum rollt er sich am Hang ein und kommt unten als Schneekugel an, der Schwanz dient dabei als Kissen. Unten platzt der Schnee ab, er schüttelt sich und läuft im Buckelgalopp sofort wieder hinauf.

- **Beim Fang:** Hinter der Wehe reckt sich ein langer Hals. Der Marder steht auf den Hinterbeinen und wittert, die roten Pfoten hängen vor der Brust.
- **Bewegung:** *Rumpf vorn und hinten:* Knickt in der Mitte: Buckelgalopp, Aufrichten und Einrollen kommen aus diesem einen Gelenk. *Hals und Kopf:* Reckt sich beim Aufstehen senkrecht nach oben, die Schnauze wittert im Kreis. *Fettschwanz:* Stützt beim Stehen wie ein drittes Bein, liegt beim Rollen unter dem Kopf.
- **Maße (Breite × Höhe × Länge):** 0,9 × 1,8 × 3,3 Studs
- **Farben:** `#D9CDB8` Fell · `#9A8E80` Bauch, Stirn · `#4B5665` Schnauze, Krallen · `#B2543A` Pfoten (Signal)

## Mittsy (`mittsy`), gewöhnlich
![Mittsy](mittsy.png)

Ein flügelloser Nestbauer, der auf zwei festen Füßen durch den Schnee stapft. Um den Hals trägt er einen riesigen roten Kragen aus dichten Federn, darüber sitzt ein schmaler Kopf mit langem, gebogenem Schnabel. Mit dem Schnabel flicht er Zweige, Moos und verlorene Fäden zu Nestern und zupft zwischendurch den Kragen zurecht.

- **Beim Fang:** Zwischen den jungen Fichten leuchtet etwas Rotes. Darüber ruckt ein schmaler Kopf mit einem Zweig im Schnabel.
- **Bewegung:** *Kragen, vorn und hinten:* Plustert über die Größe auf doppelte Breite auf, bei Scheu schließt er sich über dem Kopf. *Hals und Kopf:* Ruckt bei jedem Schritt vor und zurück, der Schnabel zupft und flicht. *Bein an der Hüfte:* Fester, kurzer Schritt, der Fuß setzt mit gespreizten Zehen auf.
- **Maße (Breite × Höhe × Länge):** 1,7 × 1,8 × 1,7 Studs
- **Farben:** `#4E637D` Gefieder · `#9FB0BF` Brust · `#D3C5A8` Schnabel, Füße · `#B03A38` Halskrause (Signal) · `#AEB6BD` Auge

## Plungo (`plungo`), ungewöhnlich
![Plungo](plungo.png)

Ein fester, runder Stoßtaucher, der an Land auf zwei kräftigen Armflossen robbt. Auf der Stirn sitzt eine harte Platte, mit der er dünnes Eis von oben durchschlägt, und am Schwanz stehen vier Flossen über Kreuz. Er schiebt sich an den Rand, zählt sichtbar an und wirft sich ins Loch, und dass es kalt ist, merkt er jedes Mal neu.

- **Beim Fang:** Im Eisloch schnaubt es. Ein runder Kopf mit gelber Stirnplatte legt sich auf die Kante, die Augen schauen unter dem Rand hervor.
- **Bewegung:** *Rumpf auf den Armflossen:* Stemmt sich vorn hoch, wippt dreimal und kippt dann kopfüber nach vorn. *Helmplatte mit Kopf:* Senkt sich vor dem Sprung, bei Scheu zeigt nur noch die Platte zu dir. *Schwanzkreuz:* Die vier Flossen spreizen sich beim Anzählen und legen sich im Sprung an.
- **Maße (Breite × Höhe × Länge):** 2,3 × 2,1 × 3,8 Studs
- **Farben:** `#244F78` Rücken · `#C9D7DC` Bauch · `#13304D` Flossen · `#DCA23A` Helmplatte (Signal)

## Glissy (`glissy`), ungewöhnlich
![Glissy](glissy.png)

Ein otterlanger Gleiter, der auf seinem glatt verhornten Bauch über Eis und Schnee rutscht. An beiden Seiten laufen zwei Hautkufen entlang, die vorn hochgebogen sind wie bei einem Schlitten, mit ihnen lenkt er, der flache Schwanz bremst. Er nimmt zwei Schritte Anlauf, legt sich in die Kurve und schaut nach jeder Drehung, ob jemand zugesehen hat.

- **Beim Fang:** Eine frische Spur endet an der Wehe. Dahinter hebt sich ein Kopf mit dunkler Maske, daneben stehen zwei hochgebogene Kufen.
- **Bewegung:** *Kufe an der Bauchkante:* Dreht sich flach zum Gleiten, stellt sich zum Lenken schräg und bei Scheu hoch wie ein Schild. *Hals und Kopf:* Liegt beim Gleiten flach nach vorn, hebt sich danach und schaut über die Schulter zurück. *Schwanz:* Drückt zum Bremsen flach in den Schnee und schlägt die Drehung am Ende.
- **Maße (Breite × Höhe × Länge):** 2,2 × 2,1 × 4,6 Studs
- **Farben:** `#4B9382` Fell · `#E0EAE3` Hornbauch, Kufen · `#25504A` Maske, Pfoten · `#8A4E9C` Linie, Kufen (Signal) · `#D8B454` Auge

## Sealumi (`sealumi`), selten
![Sealumi](sealumi.png)

Eine schwere Tiefenrobbe, die sich an Land auf zwei langen Vorderflossen aufrichtet. Von den Backen bis zur Flanke laufen auf jeder Seite zwei Reihen Leuchtorgane, und um die Schnauze stehen dicke Tasthaare in zwei breiten Fächern. Unter dem Eis spricht sie mit Licht, und wer sie streichelt, sieht an den Reihen, wo sie es mag.

- **Merkmal:** Zwei Lichtreihen je Seite laufen von den Backen über den Hals bis zur Flanke und antworten dir wie eine Lichterkette.
- **Beim Fang:** Unter dem Eis wandert eine Lichterkette. Dann steht sie aufrecht im Loch, die Tasthaare gespreizt, und die Reihen leuchten bis zu den Backen.
- **Bewegung:** *Leuchtreihe, links und rechts:* Das Licht läuft Punkt für Punkt von hinten nach vorn zu den Backen, bei Scheu geht es aus. *Rumpf, Hinterkörper:* Robbt in Wellen, wirft sich auf die Seite und hebt beim Horchen die Schwanzflossen. *Vorderflosse:* Stützt die Brust, klatscht flach aufs Eis und rudert im Wasser weit aus.
- **Maße (Breite × Höhe × Länge):** 2,9 × 2,4 × 4,2 Studs
- **Farben:** `#364A64` Fell · `#93A6B6` Flecken, Tasthaare · `#1C2A3D` Flossen · `#62E8CB` Leuchtreihen (Signal)

## Hushoo (`hushoo`), selten
![Hushoo](hushoo.png)

Ein lautloser Jäger vom Seeufer, dessen ganzes Gesicht ein flacher, hohler Schalltrichter aus steifen Federn ist. Der Schnabel sitzt klein in der Mitte, die Augen weit außen am Tellerrand, die Schwungfedern sind weich und an den Kanten gefranst. Ein Flügelschlag, dann gleitet es lange und tief ohne einen Ton, und im Sitzen dreht es nur den Kopf.

- **Merkmal:** Der Gesichtsteller ist breiter als der ganze Rumpf. Er neigt ihn zur Seite, weiter als man erwartet, um dir zuzuhören.
- **Beim Fang:** Zwischen zwei Fichten steht ein heller Teller und neigt sich langsam zur Seite. Zwei orange Ringe sehen dich an.
- **Bewegung:** *Gesichtsteller, zwei Hälften:* Neigt sich weit zur Seite, bei Scheu klappt er schmal zusammen wie ein abgebrochener Ast. *Flügel: Schulter und Handgelenk:* Ein Schlag, dann langes Gleiten. Die Fransen der Kanten zittern nach. *Kopf auf dem Rumpf:* Dreht sich allein, der Körper bleibt still.
- **Maße (Breite × Höhe × Länge):** 5,4 × 2,4 × 1,7 Studs
- **Farben:** `#A9AFBD` Gefieder · `#DDE1E6` Bänder, Tellerfläche · `#4A4F61` Tellerrand, Schnabel · `#E0942F` Iris (Signal)

## Lunafin (`lunafin`), episch
![Lunafin](lunafin.png)

Ein schmaler Tiefenfisch mit silbernen Flanken, dessen Rückenflosse und Schwanz zu einer einzigen großen Sichel verwachsen sind. Zwei fadenlange Brustflossen tasten weit voraus, von vorn ist er kaum breiter als ein Strich. Nachts hebt er sich langsam aus dem Eisloch, zieht in der kalten Luft eine Schleife und hält auf dem Weg nach oben kurz an, um dich anzusehen.

- **Merkmal:** Die Schwanzflosse steht als leuchtende Mondsichel um den ganzen Körper, doppelt so hoch wie der Fisch selbst.
- **Beim Fang:** Aus dem schwarzen Wasser steigt eine helle Sichel. Dann dreht sie sich, und davor schwimmt ein Fisch.
- **Bewegung:** *Sichel am Schwanzstiel:* Schwingt langsam als Ganzes, die beiden Spitzen kommen zuletzt an. *Körper:* Nur eine flache Welle, der Kopf bleibt fast still. *Zwei Fadenflossen:* Tasten einzeln voraus, legen sich bei Scheu an den Bauch.
- **Maße (Breite × Höhe × Länge):** 0,9 × 2,7 × 4,8 Studs
- **Farben:** `#1D2C54` Rücken · `#B4C6DC` Flanken · `#4C648F` Flossen · `#8FA9BF` Augenring · `#FFF0BA` Flossensaum (Signal)

## Auroo (`auroo`), episch
![Auroo](auroo.png)

Ein schlanker Läufer der Schneehänge mit hohen Beinen, langem Hals und gespreizten Zehen, die auf dem Schnee nicht einsinken. Vom Nacken bis zum Schwanz tragen acht dünne Hautbänder Leuchtzellen, sie wehen ihm nach wie ein Stück Himmel. Zum Heulen legt er den Kopf zurück, der Kehlsack leuchtet, und danach schaut er nach oben, ob es gewirkt hat.

- **Merkmal:** Acht leuchtende Bänder wehen vom Nacken bis zum Schwanz hinter ihm her wie ein Polarlicht, das mitläuft.
- **Beim Fang:** Über der Wehe weht ein grünes Band, obwohl kein Wind geht. Davor hebt sich ein schmaler, dunkler Kopf.
- **Bewegung:** *Acht Schleierbänder am Rückgrat:* Laufen jedem Schritt einen Takt hinterher, breiten sich bei Neugier aus, liegen bei Scheu eng an. *Hals und Kopf:* Hoch beim Traben, senkt sich auf deine Höhe, wenn er dich prüft. *Kehlsack:* Füllt sich beim Heulen und leuchtet im Takt des Tons.
- **Maße (Breite × Höhe × Länge):** 1,0 × 2,7 × 3,4 Studs
- **Farben:** `#35505A` Fell · `#8FA8A8` Bauch, Beine · `#1B2E36` Gesicht · `#6A5AB0` Schleier innen · `#5ADB9E` Schleiersaum (Signal)

## Polaroo (`polaroo`), legendär
![Polaroo](polaroo.png)

Ein schwerer Eisgänger zwischen Bär und Moschusochse, mit hohen Schultern und einem Kopf, der tief davor hängt. Sein Fell hängt in dicken Platten bis zu den Knien, am Kinn wächst ein Bart aus Eiszapfen, das Geweih friert jeden Winter aus seinem Atem neu. Er geht langsam, der Schnee sackt unter ihm, und dann schiebt er dir mit der Schnauze vorsichtig eine Schneekugel zu.

- **Merkmal:** Ein breites, schiefes Geweih aus blauem Eis, gewachsen aus gefrorenem Atem. Links ist eine Stange abgebrochen.
- **Beim Fang:** Über den jungen Fichten steht ein blaues Geweih. Dann hebt sich darunter ein breiter Kopf, und der Schnee sackt.
- **Bewegung:** *Kopf am tiefen Hals:* Senkt das Geweih zur Seite und schiebt die Schneekugel an, bei Scheu dreht er dir den Rücken zu. *Fellplatten:* Schwingen bei jedem Schritt einzeln nach, das macht das Gewicht. *Vier Beine mit breiten Tatzen:* Schwerer Schritt, jede Tatze wird erst aufgesetzt, dann belastet.
- **Maße (Breite × Höhe × Länge):** 3,2 × 3,6 × 4,4 Studs
- **Farben:** `#C9D5DE` Fell · `#768DA4` Fellschatten · `#3B4757` Gesicht, Tatzen · `#1F9BD1` Geweih (Signal) · `#BFE6F4` Eis, Reif · `#8FE9FF` Geweihspitzen, Atem

## Glaskrag (`glaskrag`), mythisch
![Glaskrag](glaskrag.png)

Eine hohe, vorgebeugte Gestalt aus schwarzem Eis, innen hohl, ohne Beine, unten läuft sie in eine Spitze aus. Der schmale Kopf gleicht dem eines Reihers und steckt tief in einem Kragen aus neun langen Glasklingen, die sich nie berühren. Es hängt still in der Luft, dreht sich, ohne sich zu bewegen, und der Schnee unter ihm bleibt unberührt.

- **Merkmal:** Neun Glasklingen stehen als Kragen um den Kopf, und zwischen ihnen steht Licht. Eine Klinge ist an der Spitze gebrochen.
- **Beim Fang:** Zwischen den Fichten stehen ein paar dunkle Klingen, und dazwischen ist Licht. Nichts bewegt sich, auch der Wind nicht.
- **Bewegung:** *Neun Klingen am Kragenlicht:* Verschieben sich bei jedem Polarlichtwechsel mit leisem Klirren, bei Scheu schließen sie sich über dem Kopf. *Kopf am dünnen Hals:* Dreht sich allein zu dir. Die zwei Augenspalten blinzeln nie. *Zwei lange Arme, Splitter:* Die Arme hängen fast reglos, die losen Splitter unten kreisen langsam.
- **Maße (Breite × Höhe × Länge):** 3,1 × 4,0 × 2,1 Studs
- **Farben:** `#121B2C` Schwarzes Eis · `#2F6678` Kanten · `#5C7F8E` Reif · `#6BFFD0` Licht im Kragen, Augen (Signal)
