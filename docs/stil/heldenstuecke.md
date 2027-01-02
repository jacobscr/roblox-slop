# Heldenstücke: alles, was der Spieler bekommen kann

Jacob, 01.01.2027, 17:40, zu einem Video mit sehr starken Modellen (Vorlagen in `/mnt/project-files/tiktok-modelle/`, nicht im Git):
„das zweite bild ist obviously das schlechte beispiel. aber schau dir an wie krass. modelliere alles was der spieler aquiren kann danach“

**Diese Datei wird vor jedem Bau eines Heldenstücks ganz gelesen.** Sie gilt zusätzlich zu `docs/STIL.md` und `docs/stil/kreaturen.md`.
Übernommen wird das Niveau und die Arbeitsweise. Keine Figur, keine Waffe und kein Motiv aus dem Video wird nachgebaut.

## 1. Was ein Heldenstück ist
Alles, was man fängt, kauft, ausrüstet oder freischaltet:
- die 62 Arten (zuerst die 10 von Bubble Meadow und ihre Begleiter-Fassung),
- Beamer, Scanner, Rucksack (je 6 Stufen), Rakete (4 Stufen), Leckerlis (3),
- später: Splitter, Spielzeug, Stempel und Trophäen, soweit sie als Modell erscheinen.

Welt, Pflanzen, Felsen und Möbel sind keine Heldenstücke. Dort gilt weiter der ruhigere Weltstil, damit die Heldenstücke herausstechen.

## 2. Was die Vorlagen stark macht (und der schlechte Delfin nicht hat)
| Starkes Modell | Schwaches Modell (Delfin) |
|---|---|
| Umriss sofort erkennbar, auch ganz in Schwarz | Umriss ist ein glatter Tropfen |
| Ein Merkmal, das hängen bleibt (Golem trägt einen Riesenschädel, Spinne mit leuchtenden Fängen) | kein Merkmal |
| Drei Größen von Formen: große Masse, mittlere Anbauten, kleine Einzelheiten | nur eine Größe |
| Übertriebene Proportionen mit Absicht (riesige Hände, kleiner Kopf, lange Hörner) | brave Durchschnitts-Proportion |
| Oberfläche erzählt Material: Risse, Adern, Schuppen, Platten, Nähte | einfarbig glatt |
| Hell-Dunkel-Kontrast und wenige leuchtende Stellen (Augen, Adern, Kern) | ein Farbton, nichts leuchtet |
| Haltung und Ausdruck, steht nicht nur da | neutral, steif |
| 3D-Modell trifft eine vorher gezeichnete Vorlage | ohne Vorlage gebaut |

## 3. Ablauf je Stück (keinen Schritt auslassen)
1. **Steckbrief, drei Sätze:** Was ist es? Welcher Stil (Tier nach `kreaturen.md`, Technik im Baukasten-Stil)? Ab „selten“ und ab Werkzeugstufe 3: **ein** Merkmal, das hängen bleibt.
2. **Gezeichnete Vorlage** (`docs/konzept-art/<id>.png`, selbst gezeichnet): Ansicht von vorn, von der Seite und schräg, daneben der Umriss in Schwarz
   und die Farbpalette mit höchstens 5 Farben plus einer Leuchtfarbe. Die Vorlage wird zuerst geprüft. Ist der schwarze Umriss nicht eindeutig, neu zeichnen.
3. **Rohform in Blender, ohne Farbe.** Bild von 8 Seiten plus oben und unten. **Umriss-Test:** ganz schwarz vor hellem Grund, aus 3 Blickwinkeln,
   in der Größe, in der es im Spiel erscheint (nah und aus 60 Studs). Erst wenn ein frischer Prüfer ohne Namen erkennt, was es ist, geht es weiter.
4. **Mittlere und kleine Formen:** Anbauten, Platten, Stacheln, Riemen, Fugen. Jede Form hat einen Grund (Körperbau oder Funktion).
5. **Farbe und Oberfläche:** erst jetzt. Material lesbar machen, Hell-Dunkel prüfen (Bild in Graustufen muss noch funktionieren), Leuchtstellen setzen.
6. **Vergleich mit der Vorlage** nebeneinander. Abweichungen benennen und beheben oder begründen.
7. **Im Spiel prüfen:** in der Hand oder am Körper der Figur, am Fangort, im Buch, im Shop, bei Tag und Nacht, nah und fern, in Bewegung.
   Nichts steckt in der Figur, nichts verdeckt die Sicht, Pivot und Größe stimmen.
   **Jedes Werkzeug in der Hand beim Stehen, Gehen, Rennen, Springen, Locken und Fangen ansehen**, je von vorn und von der Seite, mehrere Augenblicke eines Schrittes,
   mit R15 und R6 (`python tools/catch_shots.py OUT west_fields tuftle --beamer N --walk`, danach ohne `--walk`). Handgelenk nie verdreht, Ellbogen nie überstreckt, Lampe nie im Körper.
8. **Fehler festhalten:** Jeder Fehler, den Prüfer oder Jacob finden, kommt als eine Zeile in Abschnitt 6 dieser Datei. Die Liste wird vor jedem Bau gelesen.

## 4. Maßstäbe
- **Das Merkmal, das hängen bleibt, ist für die selteneren Stücke** (Jacob, 01.01.2027, 17:41: „merkmal das hängen bleibt muss nicht unbedingt bei jedem sondern eher bei den rareren“).
  Gewöhnliche und ungewöhnliche Stücke sind sauber gebaut, gut erkennbar und schlicht. Sie brauchen kein Spektakel. So fällt das Seltene auf.
- **Seltenheit sieht man.** Gewöhnlich und ungewöhnlich: klare, schlichte Form, guter Umriss. Selten: ein Merkmal, das hängen bleibt, mehr Oberfläche. Episch: dazu leuchtende Stellen, bewegte Teile.
  Legendär und mythisch: groß, mächtig, etwas unheimlich, eigene Partikel, ein Anblick wie in den Vorlagen. Gleiches bei Werkzeugen: Stufe 0 ist ein
  gebasteltes Gerät, Stufe 5 ein Prunkstück, und jede Stufe hat einen anderen Umriss, nicht nur eine andere Farbe.
- **Tiere bleiben Tiere unseres Planeten:** sympathisch, kein Niedlichkeits-Kitsch, keine Monster zum Bekämpfen. Die harten Arten dürfen Furcht einflößen.
- **Technik bleibt Baukasten-Stil** (`docs/STIL.md`): aus Teilen gesteckt, weiß, grau, Orange, ehrliche Mechanik. Höhere Stufen bekommen mehr und bessere Teile,
  keine Fantasie-Kristalle ohne Funktion.
- **Dreiecke:** Tier oder Werkzeug 3.000 bis 8.000, legendär und mythisch bis 15.000. Ein Netz mit Knochen je Art. Farben über Vertexfarben,
  dazu höchstens eine gemeinsame Textur je Stück, wenn die Oberfläche es braucht (vorher an einem Stück testen, ob sie aus 10 und 60 Studs besser aussieht).
- **Leuchten sparsam:** höchstens 3 Leuchtstellen je Stück, außer bei legendär und mythisch.
- **Namen:** Die alten Werkzeugnamen (Heart Beam, Puffy Pack und ähnliche) sind zu süß. Neue, sachliche Namen schlägt der Bau der Vorlage mit vor.

## 5. Reihenfolge
1. **Pilot, drei Stücke, ganz durch den Ablauf:** eine gewöhnliche Art (Tuftle), die legendäre Art (Solmellow), der Beamer in Stufe 0 und Stufe 5.
   Bilder an Jacob, bevor es weitergeht.
2. Vorlagen für die übrigen 8 Arten von Bubble Meadow und alle Werkzeugstufen (parallel in eigenen Threads, nur Zeichnungen und Steckbriefe).
3. Bau in Blender am Gerät, Art für Art, je Stück ein frischer Prüfer.
4. Danach die anderen Orte und der Weltraum.

## 6. Fehlerliste (wächst, vor jedem Bau lesen)
- Modell ohne Vorlage gebaut: Form bleibt beliebig. Immer erst zeichnen.
- Farbe vor Form: verdeckt schwache Umrisse. Farbe erst nach bestandenem Umriss-Test.
- Ausbaustufen unterscheiden sich nur in der Farbe (Raketen, 01.01.2027): jede Stufe braucht einen eigenen Umriss.
- Tier erscheint beim Fang als dunkler Klumpen frei neben der Figur (01.01.2027): Tier muss aus der Deckung schauen und als Art lesbar sein.
- Textur oder Farben je Ecke? Getestet am Tuftle (01.01.2027): gemalte Textur (1024) gewinnt aus 10 Studs klar und ist aus 60 Studs noch heller und lesbarer. Also eine Textur je Stück.
- Flecken-Rauschen auf Haut und Lippe wirkt krank statt reich: ruhige, breite Farbflächen mit klarer Kante, Muster nur, wo das Material es verlangt.
- Nasenlöcher, Pupillen und andere kleine dunkle Zeichen nicht malen, sondern als eigene kleine Fläche bauen: in der Textur werden sie matschig.
- Alle Halme gleich breit sehen aus wie Dachziegel: drei Breiten, Länge und Beginn der hellen Spitze je Halm verschieden.
- Scheue Haltung mit weggedrehten Beinen: Füße hängen in der Luft. Besser legt sich das Tier hin (Knochen verschieben statt drehen).
- Eine Textur deckt `MeshPart.Color` zu: Glanz, Wetter und Schatten brauchen `SurfaceAppearance.Color`, der Schatten ohne Textur (`AlienBuilder`).
- Frisch hochgeladene Bilder sind ein bis zwei Minuten lang weiß. Erst danach im Spiel prüfen, nicht neu hochladen.
- Schrift oder Muster scheint von hinten durch (Schilder, 01.01.2027): jede Fläche von hinten ansehen.
- Lider verdecken die Augen (Blibbo, Blumsy, Pearlo beim Zeichnen, 01.01.2027): Lid nach hinten neigen, der Lichtpunkt im Auge muss von vorn und schräg sichtbar sein.
- Das Besondere liegt auf der abgewandten Seite (Lillops Blatt beim Zeichnen, 01.01.2027): Haltung und Blickwinkel so wählen, dass man das Erkennungszeichen schräg von vorn sieht.
- Arm mit Lampe beim Laufen unnatürlich (Jacob, 01.01.2027, 18:48): Die Haltung wurde auf die Laufanimation addiert, der angewinkelte Arm schwang voll mit, und geprüft wurde nur
  im Stehen und beim Fangen. Ein Arm, der etwas trägt, bekommt eine eigene ruhige Haltung, die Laufanimation kommt nur zu einem kleinen Teil durch, der Schwung kommt aus dem Schritt.
- Haltung auf ein Gelenk addieren, das der Animator nicht jedes Bild neu schreibt (weit entfernte Spieler): sie türmt sich auf. Den zuletzt geschriebenen Wert merken.
- Knochen eines Modells in der Spielfigur setzt deren Animator jedes Bild zurück: jedes Bild neu stellen (Spiegelkrone stand immer offen).
- Gekämmte Halme quer über den Scheitel verschwinden unter dem Fell: die oberen Lagen beginnen neben dem Scheitel und legen sich nach hinten.
- Pupille mit weichem Farbverlauf wirkt unscharf: Rand in höchstens einem Grad.
- Leuchtteile (Neon) ziehen im Spiel ins Weiße oder Zitronengelbe: `color` in `model_ids.json` zieht Grün heraus (Glut ffb07a, Lampen ffadc2). Nur in Studio beurteilen.
- Eingefärbte Textur lädt Sekunden lang neu: Schatten beim Fang über die Hervorhebung, nicht über `SurfaceAppearance.Color`.
- Hochladen mit Texturlage und Knochen nur über `tools/heroes.py`: ein zweiter Aufbau in `upload_models.py` hat beide verloren (drei Modelle doppelt hochgeladen).
- Lider, die nur zur Hälfte zugehen: Blinzeln im Bild prüfen, von vorn, seitlich und unten.
- Werkzeug in der Hand sieht beim Laufen unnatürlich aus, Handbewegung anatomisch falsch (Jacob, 01.01.2027, 18:48): jedes Werkzeug an der Figur beim Stehen, Gehen, Rennen, Springen und Fangen ansehen. Beim Laufen ruhige Tragehaltung nah am Körper, Heben nur beim Locken und Fangen, Handgelenk nie verdreht.
- Ungewolltes Lächeln (beim Zeichnen von Starloom, Mittsy, Glintle, 01.01.2027): Ein durchhängender Faden, Zweig oder eine Falte unter den Augen liest sich als Mund. Schräg legen, straff ziehen oder zur Seite nehmen.
- Harte Platte am Kopf wirkt wie Helm oder Mütze (Plungo beim Zeichnen, 01.01.2027): Platte flach auf den Schädel legen, kein überstehender Rand, und eine Hautwulst über den Rand wachsen lassen.
- Heller Ring mit kleiner Pupille wirkt wie ein Kulleraugen-Aufkleber (Chimbo, Lunafin, 01.01.2027): dunkler Ring, große Pupille, ein kleiner Lichtpunkt.
- Dunkles Tier vor dunkler Deckung verschwindet (Flapsi, Starloom, 01.01.2027): helleren Schein hinter das Tier setzen oder den Kopf heller färben als den Körper (Glaskrag).
- Kopf hängt tief zwischen zwei Beinen und liest sich von vorn als Bauch (Palmoo, Boldozy beim Zeichnen, 01.01.2027): Kopf zur Seite drehen oder mit dünnem Hals und Luft ringsum frei stellen.
- Aufrechtes Rohr mit Lappen und Flossen wirkt als Umriss wie ein Totempfahl (Sandoo): S-Bogen, schlanker Hals, unter dem Kopf Luft lassen.
- Flossen mit Fingern wirken wie Menschenarme: kurze, breite Paddel mit stumpfen Nägeln.
- Dünner Schwanz genau hinter dem Tier liest sich von vorn als Zitze oder fehlt: in der Ruhehaltung zur Seite schwingen.
- Zwei Flieger in derselben Welt (Kitelo, Duskaboo): verschiedener Grundumriss nötig, sonst sind sie klein nicht zu unterscheiden.
- Umriss von vorn (Blibbo, 01.01.2027): das Erkennungszeichen verschwand im Körper, und die Schwanzspitze hing zwischen den Beinen und wirkte anstößig. Von vorn muss das Merkmal über den Körper
  hinausragen, und zwischen den Beinen darf in keiner Haltung etwas Spitzes hängen. Vor der Farbe prüfen.
- Hockendes Tier ohne sichtbares Knie (Blibbo): das angewinkelte Bein muss im schwarzen Umriss von der Seite stehen, mit Luft zum Körper.
- Stacheln an einer Öffnung lesen sich als Zähne, das Tier wirkt feindlich und wie ein bekanntes Monster (Noctulip): weiche Fransen, die nach außen und hinten zeigen. Frage an jeden Prüfer: Wirkt es
  feindlich, und erinnert es an eine bekannte Figur?
- Kopf, Schnabel und Hals verschmelzen von vorn (Wadlo): zwischen den Teilen braucht der Umriss eine sichtbare Kerbe.
- Lampen von vorn: runder Kopf auf Stiel sieht aus wie Keule, Spiegel oder Ventilator. Jede Stufe braucht auch von vorn etwas, das seitlich hinausragt.
- Prüfer vor „fertig“ (Noctulip, 01.01.2027): Ich fand sie fertig, ein frischer Prüfer gab nur 6. Jedes Stück geht nach der Farbe noch einmal an jemanden, der es nicht kennt, erst dann zählt es als fertig.
- Scheue Haltung zerknüllt das Modell (Noctulip): sie braucht eine eigene saubere Form, nicht nur gedrehte Knochen. Einzeln ansehen, in voller Größe.
- Leuchtpunkte überstrahlen das Gesicht (Noctulip): Augen müssen bei ganzer Figur im Bild noch lesbar sein, Leuchten um sie herum wegnehmen.
- Kleine Kugeln mit sichtbaren Ecken, und Kugeln, deren Stiel von der Seite verschwindet (wirken schwebend): von nah und von der Seite prüfen.
- Puppengelenke (Lillop, Blumsy, 01.01.2027): gerade Rohre mit Kugeln und schwarzen Ringen wirken wie Spielzeug. Oberschenkel und Schienbein verjüngen sich, das Knie ist eine weiche Verdickung.
- Scheu wirkt mürrisch (Blumsy): waagrechte schwere Lider. Lider fallen nach außen ab, der Lichtpunkt bleibt sichtbar, der Blick geht zur Seite.
- Lidrand als Drahtring neben dem Auge (Blumsy): der Rand liegt auf der Kugel auf und ist dick genug.
- Schwanz dicker als der Kopf und hinten eingekerbt (Glubbin): im Umriss zwei Köpfe. Der Kopf ist die größte Masse, der Schwanz läuft dünn aus.
- Stachelige dünne Beine an rundem Bauch (Hummbo): wirkt wie eine Zecke. Weiche Beine mit Polstern, der Kopf klar über den Schultern.
- Stimmungen unterscheiden sich kaum (Wadlo, Lillop, Glubbin, 01.01.2027, drei Prüfer, 5 bis 6 Punkte): Die Stimmung muss im ganzen Körper und im schwarzen Umriss zu sehen sein, nicht nur an den Lidern.
  Neugierig: nach oben und vorn gestreckt, Kopf etwa 15 Grad schief, Merkmal offen zum Betrachter, ein Fuß gehoben. Scheu: tiefer, zur Seite gedreht, Merkmal zu, Blick zur Seite. Vor dem Rendern die drei Umrisse nebeneinander legen.
- Gehobenes Bein lässt den Oberschenkel zurück (Wadlo): Rohr endet am Bauch. Der Oberschenkel geht mit.
- Kleine runde Dinge mit Ecken (Lichtpunkte, Zehen, Ränder): glätten, mehr Seiten.
- Leuchtteil wirkt lose (Beamer 3): in eine sichtbare dunkle Rille setzen, nichts sticht durch die Kante.
- Nachts bleiben nur Kugeln übrig (Beamer 4): Reflektor mit gemaltem Lichtverlauf und schmalem Leuchtring. Höhere Stufe muss nachts reicher aussehen als die niedrigere.
- Werkzeuge sieht der Spieler meist von hinten: Rückseite genauso ausarbeiten.
- Jedes Blatt bekommt eine Reihe mit dem schwarzen Umriss.
- Von hinten kein Licht (Beamer 4, 01.01.2027): Der Spieler sieht Werkzeuge fast immer von hinten. Ein kleiner Leuchtspalt oder Ring hinten, höchstens einer je Kopf.
- Bewegliche Klappen, die in Ruhe nicht schließen (Beamer 2): Ruhehaltung genauso prüfen wie die Arbeitshaltung.
- Glühbirne ohne Fassung (Beamer 0): wirkt wie eine lose Kugel. Sockel und Hals zeigen.
- Das Gratisstück darf nicht das größte sein (Beamer 0): Größe in der Hand je Stufe vergleichen.
- Leuchttier ist nachts tot (Noctulip, Pearlo, 01.01.2027): Nur der Kern leuchtet, der Rest wird schwarz. Das Licht des Kerns auf die Umgebung malen (Blütenblätter, Schale, Hände), Augen bleiben lesbar.
- Perle sieht aus wie ein Eidotter (Pearlo): Leuchtfarbe zu orange. Mitte fast weiß, Schimmer am Rand, Unterseite dunkler.
- Ruhe schon so offen wie neugierig (Pearlo): In Ruhe halb zu, damit das Öffnen eine Überraschung bleibt.
- Leuchten zwischen Rippen an der Kehle liest sich als Zahnreihe (Cometot, 01.01.2027), blasse Zapfen um den Mund als Reißzähne (Snoozle): ein weiches Fenster mit krummen Adern, am Mundrand nichts Spitzes.
- Langes Band von vorn nur ein Klumpen (Noodlune): Die Schlaufe muss so weit sein, dass man von vorn durch sie hindurchsieht.
- Kopf und Bauch verschmelzen von vorn (Moofin): Der Kopf hängt deutlich unter oder neben dem Rumpf, bei Seitenaugen liegt keine Flosse darüber (Zippet).
- Flügelspitze wirkt abgehackt (Eclipsoo): Vorder- und Hinterkante müssen in einem Punkt enden.
- Schriftstein mit aufgeklebter Schiefertafel sah aus wie eine Schultafel (02.01.2027): Flächen für Zeichen in den Stein selbst einarbeiten (geriebene Fläche, flache Schalen).
- Stein mit Zeichen stand genau hinter einer Lampe: auch die Blickrichtung zur Vorderseite freihalten, nicht nur den Boden (`fit` prüft nur den Boden).
