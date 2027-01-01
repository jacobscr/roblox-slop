# Star Pals (Arbeitstitel) – Spielkonzept v1

Stand 31.12.2026. Entschieden vom Kopf (Fable) auf Basis von Jacobs Vorgaben und der Recherche in `docs/recherche/`.
Was mit **[Jacob]** markiert ist, hat er selbst gesagt und ist fest. Alles andere ist Entwurf und darf nach Tests geändert werden.

## 1. Das Spiel in einem Satz
Du fliegst mit deiner kleinen Rakete zu Landeplätzen auf fremden Planeten, lockst dort niedliche Aliens an,
gewinnst mit einem sanften Lichtstrahl ihr Vertrauen und sammelst sie. Was auftaucht, ist Glück. Kein Kampf.

Feste Vorgaben **[Jacob]**: Vorbild Fisch. Weltraum. Glücksprinzip mit seltenen Funden. Upgrades für die Werkzeuge.
Kein Kampf. Planeten sind keine Minikugeln: man landet, und nur ein begrenzter Teil ist begehbar. Mehrere getrennte
Orte je Planet. Je Ort Fangstellen wie bei Fisch. Alle Aliens niedlich, nur die ganz harten nicht. So benutzerfreundlich
wie möglich. Zwei Planeten und das ganze System in der ersten Fassung.

## 2. Kernschleife (Ziel: 10 bis 15 Sekunden je Fang)
1. **Irgendwo stehen bleiben.** Fangen geht überall im Freien (siehe Abschnitt 14, „Fangen überall“). Der Ort bestimmt, was kommt.
2. **Locken.** Ein Tipp auf den großen Knopf. Ein Leckerli fliegt hin. Warten 2 bis 6 s (erster Fang 1 s).
3. **Strahl halten.** Das Alien schaut hervor. Halten, solange es neugierig ist. Loslassen, wenn es schüchtern wird.
   Der Vertrauensring füllt sich von 25 % auf 100 %. Kein Zielen, ein Daumen genügt.
4. **Enthüllung.** Karte mit Art, Seltenheit, Größe, Variante, Wert. Bei neuer Art „NEW“.
5. **Rucksack voll?** Am Kiosk neben dem Landeplatz verkaufen (Sternenstaub) oder behalten.
6. **Aufrüsten und weiterfliegen.** Bessere Werkzeuge, neue Landeplätze, neuer Planet.

Genaue Zahlen des Minispiels: `docs/recherche/fisch-und-fangmechanik.md`, Abschnitt „Sanfter Strahl“ (Tabellen
Phasen, Regeln je Stufe, Werkzeugwerte). Diese Tabellen gelten als Startwerte.

Benutzerfreundlichkeit, fest eingeplant:
- Werkzeug ist immer ausgerüstet. Kein Inventar-Gefummel vor dem Fangen.
- Bis „Selten“ kann man nichts falsch machen (Dauerhalten reicht). Erst ab „Episch“ muss man loslassen.
- Flucht kostet nichts außer Zeit: Leckerli kommt zurück.
- **Schnellfang** ab 5 Fängen derselben gewöhnlichen oder ungewöhnlichen Art: ein Tipp, 0,8 s.
- **Auto-Fang** gratis ab 25 Fängen insgesamt, bis „Selten“, etwa 70 % Tempo. Ruft den Spieler bei Episch oder neuer Art.
- Option „Antippen statt Halten“. Zustände immer über Gesicht, Symbol, Ton und Farbe zugleich.
- Kiosk (verkaufen, Werkzeuge, Leckerlis) steht an jedem Landeplatz, höchstens 15 s Fußweg von jeder Fangstelle.

## 3. Welt
> **Überholt in Größe und Dichte durch Abschnitt 12 (Offene Welt, 31.12.2026 abends).** Die Tabelle der Planeten und Landeplätze gilt weiter.

Ein einziger Roblox-Place. Fünf weit getrennte Inseln im Raum, per Rakete (Sternkarte) erreichbar.
Kein Planet wird als Kugel gezeigt. Jeder Landeplatz ist ein abgegrenztes Stück Landschaft (rund 220 × 220 Studs
begehbar) mit natürlichen Rändern (Klippen, Felsen, Wasser, Kristallwände), eigenem Himmel und eigenem Licht.
Am Horizont sieht man Kulisse, die man nicht betreten kann, damit es nach „großer Planet“ aussieht.

| Planet | Landeplatz (Site-ID) | Stimmung | Fangstellen (Spot-ID) | Rakete |
|---|---|---|---|---|
| **Pompom** (Bonbonwelt, freundlich) | Bubble Meadow (`pompom_meadow`) | türkises Gras, warmes Abendlicht, Seifenblasen | Flower Patch (`meadow_flowers`), Bubble Pond (`meadow_pond`) | Start |
| | Pink Dunes (`pompom_dunes`) | rosa Sand, Oase, runde Felsen | Oasis (`dunes_oasis`), Wind Rocks (`dunes_rocks`) | Stufe 1 |
| **Glimmer** (Kristallwelt, Nacht) | Crystal Hollow (`glimmer_hollow`) | violette Kristalle, Sternenhimmel, Leuchten | Crystal Garden (`hollow_garden`), Glow Cave (`hollow_cave`) | Stufe 2 |
| | Frost Lake (`glimmer_lake`) | jadegrünes Eis, Polarlicht, Schnee | Ice Holes (`lake_holes`), Aurora Ridge (`lake_ridge`) | Stufe 3 |

Jeder Landeplatz hat: Landefläche mit der eigenen Rakete (öffnet die Sternkarte), Kiosk-Roboter, Alien-Buch-Tafel,
eine Landmarke (mind. 1,5-mal so hoch wie der Rest), zwei Fangstellen mit eigenem Mini-Biotop.
Neue Spieler starten direkt auf Bubble Meadow, 30 Studs vor der ersten Fangstelle. Eine Raumstation gibt es in v1
bewusst nicht (kürzere Wege, weniger Ladezeit). Sie ist als späterer Treffpunkt vorgesehen.

Flug: Sternkarte öffnen, Planet wählen, Landeplatz wählen, 2 bis 3 s Startsequenz, Landung. Gesperrte Ziele zeigen
Preis und die nötige Raketenstufe.

## 4. Aliens
42 Arten in v1. Je Landeplatz 10 (3 gewöhnlich, 2 ungewöhnlich, 2 selten, 2 episch, 1 legendär), dazu je Planet 1 mythisch.

Verteilung je Landeplatz mit den Fangstellen A und B:
- A: Gewöhnlich 1 und 2, Ungewöhnlich 1, Selten 1, Episch 1, Legendär
- B: Gewöhnlich 2 und 3, Ungewöhnlich 2, Selten 2, Episch 2, Legendär
- Das mythische Alien des Planeten gibt es nur an einer bestimmten Fangstelle und nur unter einer Bedingung
  (Pompom: `dunes_rocks` bei Nacht. Glimmer: `lake_ridge` während des Polarlichts).
- Eine der epischen Arten je Landeplatz kommt nur nachts.

Aussehen **[Jacob]**: alle niedlich. Regeln: runde Formen, großer Kopf, große glänzende Augen mit zwei Lichtpunkten,
kurze Gliedmaßen, 2 bis 3 Farben, weiche Bonbonfarben, kleine Wackel- oder Hüpfbewegung. Legendäre dürfen „cool“ aussehen,
bleiben aber rund. Nur die zwei mythischen sind hart: kantig, dunkel, leuchtende schmale Augen, Stacheln oder Hörner.

Aliens werden aus Daten gebaut (`AlienBuilder`): Körperform, Farben, Augen, Extras (Antennen, Ohren, Schwanz, Flügel,
Flecken, Leuchten, Krone, Hörner), Größe, Bewegungsart. So sind alle Arten stilgleich, leicht fürs Handy und erweiterbar.

Jeder Fang würfelt zusätzlich:
- **Größe:** Tiny 10 % (×0,6), Normal 70 % (×1), Big 16 % (×1,6), Giant 4 % (×3).
- **Shiny:** 1 zu 40, Wert ×3, Funkeln und hellere Farben.
- **Wettervariante:** nur während eines Wetter-Events, 1 zu 8, Wert ×2 (Pompom: „Bubbly“, Glimmer: „Aurora“).

## 5. Glück und Seltenheit
Grundchancen je Fangstelle nach Stufe: Gewöhnlich 60 %, Ungewöhnlich 25 %, Selten 10 %, Episch 4 %, Legendär 0,9 %,
Mythisch 0,1 %. Fehlt eine Stufe an einer Stelle (zum Beispiel Mythisch ohne Bedingung), wird ihr Anteil auf die übrigen verteilt.

**Eine** Glücksdefinition: Glück L ist die Summe aller Quellen, gedeckelt bei +300 %. Stufen ab „Selten“ bekommen
Gewicht × (1 + L), „Ungewöhnlich“ × (1 + L/2), danach wird auf 100 % normiert. Dieselbe Tabelle steuert Ziehung und Anzeige.
Quellen: Scanner (bis +150 %), Leckerli (bis +50 %), Wetter-Event (+35 %), Kumpel-Bonus (+10 %, wenn ein anderer Spieler
in 40 Studs Nähe ist), Buch-Bonus (+5 % je vollständigem Landeplatz).

Die aktuellen Chancen stehen immer im Alien-Buch und auf dem Schild jeder Fangstelle, in Prozent und als „1 in X“.
Der Server würfelt, nie der Client. Legendäre und mythische Fänge werden allen auf dem Server angesagt.

## 6. Werkzeuge und Upgrades (nur mit Sternenstaub, nie mit Robux)
| Werkzeug | Wirkung | Stufen |
|---|---|---|
| **Beamer** | Strahlkraft (füllt schneller) und Sanftheit (verzeiht mehr) | 0 bis 5 |
| **Scanner** | Glück und Locktempo | 0 bis 5 |
| **Pack** (Rucksack) | Plätze: 15, 25, 40, 60, 90, 150 | 0 bis 5 |
| **Rocket** | schaltet Landeplätze frei | 0 bis 3 |

Leckerlis (Verbrauch, je Fang eines): Star Candy (+20 % Glück), Speedy Snack (Locken halb so lang), Moon Cake (+50 % Glück).
Ohne Leckerli fängt man ganz normal, sie sind nur ein Bonus.

Jede Stufe sieht anders aus (Farbe, Form, Strahl), damit andere Spieler den Fortschritt sehen.

## 7. Wirtschaft
Währung: **Stardust**. Grundwert nach Stufe: 10, 25, 80, 300, 1.500, 10.000. Wert = Grundwert × Art-Faktor × Größe × Varianten.
Tempo-Ziele (werden per Simulation eingestellt, siehe `tools/pacing_sim.py`):
- erster Fang unter 60 s nach dem Beitritt, erste Belohnung sofort danach
- erstes Upgrade nach rund 5 Minuten
- Pink Dunes nach rund 15 Minuten, Glimmer nach 45 bis 60 Minuten, Frost Lake nach rund 2 Stunden
- alle Werkzeuge auf Maximum nach 10 bis 15 Stunden, das Alien-Buch dauert länger

## 8. Gründe zum Wiederkommen
- **Alien-Buch:** je Art Anzahl, größter Fang, Shiny und Wettervariante gefunden. Sterne je Art. Belohnung je vollständiger
  Fangstelle und Landeplatz (Stardust, dauerhaft +5 % Glück).
- **Tag und Nacht:** 10 Minuten Tag, 5 Minuten Nacht. Manche Arten nur nachts.
- **Wetter-Events:** etwa alle 10 Minuten 3 Minuten lang auf einem Planeten (Pompom: Bubble Rain, Glimmer: Aurora). Mehr Glück,
  eigene Variante, Ansage an alle. Zieht Spieler an denselben Ort.
- **Begleiter:** ein gefangenes Alien läuft hinter dir her. So zeigt man seltene Funde.
- **Spielzeit-Geschenk:** alle 10 Minuten ein Geschenk mit sichtbarem Countdown.
- **Pips Aufgaben:** drei kleine Aufgaben, täglich neu.
- **Kumpel-Bonus:** zusammen fangen bringt beiden Glück.

Später (nicht v1): Raumstation als Treffpunkt mit eigenem Gehege, Tauschen, dritter Planet (Lava), Bestenlisten, Saison-Events.

## 9. Erste Minute (Onboarding)
Roboter **Pip** begleitet den Spieler, höchstens 8 Wörter je Schritt, ein Pfeil zum Ziel, überspringbar:
1. „Walk to the glowing spot!“ (10 s) 2. „Tap to lure an alien!“ 3. „Hold the beam!“ (erster Fang ist immer gewöhnlich und leicht)
4. „Sell it at my kiosk!“ 5. „Buy a better Beamer!“ (Preis so, dass es nach 3 bis 4 Fängen reicht) 6. fertig, Hinweis auf Buch und Rakete.
Keine Pop-ups und keine Käufe in den ersten Minuten.

## 10. Geld (Robux)
In v1 gibt es **keine** Robux-Käufe. Grund: Roblox behandelt bezahltes Glück als „Paid Random Items“ mit Quotenpflicht
und Ländersperren (`docs/recherche/geraet-inventar.md`, 4b). Später nur Bequemlichkeit und Kosmetik (mehr Rucksack, Beamer-Skins),
kein Glück gegen Robux. Quoten zeigen wir trotzdem überall.

## 11. Sprache und Stil
**Aussehen: es gilt `docs/STIL.md` (Fassung 2 vom 31.12.2026). Ältere Angaben zu Bonbonfarben und durchgehend niedlichen Formen in diesem Dokument sind überholt.**

Texte im Spiel auf Englisch (Roblox übersetzt automatisch), alle Texte liegen in einer Datei. UI im LihFolk-Stil:
dunkles Violett, dicke Konturen, Bonbonfarben, runde Schrift. Seltenheit immer als Farbe + Symbol + Wort.
Seltenheitsfarben: Common grau-weiß, Uncommon grün, Rare blau, Epic violett, Legendary gold, Mythic rot-schwarz.

## 12. Offene Welt (Fassung 2, nach Jacobs Rückmeldung vom 31.12.2026, 21:02)
**[Jacob]** „Die Bilder sind noch viel zu wenig. Es muss mehr passieren in der Open World, und die Größe, die man bereisen kann,
soll etwa so groß und umfangreich sein wie eine Fisch-Insel.“

Damit gilt für jeden Landeplatz:

### Größe und Aufbau
- Begehbar rund **600 × 600 Studs** (statt 220), mit Höhenstufen. Einmal quer in rund 40 Sekunden, aber mit Umwegen, Ebenen und Verstecken.
- **5 bis 6 Viertel** je Ort, jedes mit eigenem Charakter und eigener Nebenlandmarke, dazu **eine Hauptlandmarke**, die man von überall sieht.
- Der bisherige Kern (Landefläche, Kiosk, Buch-Tafel) wird die **Dorfmitte**. Rundherum wächst der Ort.
- Weiterhin kein Kugelplanet: natürliche Ränder und eine große Kulisse dahinter.
- Bubble Meadow, Viertel als Vorgabe für den Bauplan: Dorfmitte „Pip Village“, Blumenfelder, Blasensee mit Insel, Pompom-Wald mit dem großen Baum,
  Pilzhügel mit Aussicht, Blasengrotte hinter dem Wasserfall.

### Fangstellen
**Überholt durch Abschnitt 14 „Fangen überall“ (Jacob, 01.01.2027, 13:53).** Die 6 Stellen je Ort bleiben als „besondere Plätze“ bestehen, sind aber nicht mehr die einzigen Orte zum Fangen.
- **6 je Ort:** 4 sichtbare und 2 versteckte. Versteckte Stellen (hinter einem Wasserfall, auf einer Baumkrone, in einer Grotte) geben +25 % Glück,
  beim ersten Finden eine Belohnung und einen Stempel im Buch.
- Die 10 Arten je Ort verteilen sich auf die 6 Stellen. Jede Art hat eine „Heimat-Stelle“ mit höherer Chance. Legendäre gibt es an allen,
  das mythische Alien weiter nur an seiner Stelle unter seiner Bedingung.
- Verkaufen bleibt nah: 2 bis 3 Verkaufsstellen (Pip-Bots) je Ort, höchstens 15 Sekunden von jeder Fangstelle. Der große Kiosk mit Werkzeugen steht im Dorf.

### Leben in der Welt
- **Wilde Aliens laufen sichtbar herum** (gewöhnliche und ungewöhnliche Arten des Ortes, nahe ihrer Heimat-Stelle). Sie schauen Spieler an, hüpfen weg,
  folgen kurz oder winken. Man sieht also, was hier lebt. Gefangen wird weiter nur an Fangstellen.
- **Sichtungen:** Alle paar Minuten taucht irgendwo am Ort ein seltenes oder besseres Alien sichtbar auf, mit Lichtsäule und Ansage an alle am Ort.
  Dort entsteht für 90 Sekunden eine Bonus-Fangstelle mit stark erhöhter Chance auf genau diese Stufe. Alle rennen hin.
- **Sternschnuppen-Schauer:** etwa alle 15 Minuten landen harmlose Sternschnuppen in einem Viertel und hinterlassen Sternsplitter zum Einsammeln.
- **Sternsplitter** liegen überall verstreut (kleine Stardust-Beträge, wachsen nach). Dazu je Ort täglich 5 versteckte **Goldkapseln** mit Leckerlis.
- **Bewohner:** 5 bis 6 freundliche Figuren je Ort (Roboter und Aliens mit Namen), die etwas tun (gießen, angeln, schlafen, tanzen), einen Satz sagen,
  Tipps zu seltenen Aliens geben und kleine Aufträge haben („Fang 3 Blumsy“, „Finde meinen Hut“). Kein Kampf, kein Zeitdruck.
- **Bewegungsspielzeug:** Hüpfpilze, Blasenlifte nach oben, Rutschen, Schnellwege. Auf Glimmer: Kristall-Sprungfelder und Eisrutschen.
- **Tag, Nacht und Wetter** verändern die Welt sichtbar: Glühwürmchen, Laternen, andere wilde Aliens, Blasenregen.
- **Andere Spieler** sieht man fangen (vereinfachter Strahl), ihre Begleiter laufen mit.
- Töne und Musik je Viertel.

### Lebendigkeits-Regel (nach Jacobs Rückmeldung vom 31.12.2026, 22:31: „noch immer leblos, es muss überall was los sein“)
Leben kommt **vor** Feinschliff. Ein Viertel gilt erst als fertig, wenn die Regel dort gemessen erfüllt ist. Gemessen wird an Prüfpunkten im
60-Studs-Raster über alle begehbaren Flächen, auf Augenhöhe der Spielfigur.
- **Lebewesen:** an jedem Prüfpunkt mindestens 5 sichtbare Lebewesen im Umkreis von 70 Studs (wilde Aliens, Bewohner, Szenen-Aliens).
- **Bewegung:** mindestens 8 weitere bewegte Dinge im Blick (Schmetterlinge, Blasen, springende Fische, wippende Blumen, Windräder, Fahnen, Wasser, Laternen).
- **Etwas zu tun:** höchstens 30 Studs bis zum nächsten Ding, das auf den Spieler reagiert (Spielzeug, Splitter, Bewohner, Fangstelle, Szene).
- **Kein toter Weg:** auf keinem Weg vergehen mehr als 5 Sekunden Laufzeit ohne etwas Neues.
- **Szenen:** je Viertel mindestens 4 kleine Szenen, in denen Aliens gemeinsam etwas tun (Band am Pavillon, Wettrennen auf dem See, Picknick, Verstecken
  im Labyrinth, Trampolin-Party auf den Pilzen, Blasenbad am Wasserfall, Schlafhaufen bei Nacht). Wer hingeht, wird einbezogen (winken, mittanzen, Blase bekommen).
- **Verkehr:** Raketen anderer Besucher landen und starten am Landeplatz, eine Blasenbahn fährt den Hauptweg ab (man darf mitfahren), Sternspatzen ziehen in
  Schwärmen über den Himmel, ein Lieferbot dreht seine Runde.
- **Bewohner:** 12 bis 14 statt 6, mit Tagesablauf und Wegen zwischen den Vierteln. Sie stehen nicht nur herum.
- **Wilde Aliens:** bis zu 28 gleichzeitig nahe am Spieler (schwache Geräte 12), in Gruppen statt einzeln: Herden, Fangenspielen, Sitzen auf Pilzen,
  Schwimmen, Rutschen, Mitfahren in Blasen. Gemessen kosten 40 bewegte Aliens 1,4 ms je Bild, das Budget ist da.
- Alles nur im Client, nichts davon hat Wert. Der Server kennt nur Sichtungen, Schauer, Splitter, Kapseln und Aufträge.
- Budget: alle Lebens-Systeme zusammen höchstens 4 ms je Bild am PC, mit „Calm“-Einstellung die Hälfte der Mengen.

### Leben ohne frei laufende Fangtiere (Jacob, 01.01.2027, 13:31) – ersetzt die Punkte „Lebewesen“, „Szenen“ und „Wilde Aliens“ der Lebendigkeits-Regel
Jacob: „Die Aliens sollen nicht einfach vor allem so viele einfach rumrennen, die man fangen kann, sondern als NPCs würde ich eher Roboter machen, die halt sehr viele
verschiedene Texturen haben, beziehungsweise Arten haben […] Die Schmetterlinge und so, die finde ich gut. Und diese ganzen Partikel sehr gut. […] aber die Tiere selber nicht rumrennen lassen.“
- **Fangbare Tiere laufen nicht mehr frei herum.** Wildtier-Zonen und Tier-Szenen sind aus. Ein Tier sieht man beim Fangen an der Fangstelle, als eigenen Begleiter,
  im Buch und bei einer Sichtung (ein einzelnes seltenes Tier an einem Ort, als Ereignis). So bleibt jede Begegnung etwas Besonderes.
- **NPCs sind Roboter** in vielen deutlich verschiedenen Bauarten und Lackierungen (mindestens 8 Bauarten, je mehrere Farbfassungen und Gebrauchsspuren):
  Träger, Vermesser, Gärtner, Mechaniker, Händler, Lotse am Landefeld, Wächter der Fangstelle, Bote. Jeder hat eine Aufgabe, einen Platz und einen Weg, der Sinn ergibt.
  Es gilt die Platzierungs-Regel: lieber wenige mit Grund als viele zum Füllen. Richtwert 12 bis 16 je Ort, höchstens 4 im selben Blick. Aufträge und Tipps kommen von ihnen.
- **Es bleiben:** Schmetterlinge, Vögel, Fische und andere Kleintiere, die man nicht fängt; Partikel (Sporen, Blätter, Glühen, Gischt); bewegte Natur; Verkehr (Bahn, Besucherschiff, Lieferroboter).
- Messung „überall etwas los“ zählt ab jetzt: Kleintiere, Partikel, bewegte Natur, Verkehr, Roboter, Dinge zum Tun. Keine Mindestzahl an Tieren mehr.

### Gelände Fassung 3 (nach Jacobs Rückmeldung vom 31.12.2026, 22:33: „es geht um die welt, das terrain, nicht nur flach, richtig viel los“)
Bewohner sind nicht der Schwerpunkt. Die Landschaft selbst muss stark sein. Die Größe (rund 600 × 600) bleibt. Harte Regeln je Landeplatz:
- **Relief:** Höhenunterschied mindestens 140 Studs. Keine ebene Fläche größer als 50 × 50 Studs außer Wasser und Dorfplatz. Wege steigen, fallen, führen durch und über etwas.
- **Drei Ebenen übereinander** an mindestens vier Stellen: unten Höhle, Schlucht oder Tunnel, in der Mitte Boden, oben Brücke, Kronenweg, Felsband oder schwebende Insel.
- **Große Landformen:** Steilklippen mit Simsen, eine Schlucht mit Fluss, Felsbögen, ein Hochplateau, Terrassen, Höhlen mit zwei Ausgängen, schwebende Inseln (per Lift, Sprung oder Seilrutsche erreichbar).
- **Wasser als System:** Quelle oben, Wasserfälle über mehrere Stufen, Bach durch die Viertel, See, Abfluss über die Kante ins Wolkenmeer.
- **Blickfänge:** je Viertel ein Wahrzeichen von mindestens 70 Studs Höhe, das man von überall sieht, dazu 3 mittlere Schauplätze und viele kleine.
- **Dichte:** in jedem 20 × 20-Feld mindestens 6 Dinge aus 3 Familien (Gräser, Blumen, Pilze, Steine, Büsche, Wurzeln), keine nackte Fläche. Riesenpflanzen mit begehbaren Hüten und Blättern.
- **Entdecken:** je Viertel mindestens 3 Verstecke (Höhlennische, Insel, Baumkrone, Hinterzimmer hinter dem Wasserfall) mit Splittern, Kapsel oder versteckter Fangstelle.
- Boden aus Roblox-Terrain (weiche Hügel), Formen und Bauten aus Teilen und CSG. Leistung wie bisher, gemessen wird nach jedem Viertel.
- **Modelle:** selbst modelliert, mit Mühe. Jedes Wahrzeichen und jede Requisitenfamilie geht durch Tonmodell, Silhouetten-Kritik, dann Farbe und Licht.
  Regeln dazu aus `docs/recherche/optik-und-ki-optik.md` (was auf Roblox gut ankommt und was als billige KI-Optik abgelehnt wird).

### Reihenfolge
Zuerst wird **Bubble Meadow groß** gebaut und Jacob gezeigt. Erst wenn das passt, wachsen Pink Dunes, Crystal Hollow und Frost Lake nach demselben Muster.
Die kleinen Entwürfe der drei Orte bleiben als Kern erhalten.

### Leistung
Streaming bleibt an. Budget gilt je sichtbarem Ausschnitt, nicht je Ort: höchstens 600.000 sichtbare Dreiecke, wilde Aliens nur im Client und nur nahe am Spieler
(höchstens 28 gleichzeitig, schwache Geräte 12; siehe Lebendigkeits-Regel), Sammelobjekte gebündelt.

## 13. Weltraum als Meer (nach Jacobs Wünschen vom 31.12.2026, 22:34 und 22:38)
Jacob: „es soll auch den weltraum geben wo man auch sachen fangen kann. er soll wie das meer in fisch fungieren“ und „landesystem ähnlich wie bei no mans sky.
und dann im weltraum auch sachen zu machen“. Entscheidungen des Kopfes (Einzelheiten in `docs/weltraum/`):

- **Ein zusammenhängender Weltraum („Starsea“)** im selben Place. Man fliegt die eigene Rakete frei mit der Hand. Die Planeten Pompom und Glimmer hängen als große
  Kugeln im All. Sie sind dort nicht begehbar, die Landeplätze bleiben begrenzte Ausschnitte wie bisher.
- **Landen wie in No Man's Sky, ohne Ladebildschirm:** Auf den Planeten zufliegen, die Landeplätze leuchten als Lichtsäulen mit Namen. In einen Korridor einfliegen,
  es folgt der Eintritt in die Atmosphäre (Glühen, Wolkendecke, etwa 1,5 Sekunden). Hinter den Wolken wird die Rakete unbemerkt über den echten Landeplatz gesetzt.
  Danach steuert man selbst den Sinkflug, sieht den Ort von oben und setzt auf einem von mehreren Landefeldern auf. Knopf „Auto-Land“ für Handy und Kinder.
  Start genauso umgekehrt: einsteigen, hochziehen, durch die Wolken, All.
- **Sternkarte bleibt als Autopilot:** nur zu Orten, an denen man schon einmal selbst gelandet ist.
- **Fangen im All:** vom Raumschiff aus mit dem Strahl, gleiches Minispiel, gleicher Server-Wurf. Überall im All gibt es einen Grundbestand („Open Space“),
  dazu benannte Zonen mit eigenen Arten wie Meeresgebiete in Fisch (Pompom Orbit, Nebel, Asteroidengarten, Kometenspur, Glimmer Orbit, Polarlichtschleier, die Tiefe)
  und treibende Schwärme als Bonus-Stellen. Etwa 18 neue Weltraum-Arten, alle niedlich, ein mythisches Wesen nicht.
- **Was es im All sonst zu tun gibt:** Raumstation als Hafen mit Verkauf und Bewohnern, Splitterfelder zum Durchfliegen, treibende Kapseln, Ringrennen,
  Kometen-Ereignisse, ein riesiger friedlicher Sternwal, neben dem man herfliegt, Wurmloch-Abkürzungen. Kein Kampf, kein Absturz, kein Treibstoff-Frust.
- **Raketen** bestimmen Tempo, Schub und Reichweite. Jeder hat von Anfang an eine kleine Rakete. Bessere Raketen öffnen fernere Zonen und Landeplätze
  (weiche Grenze mit freundlichem Hinweis, keine Wand). Preise der Landeplätze bleiben.
- **Technik:** Weltraum-Region hoch über den Landeplätzen im selben Place (Mitte etwa (1500, 7000, 1500), Radius etwa 4.500). Die Rakete gehört im Netz dem Piloten
  (flüssige Steuerung), der Server prüft Tempo, Lage, Zone und Raketenstufe. Übergänge fordert der Client an, der Server entscheidet. Verträge über Tags:
  `SpaceZone` (Attribute `ZoneId`, `Radius`, `MinRocket`), `LandingGate` (Attribute `SiteId`, `MinRocket`), `LandingPad` (Attribute `SiteId`, `PadId`), `SpaceSpot`.

### Entscheidungen des Kopfes nach der Cloud-Welle 2 (31.12.2026, 23:50)
- Planetenkugeln im All haben für den ersten Flugtest Radius 420 (so rechnen `Config/SpaceZones` und `Config/Flight`). Größer erst nach dem Flugtest.
- Vastara ist das dritte „harte“ Alien (mythisch, nur in der Quiet Deep bei Kometenpass). Damit 62 Arten.
- Der erste Flug-Hinweis kommt nach etwa 12 Fängen. Die Startrakete hat jeder von Anfang an.
- Einzelheiten: `docs/weltraum/KONZEPT-WELTRAUM.md`, `docs/weltraum/TECHNIK-FLUG.md`, `docs/integration/flight.md`, `docs/integration/space-data.md`.

## 14. Fangen überall (Jacob, 01.01.2027, 13:53)

Jacob wörtlich: „wie in Fish … dass du halt einfach wirklich sehr viele Orte zum Fangen hast und nicht nur vereinzelt. … Also wir können es so wie in
Pokémon machen, dass du durchs hohe Gras gehst und da dann Sachen findest. … aber überleg dir das noch ein besseres System, damit du halt wirklich nicht
nur in den kleinen Spots auf dem Planeten fangen kannst, sondern wirklich sehr viel.“

**Vorbild Fisch:** Dort wirft man überall aus, wo Wasser ist. Das Gebiet bestimmt, was anbeißt. Besondere Stellen und Bedingungen machen einzelne Orte wertvoll.
Bei uns ist der ganze Planet das Wasser. Übernommen wird nur diese Logik, keine Namen oder Inhalte.

### Drei Schichten
1. **Lebensraum (immer, überall).** Die ganze begehbare Fläche eines Ortes ist lückenlos in **8 Lebensräume** geteilt. Jeder Punkt gehört zu genau einem.
   Locken geht überall im Freien. Der Lebensraum am Zielpunkt bestimmt die Liste der Arten und ihre Chancen.
   Bubble Meadow: Wiese und Felder, Waldboden, Baumkronen, See und Ufer, Bach und Fälle, Fels und Höhe, Höhlen, Dorfrand.
2. **Spuren (wandernd).** Gleichzeitig **5 bis 8 je Ort**: raschelndes hohes Gras, aufsteigende Blasen, rieselnder Staub an einer Felswand, frische Fährten,
   ein Leuchten im Dickicht. Nur Bewegung und Partikel, **kein Tier ist zu sehen** (Regel „keine frei laufenden Fangtiere“ bleibt). Wer an einer Spur lockt,
   wartet halb so lang und bekommt **+20 % Glück**. Eine Spur verschwindet nach 3 Fängen oder 2 Minuten und taucht woanders wieder auf,
   bevorzugt in Deckung (hohes Gras, Schilf, Farn, Geröll). Das ist Jacobs Gras-Idee, aber ohne Zufallsbegegnung, die einen beim Gehen unterbricht:
   Man sieht es rascheln und entscheidet selbst.
3. **Besondere Plätze (fest).** Die bisherigen 6 Fangstellen je Ort, als Landmarken. Nur dort: das mythische Alien unter seiner Bedingung.
   Versteckte Plätze geben weiter +25 % Glück, eine Belohnung beim ersten Finden und einen Stempel. Tafeln stehen nur noch an den 4 sichtbaren Plätzen.

### Ablauf
- Knopf „Locken“ ist überall im Freien aktiv. Das Leckerli fliegt bis zu 30 Studs weit dorthin, wohin man schaut oder tippt. Dann wie bisher: warten, „Sanfter Strahl“, Karte.
- Das Tier zeigt sich erst beim Fang, an einer passenden Stelle neben dem Weg (Busch, Wasser, Felsspalt, Ast), nie auf dem Weg.
- Nicht möglich: in Gebäuden, auf der Landeplattform, in der Bahn. Der Knopf ist dort grau und sagt kurz, warum.
- **Frischer Ort:** Die ersten 3 Fänge in einem Lebensraum, in dem man 5 Minuten nicht gefangen hat, geben +10 % Glück. Belohnt das Umherziehen, bestraft nichts.
  Keine Erschöpfung von Orten, keine Strafe fürs Stehenbleiben. Die Glücksgrenze von +300 % gilt weiter für alles zusammen.

### Verteilung der Arten
- Je Lebensraum **4 bis 6 Arten**. Jede Art hat einen Heimat-Lebensraum mit hoher Chance und ein bis zwei Nachbarn mit kleiner Chance.
  Gewöhnliche gibt es in mehreren Lebensräumen, seltene nur in einem, legendäre nur in einem und nur unter einer Bedingung (Tageszeit, Wetter) oder an einer Spur.
- Die Seltenheitsstufen (60/25/10/4/0,9/0,1) gelten je Lebensraum. Fehlt eine Stufe im Lebensraum, fällt ihr Anteil an die nächsttiefere.
- Offen für später: mehr Arten je Ort (heute 10), damit 8 Lebensräume voller werden. Erst wenn die Arten im neuen Stil stehen.

### Scanner bekommt eine Aufgabe
- Beim Betreten eines Lebensraums kurz der Name am Rand. Der Scanner zeigt, was hier lebt: bekannte Arten als Bild, unbekannte als „???“.
- Höhere Scanner-Stufen zeigen die Chancen in Prozent und die Richtung zur nächsten Spur.
- Im Buch je Lebensraum eine Seite. Ein vollständiger Lebensraum gibt einen Stempel.

### Weltraum
Gleiches Prinzip: In jeder Zone kann man überall vom Schiff aus fangen, die Zone ist der Lebensraum. Die bisherigen Weltraum-Stellen werden besondere Plätze,
Spuren sind dort treibende Glimmerschwärme.

### Technik (Vertrag)
- Ein Lebensraum ist technisch eine Fangstelle mit Fläche statt Kreis (`kind = "habitat"`), damit `Luck.odds`, Regeln und Buch weiterlaufen.
  Pools stehen weiter nur an einer Stelle, bei der Art (`Aliens`).
- **Der Server bestimmt den Lebensraum selbst** aus Spielerposition und eigenem Strahl nach unten am Zielpunkt. Vom Client kommt nur die Richtung. Reichweite, Takt und Ort werden geprüft.
- Zuordnung: markierte Volumen in Studio (Tag `Habitat`, Attribute `HabitatId`, `Priority`), darunter als Rückfall Geländematerial und Höhe. Ein Prüfskript läuft
  die ganze Fläche im Raster ab: kein Punkt ohne Lebensraum, keiner in zweien.
- Spuren vergibt ein Server-Dienst über `CatchService.addRule` (Glück, Wartezeit). Der Client zeigt nur an.
- Fertig ist es erst, wenn im Playtest an mindestens 40 zufälligen Punkten je Ort gefangen wurde, jeder Lebensraum seine Liste liefert und die Verteilung über 10.000 Würfe je Lebensraum stimmt.
