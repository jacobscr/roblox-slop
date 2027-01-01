# Vorbilder: Wie Spiele Außenposten anordnen

Stand 01.01.2027. Anlass: Jacob am 01.01.2027 (zu viele gleiche Dinge, Sachen auf Wegen, drei Landefelder nebeneinander, Objekte ohne Grund). Nur Prinzipien, keine fremden Modelle, Namen oder Figuren.

**Zeichen:** **[Q]** = auf der verlinkten Seite gelesen. **[B]** = an einem verlinkten Bild selbst gesehen (Deutung möglich). **[A]** = nur Suchauszug, Seite war nicht abrufbar. **[F]** = meine Folgerung für uns, Zahlen sind Startwerte zum Testen.
**Maß [F]:** 1 m ≈ 3 Studs (Figur etwa 5 Studs hoch).

## 1. Landeplatz
- Kleiner Außenposten in No Man's Sky: **ein** Feld [Q: [Carl's Guides](https://carlsguides.com/nomanssky/finding-trading-posts.php)]. Große Handelsstation: sieben [A: [Destructoid](https://www.destructoid.com/?p=583960)]. Von oben liegen die Felder dort als **eine** Anlage um ein kleines Haus [B: [Bild](https://www.carlsguides.com/nomanssky/pictures/trade-routes/found-trade-station.jpg)].
- In Siedlungen ist der Landeplatz ein eigener Gebäudetyp neben Markt, Farm, Lager, Turm und Technikhaus [Q: [Gamer Guides](https://gamerguides.com/no-mans-sky/guide/settlements/how-planetary-settlements-work/overview-of-construction-opportunities)]. Im Werbebild: eine niedrige Plattform mit Sockel, am Rand drei Fässer und **eine** Lampe, sonst frei [B: [Bild](https://www.nomanssky.com/media/legacy/uploads/2021/09/planetary-settlements-1-1040w.jpg)].
- Zwei Felder mit Unterschied: In einer Spielerbasis liegt das Besucherfeld **vor** dem Eingang (vier rote Lampen), das eigene **im Hinterhof** bei den Fahrzeugen [Q: [Valhalla-Bericht, PDF](https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-3575-1/dissemination/pdf/Valhalla-Site-Report.pdf)]. Eine andere Basis steht auf einer schwebenden Plattform mit einem Feld und langer Rampe [Q: [Sanctuary-Bericht, PDF](https://archaeologydataservice.ac.uk/catalogue/adsdata/arch-3557-1/dissemination/pdf/16-Sanctuary-SiteReport.pdf)].
- Astroneer: Ein Startfeld direkt neben der Unterkunft, Mitspieler landen auf demselben. Ragt Gelände hinein, zeigt das Feld Orange und lässt sich **nicht aufstellen**, erst bei Grün [Q: [Astroneer Wiki](https://astroneer.wiki.gg/wiki/Landing_Pad)]. Das gepackte Feld steht auf ausgestellten Füßen [B: [Bild](https://astroneer.wiki.gg/images/Landing_Pad.png)].
- Echte Regeln (ICAO-Heliporthandbuch): freier Ring von mindestens 3 m oder einem Viertel der Fluggerätgröße, darin nur Nötiges wie Lampen und Löschgerät. Mindestens ein Windsack. Randlampen bei runden Feldern höchstens alle 5 m, mindestens zehn. Auf Plattformen zwei bis drei Zugänge [Q: [PDF beim BAZL](https://www.bazl.admin.ch/dam/de/sd-web/OoMn9cGIEUCc/Heliport%20Manual%209261_cons_en.pdf)].

**Für uns [F]:**
- Im Code stehen drei gleiche Felder (`Village.PADS`), je 25 Studs, 33 bis 55 Studs auseinander, zwei davon „visitors“. Der Grund (mehrere Spieler landen) ist im Bild nicht ablesbar.
- **Empfehlung: ein Hauptfeld.** Braucht der Mehrspielerflug mehr Plätze, dann als **eine** Anlage: gemeinsames Deck, ein Steg, ein Windsack, Felder mit Nummern 1 bis 3. Nicht drei einzelne Scheiben.
- Abstand Feldrand zu Haustür 25 bis 40 Studs, mit Sichtlinie. Freier Ring mindestens 8 Studs, darin nichts höher als 1 Stud außer der Rakete.
- Am Hang: bergseitig Abstand, talseitig Stützen mit Streben bis in den Fels, Schürze aus Blech oder Stein. Rampe höchstens 20 Grad zum Weg, Leiter nur als zweiter Zugang.
- 10 flache Randlampen, ein Kreis, eine Nummer, eine Pfeilmarke zum Ausgang. Außerhalb des Rings auf **einer** Seite: Tankstelle, Löscher, Windsack, Frachtkarre. Die übrigen Seiten bleiben leer.

## 2. Schilder und Orientierung
- Breath of the Wild: große Formen dienen als Landmarke, mittlere verdecken die Sicht, kleine bestimmen das Tempo [Q: [CEDEC-Übersetzung](https://gist.github.com/idbrii/e39fe96279aa1670319bfa521d907399)]. Kleinere Ziele erkennt man von weitem an je einem Zeichen: Rauch, Leuchten, Holzpferd am Stall [Q: [GMTK](https://gmtk.substack.com/p/how-nintendo-solved-zeldas-open-world)].
- Wege beginnen und enden fast immer an einem Ort, Landmarken stehen fast immer bei einem Ort [Q: [Game Developer](https://gamedeveloper.com/design/realism-and-legibility-in-open-world-level-design)].
- Fisch: Der Leuchtturm überragt die Startinsel [B: [Moosewood](https://static.wikitide.net/fischwiki/f/fd/Moosewood.png)]. Bei Roslit sind Vulkan, Leuchtturm und Stege auf einen Blick unterscheidbar [B: [Roslit Bay](https://static.wikitide.net/fischwiki/3/32/RoslitFar.png)]. Im Dorfbild steht **kein** Wegweiser: Kiesweg, offene Ladenfronten und Meerblick reichen [B: [Dorf](https://static.wikitide.net/fischwiki/c/cb/MoosewoodVillage.png)].
- Firewatch: Aussichtsturm als Silhouette [B: [Bild](https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/383870/ss_c7e16bc8d5a6d40ab1f7c339395d26d8f6eb57ff.1920x1080.jpg)], dazu Karte und Kompass in der Hand [B: [Bild](https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/383870/ss_4b9d67ae2af0da570d03731d93b095d0203b973d.1920x1080.jpg)]. Vorratskisten im Gelände enthalten Kartenteile der Umgebung [A: [Gamepressure](https://www.gamepressure.com/firewatch/world-map/z0852a)].
- Echte Wanderwege: Schilder an Kreuzungen und Startpunkten; Zwischenmarken nur, wo der Weg nicht erkennbar ist. Besser den Weg deutlicher machen als mehr Marken setzen [A: [US Forest Service](https://www.fs.usda.gov/t-d/pubs/htmlpubs/htm07232806/page13.htm)]. Einfache Wege brauchen oft keine Wegweiser, Warnschilder stehen etwa 1 m **neben** dem Weg [Q: [Rails to Trails](https://www.railstotrails.org/trail-building-toolbox/signage-and-surface-markings/)].
- Zu viele Hinweise lassen eine Welt wie einen Freizeitpark wirken [Q: [Unity](https://unity.com/blog/level-design-basics)].

**Für uns [F]:** Auf der ganzen Karte 5 bis 7 Wegweiser, nur wo sich Hauptwege trennen und das Ziel nicht zu sehen ist. 3 bis 4 Studs neben der Wegkante. Am Landeplatz eine Übersichtstafel statt vieler Schilder. Je Viertel ein Zeichen am Himmel: Signalturm, Leuchtturm, Kronendorf, Riesenpilz, Wasserfall, Windrad.

## 3. Wege und Lampen
- Fisch, Dorf: hellerer Kies, unregelmäßiger Rand, Büsche am Rand. Im Bild drei Laternenpfähle und ein Verandalicht, **neben** dem Kies und an Häusern [B: [Dorf](https://static.wikitide.net/fischwiki/c/cb/MoosewoodVillage.png)]. Stege haben Lampen, weil dort die Kante ins Wasser liegt [B, Grund = F: [Moosewood](https://static.wikitide.net/fischwiki/f/fd/Moosewood.png)].
- Firewatch: dunkler, schmaler Erdweg, hohes Gras bis an die Kante, Licht am Ende, keine Pfosten im Bild [B: [Bild](https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/383870/ss_eb64648f294463df89e55f9363cdf159aebcf11e.1920x1080.jpg)].
- Astroneer: Leinenpfosten verbinden sich nur in Reichweite, die Farbe zeigt die Versorgung [Q: [Wiki](https://astroneer.wiki.gg/wiki/Tethers)]. Nebenbei führt die Kette zurück [A: [Steam und Ratgeber](https://www.gamepressure.com/astroneer/tips-for-beginners/z0bdc7)]. Die Marke hat also zuerst einen Zweck.
- Licht gehört an Ausgänge, Wege und Ziele [Q: [Unity](https://unity.com/blog/level-design-basics)].

**Für uns [F]:** Lampen nur an Tür, Treppe, Brückenkopf, Steg, Kreuzung und scharfer Kurve. Im Dorf alle 40 bis 60 Studs, wechselnde Seiten, 2 bis 3 Studs neben der Kante. Außerhalb des Dorfs keine Lampenreihen, sondern Leuchtpflanzen, Steinmänner (nur auf kahlem Fels) und Seile an Absturzkanten. Hauptweg 8 bis 10 Studs, Pfad 4 bis 5. Der Weg plus 2 Studs je Seite ist Sperrzone für alles Feste. Niedriges Gras darf die Kante brechen.

## 4. Gruppen statt Streuung
- Bethesda: Wiederholte **Kleinteile** fallen schneller negativ auf als wiederholte Architektur; kopierte Räume wurden deshalb abgeschafft [Q: [Kotaku](https://kotaku.com/an-incredibly-in-depth-look-at-the-making-of-skyrim-481342214)].
- The Witness: Jedes Objekt hat einen Zweck. Gestein bestimmt Baustoff und Bewuchs, Bauten haben mehrere Nutzungszeiten, zum Beispiel Hügel, dann Wachturm, dann Windmühle mit Pumpe [Q: [Fletcher Studio](https://www.fletcher.studio/blog/2017/5/26/the-witness-designing-video-game-environments)].
- Firewatch kam mit 23 Baummodellen aus [Q: [80.lv](https://80.lv/articles/creating-the-world-of-firewatch)]. Natur verträgt Wiederholung, Gebrauchsgegenstände viel weniger [F].
- No Man's Sky: Siedlungen beginnen mit wenigen Häusern um eine Mitte [Q: [Frontiers](https://nomanssky.com/frontiers-update/)]. Ein Marktstand ist ein Bündel aus Plane, Theke, Holzrost, Kisten und einem hohen Segel, daneben leeres Gras [B: [Bild](https://www.nomanssky.com/media/legacy/uploads/2021/09/planetary-settlements-2-1040w.jpg)].
- Subnautica: Die Inselbasis besteht aus einer Hauptbasis und kleinen Beobachtungsposten auf den Gipfeln, gebaut zum Studium der Umgebung [A: [Wiki](https://subnautica.fandom.com/wiki/Degasi_Seabases)]. Neben einer Rettungskapsel liegt ein Fahrzeugteil mit eigener Ursache [A: [Wiki](https://subnautica.fandom.com/wiki/Destroyed_Lifepods)].

**Für uns [F]:** Eine Gruppe = 1 großes Teil, 1 bis 2 mittlere, 1 bis 3 kleine, alle für **dieselbe** Tätigkeit, auf 10 bis 15 Studs. Danach 40 bis 80 Studs nur Natur. Kein Lager ohne Gerät, das etwas lagert. Abwechslung durch Zustand (offen, zu, leer, geflickt, zugedeckt), nicht durch Farbe allein. Drei gleiche Fässer in einem Gestell sind ein Objekt, drei verstreute sind Füllung.

## 5. Uferposten und Bergstation
- Leuchtturmstation: Turm, Wärterhaus, Zisterne, Bootshaus oder Lager. Brennstoff lag wegen Brandgefahr in einem eigenen Ölhaus [Q: [NPS Cape Lookout](https://www.nps.gov/calo/learn/historyculture/clls-buildings.htm)]. Später stand in so einem Haus ein Notstromaggregat [Q: [NPS Cape Hatteras](https://www.nps.gov/caha/learn/historyculture/thelightstationfaqs.htm)].
- Fisch: Am Steg stehen Bootshändler und Tauchgerät, Köderkiste am Strand, Läden eine Stufe höher im Dorf [Q: [Moosewood](https://fischipedia.org/wiki/Moosewood)]. Sunstone: Stege auf Stützen am Fels, Kräne mit hängender Last, Zeltplanen, Lichterkette [B: [Bild](https://static.wikitide.net/fischwiki/d/dd/Sunstone_Island.png)].
- Wetterstation: Windmesser 10 m hoch auf offenem Grund, Abstand zehnmal so weit wie das Hindernis hoch ist [A: [Campbell Scientific](https://www.campbellsci.com.au/weather-station-siting)].
- **Ufer [F]:** unten nur Nasses (Steg, Boot, Netz, Pegel, Probennahme), oben Trockenes (Haus, Werkstatt, Lager). Brennstoff allein. Stelzen nur, wo Wasser steigt.
- **Berg [F]:** Hütte im Windschatten, Messmast frei auf der Kuppe, Kabel sichtbar dazwischen. Dazu Lastenaufzug (erklärt, wie alles hochkam), Wassertank, Abspannseile. Wenig Lager, weil alles getragen wird.

## 6. 30 kleine Szenen für unsere Karte [F]
Die Zahl gilt für die ganze Karte. Vorhandenes (Pegelstation, Sporensammler, Marktstände) weiterverwenden, nicht doppelt bauen.

| Nr | Szene | Wer, wozu | Teile | Wo | Zahl |
|---|---|---|---|---|---|
| 1 | Tankstelle | Platzwart betankt Raketen | Tank auf Kufen, Pumpe, Schlauchtrommel, Löscher | Landefeld, außerhalb des Rings | 1 |
| 2 | Frachtumschlag | Lieferung wartet auf Abholung | Karre, 2 verschiedene Kisten, Netz, Frachtliste | Zugang des Landefelds | 1 |
| 3 | Windposten | Piloten lesen den Wind | Windsack, kleiner Messkopf, Abspannung | Rand des Landefelds | 1 |
| 4 | Ankunftstafel | Neue sehen, wo was ist | Übersichtskarte, Dach, Bank | Ende der Landerampe | 1 |
| 5 | Triebwerkswerkstatt | Mechanikerin zerlegt ein Triebwerk | Bock mit Triebwerk, Werkbank, Ölwanne, Plane | Dorfrand nahe Landefeld | 1 |
| 6 | Dorfbrunnen | Alle holen Wasser | Handpumpe, Becken, 2 Kannen, nasser Stein | Dorfmitte | 1 |
| 7 | Gemeinschaftsküche | Forscher essen abends zusammen | Feuerstelle, Kessel, langer Tisch, Hocker, Sonnensegel | Dorf, windgeschützt | 1 |
| 8 | Wäscheleine | Bewohner trocknen Arbeitskleidung | 2 Pfosten, Leine, Overalls, Korb | hinter einem Wohnhaus | 1 |
| 9 | Pflanzversuch | Botaniker testet heimische Pflanzen | 3 Hochbeete verschiedener Reife, Gießkanne, Etiketten | sonnige Dorfseite | 1 |
| 10 | Funkecke | Funker hält Kontakt zum Orbit | Schüssel, Klapptisch, Gerät, Kabel zum Haus | Signalturm | 1 |
| 11 | Stromhaus | Technik versorgt das Dorf | Generator, Batterieschrank, Kabelkanal, Zaun | abseits der Wohnhäuser | 1 |
| 12 | Bootssteg | Fährfrau setzt über | Boot, Poller mit Tau, Lampe, Ruder | Seeufer | 1 |
| 13 | Netzreparatur | Fischer flickt sein Netz | Gestell mit Netz, Hocker, Schwimmer, Garnkorb | Stelzenhaus, Veranda | 1 |
| 14 | Wasserprobe | Forscherin misst täglich | Ausleger, Probenflaschen im Gestell, Klappstuhl, Heft | Stegende | 1 |
| 15 | Brennstoffhaus | Leuchtturmwärter trennt Brennbares | Steinhäuschen, Kanister innen, Sandeimer, Warnzeichen | 25 Studs neben dem Leuchtturm | 1 |
| 16 | Tauchplatz | Taucher steigen zur Grotte ab | Leiter, Flaschengestell, Anzug am Haken, Leine mit Boje | Felsufer bei der Grotte | 1 |
| 17 | Altes Boot als Beet | Bewohner nutzen ein leckes Boot weiter | halbes Boot, Erde, Pflanzen, Bank | Ufer am Dorfweg | 1 |
| 18 | Beobachtungsversteck | Biologe beobachtet Tiere ungestört | Tarnplane, Sitzbrett, Fernrohr, Futterstelle mit Abstand | Waldlichtung an der Fangstelle | 2 |
| 19 | Lastenwinde | Kronendorf zieht Vorräte hoch | Ausleger, Seil, Korb, Landefläche unten | Fuß eines Kronenbaums | 1 |
| 20 | Seilwerkstatt | Brückenbauer pflegt Hängebrücken | Seilrolle, Ersatzbretter, Sägebock, Werkzeugtasche | Brückenkopf im Wald | 1 |
| 21 | Nistkästen | Forscher zählen Flieger | 3 verschiedene Kästen, Leiter, Zählbrett | ein alter Waldbaum | 1 |
| 22 | Sporenlabor | Pilzforscherin trocknet Proben | Trockengestell, Glasglocken, Sieb, Atemmaske | Berghütte am Pilzberg | 1 |
| 23 | Kletterstart | Bergwacht sichert den Steilweg | Seil an Ringen, Helmhaken, Eisentritte, kleine Kiste | Fuß der Steilwand | 2 |
| 24 | Notunterstand | Wanderer warten Sporenregen ab | Windschirm, Pritsche, Decke, Notfunk | halbe Höhe am Berg | 1 |
| 25 | Strömungsmessung | Hydrologe misst die Quelle | Messlatte, Flügelrad am Seil, Steg, Rekorder | ruhiges Becken über den Fällen | 1 |
| 26 | Malplatz | Jemand zeichnet die Aussicht | Staffelei, Hocker, Farbkasten, Skizze | Aussicht auf die Fälle | 1 |
| 27 | Windradwartung | Technikerin tauscht ein Blatt | Rotorblatt auf Böcken, Flaschenzug, Werkzeugkiste | Windterrassen, am Mastfuß | 1 |
| 28 | Drachenwetter | Meteorologe schickt Messdrachen hoch | Winde, Drachen am Seil, Gewichte, Klappkoffer | offenste Windterrasse | 1 |
| 29 | Grabungsfeld | Geologen legen eine Schicht frei | Schnurraster, Pinsel und Kellen, Sieb, Fundkiste | trockene Höhle, Seitenkammer | 1 |
| 30 | Höhlenlager | Vermesser kartieren das Höhlennetz | Zelt, Kartentisch, Lampe mit Kabel zum Eingang, Seilsack | hinter dem Höhleneingang | 1 |

## 7. Nicht geklärt
- Keine Quelle nennt feste Abstände von Feld zu Haus oder von Lampe zu Lampe in den Spielen. Diese Zahlen sind von mir und müssen in Studio geprüft werden.
- Fandom-Wikis, Destructoid, Zelda Dungeon und der US Forest Service waren nicht direkt lesbar. Zu Waldschildern in Firewatch und Subnautica-Innenräumen fand ich nichts Belastbares. Nichts davon habe ich selbst gespielt.
