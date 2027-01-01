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

## Sandoo (`sandoo`), gewöhnlich
![Sandoo](sandoo.png)

Ein Sandwurm, von dem man immer nur das vordere Drittel sieht: ein gebogenes Rohr aus festen Hautringen, oben ein flacher Schaufelkopf. Die Unterseite des Kopfes ist hart und schiebt den Sand, zwei kleine Grabflossen am Hals helfen beim Abtauchen. Er taucht ruckartig auf, oft mit dem Blick in die falsche Richtung, und dreht sich dann um.

- **Beim Fang:** Ein kleiner Hügel wandert durch den Sand und hält an. Dann schiebt sich der Schaufelkopf heraus und schaut in die falsche Richtung.
- **Bewegung:** *Rohr in vier Gliedern:* Welle von vorn nach hinten, bei Neugier wächst es höher und biegt sich zu dir. *Halslappen:* Spreizen sich beim Auftauchen, liegen beim Graben flach an. *Kopf:* Kippt beim Abtauchen nach unten und stößt die Schaufel in den Sand.
- **Maße (Breite × Höhe × Länge):** 1,5 × 1,8 × 1,2 Studs
- **Farben:** `#C48C62` Haut · `#98603F` Ringe · `#E2BC92` Schaufel, Bauch · `#D4533A` Halslappen (Signal)

## Pebbo (`pebbo`), gewöhnlich
![Pebbo](pebbo.png)

Eine große Assel mit fünf breiten Rückenplatten, die aussehen wie Kiesel, aber weich sind wie dickes Leder. Vorn schaut ein kurzer, stumpfer Kopf mit zwei Fühlern heraus, die wirken wie aufgereihter Kies. Bei Gefahr klappt sie zu, kullert den Hang hinab und glaubt dann, man sehe sie nicht, auch mitten auf dem Weg.

- **Beim Fang:** Ein Kiesel, der nicht ganz stillliegt. Eine Platte hebt sich, zwei Fühler tasten heraus.
- **Bewegung:** *Fünf Rückenplatten:* Schieben sich übereinander, beim Einrollen entsteht ein geschlossener Kiesel. *Zwei Fühler:* Tasten abwechselnd vor, sie kommen beim Öffnen zuerst heraus. *Sechs Beine:* Trippeln in zwei Dreiergruppen, kurze Stöße und viele Stopps.
- **Maße (Breite × Höhe × Länge):** 2,2 × 1,7 × 2,3 Studs
- **Farben:** `#6E6661` Platten · `#8F857C` Plattenkanten · `#DDBB9F` Haut · `#D8963A` Haut dazwischen (Signal)

## Breezlo (`breezlo`), gewöhnlich
![Breezlo](breezlo.png)

Ein federleichter Schirmflieger: zwölf steife, gefiederte Speichen stehen aus einem Knopf, darunter hängt an einem Stiel der kleine, hohle Körper. Mit vier Hakenfüßen hält er sich an Gras und Fels fest und wartet auf die nächste Böe, einen Hals hat er nicht. Er niest, und davon fliegt er weg, danach kommt er zu Fuß zurück.

- **Beim Fang:** Eine Blüte zu viel im trockenen Gras. Es niest darunter, und der Schirm hebt sich mit einem Ruck.
- **Bewegung:** *Zwölf Speichen am Knopf:* Klappen auf und zu wie ein Schirm, im Wind federn sie nach. *Stiel:* Pendelt, der Körper schwingt später als der Schirm. *Vier Hakenfüße:* Greifen zuerst zu, dann klappt der Schirm ein.
- **Maße (Breite × Höhe × Länge):** 1,8 × 1,8 × 1,7 Studs
- **Farben:** `#E6D8BF` Speichen · `#9E5843` Körper · `#5B3A35` Haken · `#F26A2A` Speichenspitzen (Signal)

## Palmoo (`palmoo`), ungewöhnlich
![Palmoo](palmoo.png)

Ein schweres Höckertier mit gesenktem Kopf, in dessen Nackenhöcker Wasser liegt, und darin wurzeln sechs Wedel. Es greift mit einer rüsselartigen Oberlippe, hat breite Sohlen und dicke Knie, in der Mittagshitze klappt es die Wedel über den Rücken. Es stellt sich immer so, dass sein Schatten auch auf dich fällt.

- **Beim Fang:** Im trockenen Gras steht ein grüner Fächer, der kein Strauch ist. Ein Wedel biegt sich zur Seite, dahinter schaut ein Auge.
- **Bewegung:** *Sechs Wedel am Höcker:* Wippen nach, bei Scheu fallen sie als Vorhang vor das Gesicht. *Beine im Passgang:* Erst links beide, dann rechts beide, der Rumpf schaukelt leicht. *Hals und Oberlippe:* Der Kopf hebt sich bei Neugier, die Lippe tastet allein.
- **Maße (Breite × Höhe × Länge):** 2,8 × 2,3 × 3,3 Studs
- **Farben:** `#AE744D` Fell · `#D8B68C` Höcker, Bauch · `#6B4532` Beine, Schnauze · `#8FA657` Junge Wedel (Signal)

## Boldozy (`boldozy`), ungewöhnlich
![Boldozy](boldozy.png)

Ein uralter Panzergänger, der einen schiefen, geschichteten Felsbuckel trägt: Jedes Jahr wächst eine Lage Sinter dazu. Unter dem Überhang hängt an einem kurzen, faltigen Hals ein breiter Kopf mit zahnlosem Maul, die Beine sind Stümpfe wie bei einer Landschildkröte. Er macht alle zwei Sekunden einen Schritt und überlegt danach, auf seinem Rücken nisten kleinere Tiere.

- **Beim Fang:** Ein Felsen, von dem Sand rieselt. Ein Lid geht ganz auf, lange danach das zweite.
- **Bewegung:** *Vier Säulenbeine:* Ein Bein nach dem anderen, nach jedem Schritt eine lange Pause. *Lider der Kegelaugen:* Jedes Auge geht einzeln auf, meist nur einen Spalt. *Hals und Unterkiefer:* Zieht sich bei Scheu unter den Überhang, der Panzer sinkt bis auf den Boden.
- **Maße (Breite × Höhe × Länge):** 2,2 × 2,3 × 3,2 Studs
- **Farben:** `#8D5D4D` Schicht 1 · `#BD8B70` Schicht 2 · `#413736` Haut · `#E3AA45` Iris, Flechten (Signal)

## Fennip (`fennip`), selten
![Fennip](fennip.png)

Ein leichter Wüstenhüpfer, der aufrecht auf den Zehen steht und zwei Ohrsegel trägt, die größer sind als sein Körper. Die Springbeine liegen dreifach gefaltet am Rumpf, die langen Füße haben Haarsohlen gegen heißen Sand, die Vorderpfoten sind winzig. Ein Ohr hört dir zu, das andere sucht schon den nächsten Snack.

- **Merkmal:** Zwei Ohrsegel aus je drei Falten, innen rot geädert, drehen sich einzeln und zeigen, was es gerade denkt.
- **Beim Fang:** Über dem trockenen Gras stehen zwei rote Segel. Eines dreht sich zu dir, dann heben sich dunkle Augen über die Halme.
- **Bewegung:** *Zwei Ohrsegel am Kopf:* Drehen sich einzeln, bei Neugier beide nach vorn, bei Scheu zu Röhren gerollt. *Springbeine in drei Gliedern:* Federn aus dem Stand, drei schnelle Haken, dann steht es wieder still. *Schwanz mit Quaste:* Schwingt gegen jeden Haken aus und stützt im Stand wie ein drittes Bein.
- **Maße (Breite × Höhe × Länge):** 1,5 × 2,2 × 2,2 Studs
- **Farben:** `#D9B27C` Fell · `#EAD5B4` Bauch, Haarsohlen · `#5A3B30` Quaste, Füße · `#B2463A` Ohrinnenseite (Signal)

## Kitelo (`kitelo`), selten
![Kitelo](kitelo.png)

Ein flacher Gleiter, der sich wie ein Drachen in die Böe stellt und fast still darin hängt. Zwischen den langen Armen und Beinen spannt sich eine feste Flughaut mit dickem Rand und vier dunklen Streben, der kurze spitze Kopf hat eine Nasenfurche für den Wind. Es fliegt dieselbe Kurve noch einmal, wenn sie gut war.

- **Merkmal:** Eine Raute im Wind mit einer Pfote an jeder Ecke, darunter hängt der Schwanz mit drei türkisen Steuerblättern.
- **Beim Fang:** Über dem Fels steht eine Raute mit dunklem Rand still in der Böe. Darunter pendeln drei türkise Blätter, dann kippt sie über eine Ecke.
- **Bewegung:** *Drei Steuerblätter am Schwanz:* Drehen sich einzeln gegen den Wind, bei Scheu liegen sie flach aneinander. *Flughaut an vier Streben:* Wölbt sich in der Böe, kippt über eine Ecke, nach der Landung wird sie ausgeschüttelt. *Kopf und Hals:* Bleibt ruhig im Wind stehen, während der Körper darunter pendelt.
- **Maße (Breite × Höhe × Länge):** 4,4 × 3,4 × 2,2 Studs
- **Farben:** `#AE4430` Rücken · `#E2BD87` Unterseite · `#3B2B2D` Streben, Rand · `#4AA9A6` Steuerblätter (Signal)

## Melodune (`melodune`), episch
![Melodune](melodune.png)

Ein langer, niedriger Sandskink mit sechs kurzen Beinen und glatten Schuppen, der mehr durch den Sand schwimmt, als dass er läuft. Auf dem Rücken stehen sieben hohle Stacheln, zur Mitte hin höher, er drückt Luft hindurch, und jeder hat seinen eigenen Ton. Zum Singen bleibt er stehen und wiegt sich, und nach jedem Lied wartet er auf die Antwort der Düne.

- **Merkmal:** Sieben hohle Pfeifen stehen wie eine Orgel auf dem Rücken. Beim Singen glimmt in jeder türkises Licht, eine nach der anderen.
- **Beim Fang:** Aus der Düne ragen sieben helle Röhren, und der Wind klingt auf einmal wie ein Akkord. Dann taucht davor ein flacher Kopf auf.
- **Bewegung:** *Sieben Röhren am Rücken:* Richten sich zum Singen auf, bei Scheu klappen sie nach hinten. *Rumpf in zwei Teilen:* Schlängelt flach, die Welle läuft vom Hals bis zur Schwanzspitze. *Kopf am tiefen Hals:* Spürt dicht über dem Sand, hebt sich nach dem Lied und horcht.
- **Maße (Breite × Höhe × Länge):** 2,0 × 2,6 × 5,2 Studs
- **Farben:** `#BD7466` Schuppen · `#E3CFB0` Röhren, Bauch · `#6F3F40` Flanke · `#56C9BD` Glut in den Röhren (Signal)

## Duskaboo (`duskaboo`), episch
![Duskaboo](duskaboo.png)

Ein aufrecht gehender Flieger, dessen Flughaut wie ein Mantel rund um den Hals wächst und von zwei langen Fingerstreben je Seite gespannt wird. Ruhend wickelt er sich zu einem schmalen dunklen Kegel, aus dem nur die Ohren ragen, unten halten ihn zwei Greiffüße. Reißt er den Mantel auf, leuchten innen zwei große Flecken aus Lichtzellen wie die Augen eines viel größeren Tiers, dann wartet er, was du tust.

- **Merkmal:** Im aufgerissenen Mantel leuchten zwei große Augenflecken aus Lichtzellen, Ring in Ring, und täuschen ein riesiges Gesicht vor.
- **Beim Fang:** Auf dem Dünenkamm steht ein dunkler Kegel, der vorher nicht da war. In einem Spalt glimmt ein Ringauge und sieht dich an.
- **Bewegung:** *Mantel: Schulter, Handgelenk, zwei Finger:* Springt in einem Ruck auf und wickelt sich langsam wieder zu, im Flug weiche, seltene Schläge. *Zwei Ohren:* Drehen sich einzeln zum Geräusch, im Kegel legen sie sich zur Spitze zusammen. *Greiffüße:* Kleine aufrechte Schritte, die Zehen greifen bei jedem Tritt nach.
- **Maße (Breite × Höhe × Länge):** 4,6 × 2,6 × 1,0 Studs
- **Farben:** `#3F2E4B` Mantel außen, Fell · `#9C4E57` Mantel innen · `#221A2C` Gesicht, Streben · `#FFC46E` Augenflecken (Signal)

## Mirajoo (`mirajoo`), legendär
![Mirajoo](mirajoo.png)

Ein hohes, schmales Huftier der Dünen mit langem Hals und zwei nach hinten gebogenen Hörnern, an denen je ein Segel aus glasigen Schuppen hängt. Die Beine werden nach unten dünner und heller, bis sie im Sand verschwinden, und auf dem Rücken liegen kleine Spiegelschuppen, die den Himmel zurückwerfen. Es geht ohne Geräusch und ohne Staub, bleibt oft stehen wie ein Bild und prüft, ob du echt bist.

- **Merkmal:** Zwei Hornsegel aus glasigen Schuppen, die das Licht fangen und helle Flecken auf den Sand werfen.
- **Beim Fang:** Über dem Dünenkamm stehen zwei helle Segel in der Luft. Dann hebt sich darunter ein schmaler Kopf und sieht dich an.
- **Bewegung:** *Hals in zwei Gelenken:* Senkt sich bei Neugier langsam, die Segel kippen dabei ins Licht. *Vier Beine, Hüfte, Knie, Fessel:* Schreiten im Kreuzgang, lange Pausen, die Hufe setzen ohne Staub auf. *Zwei Hornsegel:* Schwingen beim Gehen nach, bei Scheu dreht es sich schmal und sie legen sich an.
- **Maße (Breite × Höhe × Länge):** 1,6 × 3,5 × 3,1 Studs
- **Farben:** `#DFC7A2` Fell · `#4A9A9C` Spiegelschuppen · `#BC6038` Beine, Rückenlinie · `#BFF3EA` Hornsegel (Signal)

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
- **Farben:** `#121B2C` Schwarzes Eis · `#2F6678` Kanten, Kopf · `#5C7F8E` Reif · `#6BFFD0` Licht im Kragen, Augen (Signal)

# Starsea
Alle auf einen Blick: [sammelblatt_starsea.png](sammelblatt_starsea.png)

## Twinkip (`twinkip`), gewöhnlich
![Twinkip](twinkip.png)

Ein Verwandter der Schlangensterne: kleine gepanzerte Scheibe, daran fünf lange, dünne Arme aus Wirbeln, jeder anders gebogen. Mit den Stachelkämmen an den Armen fischt er Staub aus dem All, an jeder Armspitze sitzt eine Leuchtdrüse. Abends übt er ein Blinkmuster, macht Fehler und fängt von vorn an.

- **Beim Fang:** Zwischen den Laternen blinkt ein Licht zu viel. Dann greift ein dünner Arm um die Strebe.
- **Bewegung:** *Fünf Arme in je drei Gelenken:* Zwei rudern, drei schleppen nach. Bei Scheu rollen sich alle zu Spiralen ein. *Leuchtspitzen:* Blinken nacheinander, bei Neugier in deinem Tempo. *Scheibe:* Bleibt ruhig, kippt nur langsam dem ausgestreckten Arm nach.
- **Maße (Breite × Höhe × Länge):** 1,6 × 1,8 × 0,3 Studs
- **Farben:** `#8F5E3C` Scheibe · `#5C3A2A` Armringe · `#D8BC82` Stacheln, Unterseite · `#FFE08C` Armspitzen (Signal)

## Moofin (`moofin`), gewöhnlich
![Moofin](moofin.png)

Eine schwere Seekuh des Alls: Tonnenrumpf, zwei Paddel, runde Schwanzfläche und eine hängende Oberlippe voller Borsten. Mit der Lippe weidet sie Staub und Moos von treibenden Brocken, eine Gasblase im Rücken hält sie in der Schwebe. Auf dem Rücken wächst ein kleines Riff aus Flechten. Sie hat es nie eilig und stört sich an nichts.

- **Beim Fang:** Ein Felsen treibt an einer Wurzelinsel entlang und rupft das Gras ab. Dann dreht er sich um und schnuppert.
- **Bewegung:** *Oberlippe, links und rechts:* Tastet einzeln, schiebt sich bei Neugier nach vorn. *Schwanzfläche:* Ein langsamer Schlag, dann treibt sie und dreht sich um die eigene Achse. *Paddel:* Stützen und steuern. Bei Scheu dreht sie dir den Rücken zu und hält still.
- **Maße (Breite × Höhe × Länge):** 2,6 × 1,9 × 3,7 Studs
- **Farben:** `#8C7074` Haut · `#CDBBAE` Bauch, Lippe · `#5D4A50` Falten · `#57A08E` Rückenflechten (Signal)

## Crumbit (`crumbit`), gewöhnlich
![Crumbit](crumbit.png)

Ein weiches Krebstier, das sich in einen kleinen Asteroiden gebohrt hat. Außen ist echter Stein, innen die Wärme seines Stoffwechsels. Aus der Kerbe an der Unterseite greifen vier gebogene Klammerbeine, aus einem Krater schauen zwei Augen. Es treibt mit kleinen Gasstößen umher und sucht etwas Warmes zum Festhalten, am liebsten ein Schiff.

- **Beim Fang:** Ein Brocken unter vielen. Dann glimmen seine Risse auf, und aus dem Krater schauen zwei Augen.
- **Bewegung:** *Vier Klammerbeine:* Greifen paarweise zu. Bei Scheu klappen sie ganz in die Kerbe. *Glut in den Rissen:* Atmet langsam, bei Warnung ein Blitz, bei Scheu aus. *Augen und Tasthaare:* Schieben sich aus dem Krater, die Haare tasten einzeln.
- **Maße (Breite × Höhe × Länge):** 2,5 × 1,8 × 1,9 Studs
- **Farben:** `#77604F` Stein · `#3B302B` Krater, Beine · `#A58A72` Bruchkanten · `#E27F38` Glut in den Rissen (Signal)

## Zippet (`zippet`), gewöhnlich
![Zippet](zippet.png)

Ein kleiner Kalmar mit hartem, spitzem Mantel, zwei gepfeilten Flossen und einer Rückstoßdüse unter dem Kopf. Acht kurze Arme liegen als Bündel an, zwei lange Fangarme schleppen als Schweif hinterher, die Streifen auf der Haut wechseln schnell. Er steht zitternd still und ist dann weg. Er fliegt vor, wartet ungeduldig und kommt zurück, um dich zu holen.

- **Beim Fang:** Zwischen den Eisbrocken zittert ein roter Pfeil. Die Düse blitzt, und er steht genau vor dir.
- **Bewegung:** *Zwei Flossen:* Liegen im Flug an, spreizen sich zum Bremsen wie Klappen. *Düse unter dem Kopf:* Pumpt auf, blitzt und stößt ihn weg. Zurück bleibt eine Staubwolke. *Zwei Fangarme:* Schleppen als lange Welle nach, holen ihn beim Halt ein.
- **Maße (Breite × Höhe × Länge):** 1,7 × 0,6 × 3,4 Studs
- **Farben:** `#A5442F` Mantel · `#E1C29C` Unterseite · `#4D211D` Flossen, Streifen · `#9FE3F2` Düse (Signal)

## Glimsy (`glimsy`), gewöhnlich
![Glimsy](glimsy.png)

Ein Perlboot: Die Schale ist in einer Ebene aufgerollt und endet in einer großen, offenen Kammer, die innen tiefschwarz ist. An der Kammerwand sitzen kleine Leuchtpunkte auf kurzem Abstand, darunter hockt der Kopf mit einem Bündel kurzer Arme und einer ledrigen Kappe. Es schaukelt rückwärts durch den Staub und dreht sich manchmal so, dass man in seine Kammer sehen kann.

- **Beim Fang:** Im violetten Staub steht ein dunkles Loch mit ein paar Lichtern darin. Dann hebt sich darüber eine Kappe.
- **Bewegung:** *Kappe am oberen Rand:* Hebt sich bei Neugier wie ein Visier. Bei Scheu schließt sie die Mündung ganz. *Armbündel in drei Gruppen:* Tasten einzeln vor, ziehen sich beim Gasstoß zusammen. *Punkte in der Kammer:* Gehen nacheinander an, bei Scheu alle aus.
- **Maße (Breite × Höhe × Länge):** 1,8 × 1,8 × 1,9 Studs
- **Farben:** `#877F9E` Schale · `#473C5E` Bänder, Kappe · `#14112E` Kammer innen · `#C3AEB9` Arme, Kopf · `#86EBC4` Kammerpunkte (Signal)

## Snoozle (`snoozle`), gewöhnlich
![Snoozle](snoozle.png)

Ein riesiges Bärtierchen: eine gekrümmte Walze aus fünf ledrigen Wülsten, die sich wie Dachziegel überlappen. Acht Stummelbeine mit je vier Krallen stehen seitlich ab, vorn sitzt eine runde Mundröhre mit einem rötlichen Ring. Es treibt schlafend durchs All, strampelt im Traum, geht drei Schritte ins Leere und schläft weiter.

- **Beim Fang:** Am Kraterrand liegt eine faltige Tonne. Dann schiebt sich vorn eine Röhre heraus, und zwei Beine strampeln ins Leere.
- **Bewegung:** *Acht Stummelbeine:* Strampeln paarweise versetzt. Bei Scheu zieht es alle ein und wird zur Tonne. *Mundröhre mit Ring:* Schiebt sich bei Neugier vor, der Ring öffnet sich. *Fünf Wülste:* Schieben sich beim Krümmen ineinander, die Falten werden tiefer.
- **Maße (Breite × Höhe × Länge):** 2,1 × 1,9 × 2,9 Studs
- **Farben:** `#B3AC97` Lederhaut · `#787159` Falten, Krallen · `#D6D0BC` Bauch · `#CF8763` Mundring (Signal)

## Floofel (`floofel`), ungewöhnlich
![Floofel](floofel.png)

Das Tier ist nur die kleine Samenkapsel. Das große, gebogene Blattsegel darüber ist sein einziger Besitz. Es hält das Segel mit zwei dünnen Fangfäden an der dicken Mittelader, an der Kapsel sitzen vier Greifhaken und zwei kurze Stielaugen. Es lässt das Segel los, fällt ein Stück, wirft die Fäden aus und fängt es wieder. Ist der Rand zu zerschlissen, sucht es sich ein neues.

- **Beim Fang:** Über dem Staub steht ein einzelnes Blatt im Wind. Darunter hängt an zwei Fäden etwas Kleines und schaut herüber.
- **Bewegung:** *Zwei Fangfäden:* Drehpunkt an der Kapsel. Lassen los, werfen aus, wickeln sich um die Mittelader. *Blattsegel:* Kippt und bläht sich im Sonnenwind. Bei Scheu wickelt sich das Tier darin ein. *Stielaugen und Haken:* Die Augen drehen einzeln, die Haken spreizen sich vor dem Fangen.
- **Maße (Breite × Höhe × Länge):** 1,9 × 2,1 × 1,7 Studs
- **Farben:** `#8E9F48` Segel · `#586540` Segeladern · `#6D5A41` Kapsel · `#D2C79A` Unterseite, Haken · `#BC5488` Fäden (Signal)

## Orbitoo (`orbitoo`), ungewöhnlich
![Orbitoo](orbitoo.png)

Zwei Tiere, die ihr Leben lang verbunden bleiben: eine große kupferne Hälfte, die frisst, und eine kleine petrolfarbene, die steuert. Jede Hälfte hat einen Kranz aus vier Flossenlappen und ein einziges Ringauge. Die flachen Innenseiten passen wie Zapfen und Mulde zusammen. Sie kreisen an einem dünnen, warmen Band umeinander und sind sich nicht immer einig, wohin es geht.

- **Beim Fang:** Hinter der Strebe kreist etwas Kupfernes vorbei, gleich danach etwas Kleines in Petrol. Dazwischen glimmt ein dünnes Band.
- **Bewegung:** *Zwei Hälften am Band:* Kreisen um die Bandmitte. Bei Scheu klappen sie zu einer Linse zusammen. *Band:* Spannt und lockert sich beim Kreisen, glimmt heller, wenn beide dich ansehen. *Acht Flossenlappen:* Die kleine Hälfte rudert und lenkt, die große hält nur die Lage.
- **Maße (Breite × Höhe × Länge):** 2,6 × 2,1 × 1,3 Studs
- **Farben:** `#B4693A` Große Hälfte · `#2C6F73` Kleine Hälfte · `#E3C49B` Bauch, Innenseiten · `#E3EE7C` Band (Signal)

## Cometot (`cometot`), ungewöhnlich
![Cometot](cometot.png)

Eine Larve mit festem, heißem Kopf und vier Hautschleiern, die dreimal so lang sind wie der Körper. Durch die dünne Kehlhaut scheint der Kern, zwei Knospen an den Seiten zeigen, wo später Flossen wachsen. Die Schleier sind löchrig und ausgefranst und verlieren ständig Staub. In jeder Kurve überholen sie den Kopf und ziehen ihn herum.

- **Beim Fang:** Hinter dem Eis glimmt ein kleines Licht. Erst kommt der runde Kopf hervor, viel später der Rest der Schleier.
- **Bewegung:** *Vier Schleier, je drei Gelenke:* Laufen dem Kopf nach, jeder schwingt in eigenem Takt. *Kern in der Kehle:* Glimmt ruhig, wird bei Neugier heller. *Zwei Flossenknospen:* Rudern eifrig und bewirken fast nichts.
- **Maße (Breite × Höhe × Länge):** 2,6 × 2,9 × 5,4 Studs
- **Farben:** `#7E3539` Kopf · `#C9683A` Schleier vorn · `#E6C07F` Schleier hinten · `#FFF0C4` Kern in der Kehle

## Noodlune (`noodlune`), ungewöhnlich
![Noodlune](noodlune.png)

Ein Riemenfisch: ein sehr langes, flaches Band, das in weiten Schlaufen durch den Raum zieht. Über den ganzen Rücken läuft eine gewellte Flosse, auf dem Kopf stehen fünf lange Flossenstrahlen als Kamm, darunter hängen zwei Tastfäden. Die Welle läuft von vorn nach hinten durch. Der Kopf begrüßt dich, und das Schwanzende kommt eine halbe Minute später an.

- **Beim Fang:** Aus dem Staub schiebt sich ein Kopf mit rotem Kamm. Der Rest des Bandes steckt noch in der Wolke.
- **Bewegung:** *Band aus acht Gliedern:* Eine Welle läuft von vorn nach hinten, bei Scheu rollt es sich zur flachen Scheibe. *Kamm aus fünf Strahlen:* Liegt im Zug an, stellt sich bei Neugier einzeln auf. *Zwei Tastfäden:* Tasten vor dem Kopf, schleppen sonst nach.
- **Maße (Breite × Höhe × Länge):** 2,9 × 4,2 × 9,0 Studs
- **Farben:** `#2B7065` Körper · `#C7D2B2` Unterseite, Auge · `#1A443F` Querbänder · `#C0526A` Flosse und Kamm

## Nebbit (`nebbit`), selten
![Nebbit](nebbit.png)

Ein Springkrebs in einem Panzer aus sieben Ringen, die sich ineinander schieben, gekrümmt wie eine gespannte Feder. Zwei steife, geäderte Antennenblätter stehen wie Segel hoch und steuern, feine Beinkämme kämmen Staub aus, die Augen sitzen auf kurzen Stielen. Es spannt sich, schnellt rückwärts durch eine Wolke und schaut dann durch das runde Loch, das es hinterlassen hat.

- **Merkmal:** Der Schwanzfächer aus fünf Blättern leuchtet rosa wie ein erleuchtetes Fenster. Er liegt nach vorn eingerollt unter der Brust, man sieht ihn auch von vorn.
- **Beim Fang:** In der Wolke ist ein rundes Loch. Zwei Blätter schieben sich hoch, dahinter leuchtet es rosa.
- **Bewegung:** *Sieben Panzerringe:* Krümmen sich zum Sprung und strecken sich mit einem Schlag. *Zwei Antennenblätter:* Stehen bei Neugier hoch, legen sich bei Scheu flach nach hinten. *Schwanzfächer:* Spreizt sich vor dem Sprung und wird heller.
- **Maße (Breite × Höhe × Länge):** 1,6 × 2,3 × 2,9 Studs
- **Farben:** `#9E4F58` Panzer · `#DDB9A0` Ringkanten, Beine · `#57303E` Rücken, Adern · `#E58BB0` Schwanzfächer

## Flarepup (`flarepup`), selten
![Flarepup](flarepup.png)

Ein Jäger zwischen Seelöwe und Otter, mit langem Hals, spitzer Schnauze und vier kräftigen Paddeln. Vom Scheitel bis zum Rücken stehen Hautzungen mit dunkler Wurzel, unter ihnen tritt heißes Gas aus und schiebt. Es jagt Kometen in engen Bögen, bremst mit allen vier Paddeln und trägt in weichen Lippen einen Eisbrocken heran, den es erst beim dritten Mal hergibt.

- **Merkmal:** Die Mähne brennt: sechs glühende Hautzungen vom Scheitel bis zum Rücken, die man schon von weitem flackern sieht.
- **Beim Fang:** Zwischen den Eisbrocken flackert es rot. Ein spitzer Kopf taucht auf und legt dir ein Stück Eis hin.
- **Bewegung:** *Mähne aus sechs Zungen:* Flackert von vorn nach hinten, bei Neugier schneller, bei Scheu erlischt sie. *Vier Paddel:* Vorn rudern sie, hinten steuern sie. Zum Bremsen stellen sich alle vier quer. *Langer Hals, Unterkiefer:* Der Kopf legt sich schief, die Lippen halten das Eis, ohne es zu zerdrücken.
- **Maße (Breite × Höhe × Länge):** 2,5 × 3,0 × 5,0 Studs
- **Farben:** `#433532` Fell · `#A9805F` Brust, Paddelkanten · `#231B1C` Schnauze · `#BFE4F2` Kometeneis · `#FF5E3A` Mähne (Signal)

## Shelluna (`shelluna`), selten
![Shelluna](shelluna.png)

Eine Meeresschildkröte des Alls mit einem halbkugeligen Panzer, auf dem sich über Jahrhunderte Mondstaub und Einschläge gesammelt haben. Die Vorderflossen sind lang wie Flügel, der kleine Kopf mit Schnabel hängt an einem faltigen Hals tief vor dem Panzer. Sie macht einen Flossenschlag und gleitet dann lange, weicht jedem aus und nickt, bevor sie weiterschwimmt.

- **Merkmal:** Ihr Panzer ist ein kleiner Mond: echte Krater mit hellen Auswurfstrahlen, und nur auf den Kraterböden glimmt Moos.
- **Beim Fang:** Am Kraterrand liegt ein runder Hügel mehr als gestern. Dann schiebt sich unten ein Kopf heraus, und der Hügel hebt eine Flosse.
- **Bewegung:** *Vorderflossen, innen und außen:* Ein langer Schlag wie ein Flügel, dann lange gleiten. Bei Scheu unter den Panzer gelegt. *Kopf am faltigen Hals:* Neigt sich zur Seite, um dich mit einem Auge anzusehen. Nickt vor dem Weiterschwimmen. *Hinterflossen:* Steuern wie Ruder, stehen beim Gleiten still.
- **Maße (Breite × Höhe × Länge):** 6,0 × 2,0 × 4,3 Studs
- **Farben:** `#9FA3A6` Panzer · `#6E7277` Krater, Bauch · `#3F5C54` Haut · `#D3D6D2` Auswurf, Ränder · `#7CCFB0` Kratermoos (Signal)

## Wispern (`wispern`), selten
![Wispern](wispern.png)

Eine Verwandte der Seefedern, die aufrecht und vorgebeugt durch das Dunkel schwebt, unten ein eingerolltes Greifende. An beiden Seiten des Schafts sitzen zehn geschwungene Rippenkämme mit kleinen Filterarmen, die sich langsam wellen. Es hält seine Laterne immer dorthin, wo es dunkel ist, und wartet, wenn jemand langsamer ist.

- **Merkmal:** Vor sich trägt es an einem gebogenen Stiel eine Laterne: ein Licht in einer Kokonhaut mit Schlitzen, das Streifen auf die eigenen Rippen wirft.
- **Beim Fang:** Im Schwarzen hängt ein warmes Licht, wo keines sein kann. Es kommt näher, und dahinter wellen sich blasse Kämme.
- **Bewegung:** *Laternenstiel:* Schwenkt die Laterne ins Dunkle, neben dich und nie vor deine Augen. *Zehn Rippenkämme:* Wellen sich von unten nach oben. Bei Scheu legen sie sich um die Laterne, das Licht wird klein. *Schaft und Greifende:* Der Schaft wiegt sich, das Greifende rollt sich ein und hält sich zum Ruhen fest.
- **Maße (Breite × Höhe × Länge):** 1,8 × 3,0 × 1,8 Studs
- **Farben:** `#2E4A62` Schaft, Stiel · `#5B89A0` Rippen · `#B5CBD2` Spitzen, Haut · `#FFC369` Laterne (Signal)

## Mooncalf (`mooncalf`), episch
![Mooncalf](mooncalf.png)

Das Kalb eines Bartenwals, der zwischen den Monden zieht: schon so lang wie ein Schiff, mit Brustflossen, in die es erst hineinwachsen muss. Die Kehle liegt in tiefen Furchen, auf der Haut stehen dunkle Flecken wie Mondmeere, über den Rücken läuft eine Reihe flacher Buckel. Es schwimmt in Wellen, rollt sich auf die Seite und streckt eine Flosse hoch, und es antwortet auf Töne mit einem tieferen Ton.

- **Merkmal:** Auf der Stirn trägt es ein Sternbild aus Leuchtpunkten, mit dem es im Dunkeln die Mutter findet.
- **Beim Fang:** Der Staub wölbt sich, als ginge darunter ein Mond auf. Dann steigt eine Stirn voller Lichter heraus, und eine riesige Flosse hebt sich.
- **Bewegung:** *Brustflossen:* Viel zu groß, rudern langsam. Beim Rollen steht eine senkrecht nach oben. *Schwanzstiel und Fluke:* Schlagen auf und ab, der ganze Körper schwimmt in einer Welle. *Kehle und Unterkiefer:* Die Furchen dehnen sich beim Tönen, die Stirnpunkte glimmen dann heller.
- **Maße (Breite × Höhe × Länge):** 9,0 × 4,3 × 11,0 Studs
- **Farben:** `#5A6076` Rücken · `#CEC7BC` Kehle, Bauch · `#3E4358` Flecken · `#E6EEF0` Eispocken · `#E0A074` Stirnpunkte (Signal)

## Saturnip (`saturnip`), episch
![Saturnip](saturnip.png)

Ein rübenförmiger Schweber, der sich langsam dreht und sich nach unten zu einem Bündel Wurzelfäden verjüngt. Seine Haut liegt in Querbändern aus groben Schuppen, und was er davon abstößt, hält er mit Magnetfeldern als Ring um sich fest. Die zwei Kegelaugen über dem Ring drehen sich einzeln, eines schaut zu dir und eines prüft, ob der Ring noch sitzt.

- **Merkmal:** Er trägt einen schiefen, breiten Ring aus eigenen Schuppen und Staub. Der Ring hat eine Lücke und wird von innen von einem Glutband beleuchtet.
- **Beim Fang:** Zwischen den Brocken dreht sich eine helle Scheibe, die zu ordentlich ist für Geröll. Dann schaut über ihr ein Kegelauge hervor, und das zweite sucht dich noch.
- **Bewegung:** *Ring auf eigener, gekippter Achse:* Dreht schneller als der Körper und gegenläufig, schwappt beim Anhalten nach. Bei Scheu eng am Körper. *Zwei Kegelaugen:* Drehen sich einzeln. Bei Neugier kippt er den Ring wie einen Hut. *Fünf Wurzelfäden:* Hängen nach und verdrehen sich mit der Drehung des Körpers.
- **Maße (Breite × Höhe × Länge):** 5,5 × 4,5 × 5,3 Studs
- **Farben:** `#B9833B` Körper · `#7D5129` Querbänder · `#DCC69A` Ringschuppen · `#9A5380` Wurzelfäden · `#F08CC8` Bandglut (Signal)

## Veiloo (`veiloo`), episch
![Veiloo](veiloo.png)

Ein Lichtvorhang aus fünf gefalteten Bahnen, dünn wie Papier, der an einem dunklen Rückenstab im Polarlicht hängt. Fast alles an ihm ist Haut, der Stab trägt Nerven und sieben Sinnespunkte, ein Vorn und Hinten kennt es nicht. Es lebt vom Licht und spricht in Formen: Es faltet sich zu einem Bild, hält es zwei Atemzüge und lässt es wieder fallen.

- **Merkmal:** Es faltet sich in den Umriss deiner Rakete: Spitze, Rumpf und Flossen, ganz aus Falten.
- **Beim Fang:** Zwischen den Lichtbahnen hängt eine, die sich anders faltet. Ihr Saum leuchtet magenta.
- **Bewegung:** *Fünf Bahnen, je zwei Gelenke:* Hängen und wellen sich wie Stoff im Wasser, der Saum kommt später nach. *Rückenstab:* Hängt in Ruhe als flacher Bogen, beim Falten biegt er sich spitz zusammen. *Falten:* Legen sich eng oder weit, so entsteht die neue Form. Bei Scheu wird alles ein schmaler Streifen.
- **Maße (Breite × Höhe × Länge):** 7,0 × 4,7 × 1,4 Studs
- **Farben:** `#1C4039` Rückenstab · `#3CB982` Bahnen, Lichtseite · `#2C7F78` Faltenschatten · `#BE52AC` Saum, Punkte (Signal)

## Novabun (`novabun`), legendär
![Novabun](novabun.png)

Ein Weltenspringer zwischen Känguru und Antilope, mit riesigen Hinterläufen und feinem, kurzem Kupferfell. Seine Ohren sind zwei harte Sonnensegel, geformt wie Sensenblätter und länger als der ganze Körper, mit Grat und Kerben wie alte Klingen. Es duckt sich, spannt die Segel und macht einen einzigen, sehr weiten Sprung, dann schaut es zurück, ob du noch da bist.

- **Merkmal:** Zwei Sensenblätter aus Licht, länger als der Körper, und durch die Brust laufen Risse, unter denen es glüht.
- **Beim Fang:** Zwei helle Sensen stehen über den Brocken, darunter glimmen Risse. Es hat dich längst gesehen.
- **Bewegung:** *Hinterläufe: Hüfte, Knie, Ferse, Zehen:* Stauchen tief, strecken sich ganz durch, im Flug hängen sie lang nach hinten. *Zwei Sensensegel:* Richten sich beim Aufstehen auf, legen sich im Sprung über den Rücken und kommen einen Moment später an. *Schwanz:* Stützt im Stand wie ein drittes Bein, steuert im Flug, die Quaste schwingt nach.
- **Maße (Breite × Höhe × Länge):** 7,9 × 8,8 × 7,5 Studs
- **Farben:** `#6E352C` Fell · `#D98E53` Bauch, Läufe · `#3E1F20` Segelkanten, Hufe · `#E2A63C` Auge · `#FFD0B0` Brustrisse, Segel (Signal)

## Eclipsoo (`eclipsoo`), legendär
![Eclipsoo](eclipsoo.png)

Ein riesiger schwarzer Rochen, der mit gewölbten Flügeln durch das All gleitet und dabei kaum schlägt. Sein Rücken schluckt das Licht, am Rand sitzen Zellen, die Sonnenlicht wieder abgeben, und am Ende des Peitschenschwanzes hängt eine kleine Laterne. Er schiebt sich vor die Sonne, bis es dunkel wird, kippt dann zur Seite und gibt das Licht zurück.

- **Merkmal:** Der ganze Rand des schwarzen Körpers brennt als Korona, wie die Sonne hinter dem Mond.
- **Beim Fang:** Hinter dem Kometeneis wird es dunkel. Dann steht ein brennender Bogen über der Kante, und zwei Bernsteinaugen sehen herab.
- **Bewegung:** *Flügel: innen und außen:* Langsame Welle von vorn nach hinten, die Spitzen kommen später nach. Bei Scheu klappen sie zur Scheibe. *Zwei Kopflappen:* In Ruhe eingerollt, bei Neugier rollen sie sich nach vorn aus. *Peitschenschwanz mit Laterne:* Steht im Bogen über dem Rücken und schwingt langsam nach, die Laterne pendelt.
- **Maße (Breite × Höhe × Länge):** 13,0 × 8,5 × 11,3 Studs
- **Farben:** `#1E1A1C` Rücken · `#4C3A63` Rückenzeichnung · `#C9B394` Unterseite · `#FFAE4A` Randkorona (Signal)

## Vastara (`vastara`), mythisch
![Vastara](vastara.png)

Eine hohe, nach vorn gebeugte Säule in einem Mantel aus sechs Schwingen, älter als die Sterne ringsum. Es hat kein Gesicht, nur eine glatte Kopfplatte mit sechs schmalen Lichtspalten, und im hohlen Mantel steht ein kleiner weißer Stern. Es kommt nicht näher, es ist beim nächsten Hinsehen näher, und solange es da ist, werden die Sterne schwächer.

- **Merkmal:** Verneigt es sich, öffnet sich der Mantel wie ein Altar: innen ist es hohl, und dort steht ein kleiner weißer Stern.
- **Beim Fang:** Die Sterne ringsum werden schwächer. Im Dunkel steht ein Strich aus Licht, darüber ein gebrochener Bogen.
- **Bewegung:** *Zwei Torschwingen vorn:* Öffnen sich beim Verneigen langsam zur Seite, bei Scheu schließen sie bis auf einen Lichtstrich. *Säule und Kopfplatte:* Beugen sich als Ganzes, die sechs Spalten gehen nacheinander auf, nie gleichzeitig. *Lichtbogen aus fünf Stücken:* Schwebt über dem Kopf, die Stücke treiben langsam und berühren sich nie.
- **Maße (Breite × Höhe × Länge):** 5,3 × 11,0 × 4,6 Studs
- **Farben:** `#1F1738` Mantel außen · `#4A3A78` Mantelkanten · `#C9A8F0` Mantel innen · `#FFE2AA` Stern, Bogen (Signal)
