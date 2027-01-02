# Lehren aus der Arbeit

Fehler im Ablauf, damit sie nicht wieder passieren. Neueste oben.

## 31.12.2026, Gelände und Modelle
- **Aus Kugeln und Zylindern wird kein gutes Modell.** Jacob: „die ganzen assets sind nicht gut“. Seitdem in Blender modellieren (`tools/model`), ohne Fenster,
  mit gemaltem Licht in den Vertexfarben. Ansehen ohne Upload: `python tools/model_preview.py show` (EditableMesh, nur im Bearbeitungsmodus, wird nicht gespeichert).
- **Ein `EditableMesh` dreht sich um seine Mitte.** Punkte vorher um die Mitte verschieben, sonst schwebt das Modell.
- **Gelände lädt fein nur um die echte Kamera.** Vor `screen_capture` die Studio-Kamera hinstellen und einige Sekunden warten (`tools/lab.py`).
- **Das Testfeld nie mitspeichern.** Vor `save_place`: `python tools/lab.py clear` und `python tools/model_preview.py clear`.

## 31.12.2026, Etappe 2
- **Vorschläge des Prüfers sind nicht getestet.** Von zwölf übernommenen machten zwei etwas Neues schlechter (Blumen zeigten die Kante, eine Kerbe im
  Trittstein). Nach jeder Änderung dieselben Bilder noch einmal ansehen.
- **Testausgaben nie auf Fehler filtern.** Fehlende Fehlerzeilen beweisen nicht, dass die Schritte gelaufen sind. Immer das ganze Protokoll behalten.
- **Eine Messung sagt nur etwas über das, was sie gemessen hat.** Die Schwebeprüfung übersprang still 50 Teile ohne Boden darunter. Zahl der
  übersprungenen Teile immer mit ausgeben, und nach jeder Korrektur neu messen.
- **Aneinandergesetzte Platten nicht leicht versetzt stapeln.** Die Stufe wirft Schatten und wird als Linie sichtbar. Gleiche Farbe darf gleich hoch liegen.
- **Testobjekte sofort nach dem Bild löschen.** Vier Probeplatten standen noch in den Prüfbildern und kosteten den Kritiker einen Ausschlussgrund.
- **`haze` über 0 malt einen grauen Balken über einen eigenen Himmel.** Horizontfarben gehören ins Himmelsbild, `haze` und `glare` bleiben 0.
- **`UITextSizeConstraint` zählt echte Pixel nach `UIScale`.** Text mit Grenze bleibt am großen Bildschirm klein, die Grenze muss mitwachsen.
  Nur Titel und Beschriftungen anfassen, nicht die Symbole daneben, sonst schrumpft das X zum Schließen.
- **`screen_capture` zeigt keine `BillboardGui` mit `AlwaysOnTop`** und keine Roblox-eigenen Hinweise. Dafür das Studio-Fenster im Hintergrund
  aufnehmen (`app_screenshot`), dort ist alles zu sehen, auch die Handy-Ansicht.
- **Skriptanalyse selbst lesen:** Bildschirm übernehmen, Fenster → Script → Skriptanalyse, Trennlinie hochziehen, blättern, wieder schließen.
  Dauert zwei Minuten. Danach Bildschirm sofort freigeben.
- **`ProximityPrompt`s an einem Platz überdecken sich.** Eigene Darstellung (`Style = Custom`, `UI/PromptView`) mit einer gemeinsamen Liste.
- **Zusammengehörige Tests in einem Aufruf starten.** `newplayer2` allein bekommt ein neues Testprofil und scheitert dann zu Recht.
- **Lange Uploads in kleine Portionen teilen.** Ein Zeitlimit brach mitten in einem Bild ab, danach war unklar, ob es schon oben ist.
- **Selbst gemalte Bilder brauchen im laufenden Spiel eine Erlaubnis.** `EditableImage` geht im Bearbeitungsmodus sofort, im Playtest und im
  veröffentlichten Spiel erst mit „Enable Mesh / Image APIs“. Vorher im Playtest prüfen, nicht nur in der Vorschau. Inhalte aus
  `CreateDataModelContentAsync` werden nicht mit dem Place gespeichert.
- **Ein Himmel, der aus der Blickrichtung berechnet wird, hat keine Nähte.** Lage der Würfelseiten: Front = -Z, Left = +X, Back = +Z, Right = -X,
  oben: Bildoberkante zeigt nach +X, linker Rand nach +Z. Roblox dunkelt den Himmel nachts ab, darum unter gemaltem Nachthimmel `ClockTime 15`.
- **Der Materialgenerator war heute kaputt** (`MaterialGenTool:232`, auch bei der einfachsten Anfrage). Nicht wiederholen, anderen Weg nehmen.
- **Ein dauerhafter Upload braucht Jacobs eigene Worte zu genau diesem Schritt.** Ein Brief des Kopfes, der ihn zitiert, reicht nicht.
- **Vereinigte Formen (`GeometryService`) sparen Teile und machen runde Kanten:** ein Baum ist ein Teil statt vier. Kugeln darin kosten je rund 400 Dreiecke,
  Zylinder deutlich weniger. Eine fertige Vereinigung lässt sich ungleichmäßig strecken.
- **Erst das Tonmodell, dann Farbe.** Einfarbig sieht man sofort, was kantig, dünn oder leer ist (`tools/asset_sheet.py`).
- **Kritiker brauchen Bilder UND Quelltext.** Dann nennen sie Datei, Zeile und Zahl, und die Liste lässt sich direkt abarbeiten.
- **Auto-Fang des echten Clients stört Server-Tests.** Vor jedem Test einen offenen Fang abwarten.
- **Ein `ProximityPrompt` reagiert erst, wenn er sichtbar ist.** Im Test nach dem Hinlaufen gut eine Sekunde warten.
- **Die gezeichnete Bodenoberfläche liegt immer 2 Studs über der geschriebenen Füllhöhe.** `Terrain.Decoration` aus, sonst verdeckt hohes Gras die Ringe.
- **Boden je Ort in eigenen Slots** (`Terrain:SetMaterialSlot`), sonst färbt ein Ort den anderen um.
- **Es gibt hier keinen Luau-Prüfer.** Skripte von Helfern sofort in Studio laufen lassen, bevor darauf aufgebaut wird.
- **Töne aus dem Store sind oft Kopien.** Nur Roblox-eigene oder klar freie nehmen, IDs in `docs/assets.md`.

- **Studio kennt kein simuliertes Gamepad.** Pad-Tasten kommen als Tastatur an, `PreferredInput` bleibt Tastatur. Den Fokus mit Pfeiltasten und
  Enter prüfen, den Rest braucht ein echtes Pad.
- **`TextSize` endet bei 100.** Große Symbole als Bild zeichnen, nicht als Zeichen.
- **Ein FAIL kann ein falscher Test sein.** Zweimal war das Spiel richtig und die Erwartung falsch (Name des Fensters, Banner beim eigenen Fang).
  Erst nachsehen, was das Konzept sagt.
- **Zufällige Wartezeiten nicht mitmessen.** Der Schnellfang wirkte kaum schneller, weil das zufällige Locken in der Zeit steckte.
- **Skripte mit `| head` abschneiden bricht sie mitten im Playtest ab.** Ausgabe in eine Datei schreiben und dann lesen.
- **Emojis neben gemalten Symbolen fallen jedem Prüfer sofort auf.** Entweder alle malen oder keines.

## 31.12.2026, Etappe 1
- **`execute_luau` hat eigene Modul-Kopien.** Im Playtest nie `NetPort` oder `DataPort` damit laden, das legt Remotes doppelt an.
  Besser ein kurzes Probe-Skript einspielen und danach wieder entfernen.
- **Pivot ist nicht Position.** `AlienBuilder.animate` bewegt Teile mit `BulkMoveTo`, `GetPivot` bleibt stehen. Bewegung an den Teilen messen.
- **Prüfer streuen.** Trotz Verbesserungen fiel die Note von 8,5 auf 8,4 und 8,3, weil jeder Prüfer anders streng ist. Eine einzelne Note von 8,5 ist kein Beweis, die Liste der Mängel zählt mehr.
- **`Data.Sync` kann vor der Antwort auf `Data.Request` ankommen.** Der Client muss frühe Werte zurückhalten und danach anwenden (`State` tut das).
- **Zeilenenden:** Ältere Dateien haben CRLF, neue LF. Skripte, die Text ersetzen, müssen beides können.
- **Schutzsperren gelten.** Der Ordnerdialog für Uploads ist für Claude gesperrt. Nicht umgehen, Jacob klickt selbst.
- **Zwei Leute, ein Vertrag:** `Types`, `Net` und `Main` wurden parallel in Cloud und PC geändert und gaben Merge-Konflikte. Vertragsdateien ändert immer nur einer.

## 31.12.2026, Etappe 4.2 (Leben)
- **Nie einen Graubau ohne Leben als Vorschau zeigen.** Jacob sah „leblos“, nicht „noch nicht fertig“. Erst Leben, dann Feinschliff.
- **Lebendigkeit messen statt behaupten.** Raster abgehen, zählen, was man wirklich sieht (Sichtstrahl), und die Punkte unter der Regel nennen.
- **Spielzeug am Hang steckt schnell im Boden.** Nach dem Setzen per Strahl prüfen, ob das Gelände darüber liegt. BM-01 war 3 Studs verschüttet.
- **Eine Zone, die immer scheitert, darf die anderen nicht blockieren.** Nach einem Fehlversuch Pause für diese Zone, dann die nächste.
- **Neon in hellen Farben brennt bei Tag zu Weiß aus.** Die Splitter waren nur noch weiße Klötze. Kräftige Farbe auf glattem Material nehmen.
- **Ausweich-Test:** Teleportpunkte müssen über dem Gelände liegen, sonst stirbt die Figur und der Test bricht ab.
- **Bilder von Figuren:** Kamera auf die Seite des Spielers stellen, sonst verdeckt der Avatar das Motiv.
- **Doppelte Arbeit vermeiden:** Vor parallelen Entwürfen festlegen, wer Falter, Fische und Glühwürmchen macht. Diesmal gab es sie zweimal.

## 01.01.2027, Stilprobe
- **Drehung nur an einer Stelle.** Der Export dreht die Modelle schon nach vorn. Ein zweites Drehen im Modellskript riss die Tiere auseinander.
- **Partikel mit gleicher Rate feuern im Takt** und geben Streifen im Wasserfall. Raten ungleich wählen.
- **Das Material Rock wirkt auf eigenen Felsen fleckig**, Sandstone oder Slate mit Farbton sieht besser aus.
- **Dinge am Hang auf den tiefsten Punkt unter ihrer Fläche setzen**, sonst schweben sie auf einer Seite.
- **Kleine Steine rund um einen großen sehen aus wie Schildkröten.** Immer nur auf einer Seite auslaufen lassen.
- **Schaum am Ufer schmal und gerundet**, breite Bänder mit wenig Punkten werden zu Scherben.
- **`rm` mit Variable und Stern (`$F/*/*`) stoppt die Schutzsperre**, und zwar den ganzen Befehl. Für neue Bilder neue Ordner nehmen.

## 01.01.2027, Flugtest
- **Patches im Repo bekommen auf Windows CRLF** und passen dann nicht. Mit `git show HEAD:DATEI > patch` holen und `git apply --3way` nehmen.
- **`close_place` gibt dem Studio-Fenster eine neue Kennung.** Danach `list_roblox_studios` neu lesen.
- **Marken nach `SiteId` suchen, nie das erste Ergebnis von `GetTagged` nehmen.** Der Testflug steuerte sonst auf das falsche Tor.
- **Im Tastentest lenkt die ruhende Maus mit.** Wer W hält, dreht sich, solange der Zeiger nicht in der Mitte steht.

## 01.01.2027, neues Gelände
- **Studio kürzt lange Antworten.** Große Messungen in Attribute legen und in Stücken holen (`long_answer` in `tools/highland.py`).
- **Das erste Bild nach einem Kamerasprung zeigt graues, ungeladenes Gelände.** Zweimal aufnehmen, das zweite behalten.
- **Ferne Berge als Höhenfeld sehen aus wie Stoffbahnen.** Als Dichtegitter mit Gesteinsschichten und harten Kanten bauen.
- **Wasser in einem Kasten füllt auch die Wand darunter.** Jedem Becken eine größte Tiefe geben.
- **Hilfsskripte gehören in den Arbeitsordner der Sitzung**, nicht neben das Repo. Aufräumen mit `rm ../…` stoppt die Schutzsperre den ganzen Befehl.

## 01.01.2027, erstes Viertel
- **Eingebaute Materialien ignorieren die Bildlage (UV) eines Modells.** Holz braucht deshalb eine eigene Maserung als Textur, sonst läuft sie quer.
- **Hochgeladene Modelle mit Knochen kommen ohne Knochen-Objekte an.** Der eigene Code legt sie an (`tools/beasts.py stock`).
- **Vorschau-Modelle überleben das Speichern nicht.** Erst anschauen, dann hochladen, dann speichern.
- **Modelle mit wiederholter Form nicht pro Stelle neu hochladen**, dieselbe ID mehrmals aufstellen.
- **Eine Luau-Zeile darf nicht mit „(“ beginnen**, sie wird sonst an die Zeile davor gehängt.
- **Ein abgebrochenes Bauskript lässt eine Kopie von `StarPalsWorld` liegen.** Vor dem Speichern nachsehen.
- **Lange Tests in eine Datei schreiben, nicht nur zählen.** Sonst fehlt der Name des Fehlers.
- **Die Grafikstufe lässt sich nicht per Skript setzen.** Für Messungen gibt es das Attribut `TestDetail`.

## 01.01.2027, Viertel 2 bis 5
- **Erst speichern, was getestet ist, dann weiterbauen:** Nach 83 von 83 sofort gespeichert und erst danach neue Szenen eingespielt. So passt jede Version zu einem Testlauf.
- **Bewuchs verstellt Wege:** Jede Höhlenöffnung, jeder Halt, jede Bewohnerroute und jeder Landepunkt gehört in die Ruheliste (`quiet`), sonst wächst beim nächsten
  Lauf ein Fels hinein. Nach jeder Änderung der Liste würfelt der Bewuchs neu: Wege danach noch einmal ablaufen.
- **Leichtere Kulissen vor dem Hochladen im echten Licht ansehen:** Die Berge mit 2.600 statt 7.000 Dreiecken sahen in Blender gleich aus, in Roblox eckig. Alte Fassung zurückgeholt,
  die alten IDs standen noch in der Git-Geschichte.
- **Spart am meisten:** erst Fernfassungen der großen Bauten, dann kleine Dinge in der Ferne ausblenden. Zusammen 873.000 auf 596.000 Dreiecke.
- **Ein Skriptfehler macht Messungen schön:** Die Wildtiere fielen ganz aus, dadurch sahen die Dreiecke gut aus. Jetzt meldet jeder Testlauf eigene Skriptfehler als FAIL.
  Nach jeder Zahl, die plötzlich besser ist, zuerst die Konsole lesen.
- **Ein Rettungsweg versteckt Fehler:** Der Flugtest war 13 von 13, obwohl jede Landung erst durch die Notrettung nach 28 s endete. Zeiten mitprüfen, nicht nur das Ergebnis.
- **Roblox zeichnet Gelände bis zu 5 Studs außerhalb der festen Fläche.** Wandverkleidungen brauchen dahinter Luft (`grow` in den Höhlen).
- **Glas neben einer Lampe leuchtet wie Lava.** Harz und Bernstein als glatten Kunststoff mit dunkler Farbe bauen.
- **Der Himmel, `SunRays` und Materialersatz gelten für den ganzen Place**, auch im All. Nach jeder Änderung dort auch den Weltraum ansehen.

## Messen (01.01.2027)
- Eine Messung ist keine Messung: die Lebendigkeit schwankt zwischen zwei gleichen Läufen um mehrere Punkte. Vor und nach einer Änderung direkt hintereinander messen, gleiche Punkte, gleiche Bildrate, und beide Zahlen nennen.
- Messregel und Spiel nie in einem Schritt ändern, sonst weiß man nicht, was die Zahl bewegt hat.
- Nach Änderungen an `src` zuerst `tools/sync.py`, dann erst Flug- und Spieltest. Vorschau-Modelle ohne ID sind im Playtest graue Kästen.
- Testausgaben ganz in eine Datei schreiben und dann filtern, `tail` hat schon Ergebnisse abgeschnitten.
- Wirkt Wasser grau, zuerst Spiegelung und Wellen prüfen, nicht den Grund.
- **„Kein Fehler“ ist nicht „bestanden“.** Zwei Testteile liefen ohne Rundennamen und prüften gar nichts, der Lauf sah grün aus. Der Starter meldet so etwas jetzt als FAIL. Immer zählen, ob so viele Ergebnisse da sind wie erwartet.
- **Eine ganze Fahrt testen, nicht nur das Einsteigen.** Die Bahn hielt und nahm Leute mit, warf sie aber an der dritten Station ab: Bewuchs und Gelände standen auf der Strecke.
- **Zwei Spieler finden andere Fehler.** Beide saßen auf demselben Platz. `tools/two_players.py` startet sie ohne Klick.
- **Nach dem Gerätetest Studio zurückstellen** (Gerät, Ausrichtung, Grafikstufe vorher aufschreiben).
- **Aufräumbefehle dürfen nur entfernen, was sie selbst angelegt haben.** `model_preview.py clear` löschte den ganzen Vorrat `StarPalsModels` samt der hochgeladenen Modelle, der nächste Bau ergab 0 Teile. Jetzt fallen nur Modelle ohne ID weg. Ein Bau mit 0 Teilen ist immer ein Fehler, nie ein Ergebnis.
- **Sperrkreise brauchen eine Höhe.** Der große Pilz auf dem Gipfel hielt auch die ganze Wand darunter frei, deshalb blieb sie kahl. `Growth.patch` misst den Abstand im Raum.
- **Weißer Planet trotz bestandener Prüfungen (1.1.2027):** Studio merkt sich im Bearbeiten-Modus jedes einmal geladene Modul. Nach dem Hochladen las der Weltbau noch die alte Bilderliste ohne IDs; alle 16 Prüfungen waren grün, der Planet aber weiß. Regel: Listen, die sich gerade geändert haben, im Weltbau über eine frische Kopie laden (`require(modul:Clone())`), fehlende Bilder laut melden, und nach jedem Test auch die Bilder ansehen.
- **Frisch hochgeladene Bilder (1.1.2027):** Roblox braucht einige Minuten, bis ein neues Bild geliefert wird. Wer es vorher anzeigt, bekommt in dieser Studio-Sitzung dauerhaft Weiß, auch wenn das Bild längst da ist (die Adresse ist als Fehlschlag gemerkt, `PreloadAsync` meldet weiter Failure). Prüfen mit `AssetService:CreateEditableImageAsync`; ansehen nach dem neuen Öffnen des Place. Im Spiel zeigt `SpaceSceneController` bis dahin eine Grundfarbe statt Weiß.

## Platzieren und Schilder (01.01.2027, nachmittags)
- **Schilder von hinten ansehen.** Die Wegweiser trugen Symbol und Text auf beiden Seiten, linksbündig und auf einem schiefen Brett; gefunden hat es Jacob, nicht die Prüfung. Ursache war eigener Schriftcode neben `Kit.sign`. Jetzt gibt es eine Funktion, und `tools/all_round.py` zeigt jedes Modell von sechs Seiten.
- **`highland.py build` räumt den Ort ganz ab.** Danach immer Bewuchs, Ufer und Code neu einspielen, sonst fehlt die halbe Wiese.
- **Breitere Wege ändern das Gelände.** Häuser, Schilder und Bahnpunkte daneben danach neu prüfen und setzen.
- **Brückenköpfe nicht vergrößern, sondern passend neu bauen.** Der vergrößerte stand im Hauptweg und in der Bahnstrecke.
- **Jeden Sitz der Bahn testen**, nicht nur den ersten.
- **`upload_models.py` nimmt Namen von Teilen** (`signpost_metal`), nicht von Modellen.
- **Warten auf ein Bild über `SurfaceAppearance.ColorMap` geht im Spiel nicht** (Lesen ist gesperrt und bricht die Schleife ab). Die Instanz selbst an `PreloadAsync` geben.

## Rundum-Prüfung, Roboter, Fanggründe (01.01.2027, nachmittags)
- **Jedes Modell von allen Seiten, und zwar vor dem Hochladen.** Zwei frische Prüfer sahen alle 241 Modelle von sechs Seiten (`tools/all_round.py`): 8 mit klaren Fehlern (offene Enden, Pfeile
  auf der Rückseite, lose Teile, Fernbäume in anderer Farbe), 43 mit Schwächen. Fast alle Fehler lagen hinten oder unten, also dort, wo beim Bauen niemand hinsah.
- **Prüfbilder zuerst selbst prüfen.** Die ersten Bögen waren zu dunkel, zu klein oder leer (Modell noch nicht geladen). Kamera auf die Sonnenseite, höchstens drei Modelle je Bild, das erste Bild wegwerfen.
- **Überlappt Gebautes mit Gewachsenem, muss das Gewachsene weg.** `placement.py` nannte bisher immer das kleinere Teil als schuldig, deshalb blieb ein Zufallsfels im Steg stehen.
- **Wanderer messen, nicht ansehen:** `tools/robots.py` folgt jedem Roboter über eine Runde und nennt Abstand der Füße zum Boden und alles, wodurch er läuft. So fielen die Brückengeländer auf.
- **Flächen aus dem Gelände wachsen lassen statt von Hand zu zeichnen** (`tools/grounds.py`): Regel, Karte, Bewuchs und Prüfung lesen dieselbe Datei `world/MeadowGrounds.luau`.

## Fanggründe im Spiel (01.01.2027, abends)
- **Nicht nur den Boden suchen, sondern offenen Boden.** Spuren und Tiere kamen von oben auf das Erste, was dort stand, also auch auf Kronen und Dächer. `Shared/Footing` sucht jetzt für Server und
  Spieler dieselbe offene Stelle, `tools/check_feet.luau` probiert alle 3 Studs einen Wurf aus.
- **Zwei Messungen derselben Zahl vergleichen, bevor man sie nennt.** `tools/grounds.py` sagte 35,6 % Land, die Prüfung im Place 30,0 %. Es gilt die Messung im Place, darum kamen sechs Gründe dazu.
- **Reparierte Modelldateien auf ihr Material prüfen.** Zwei Felsen hatten das Feld `info.material` verloren und standen beige und glatt da.
- **Pflanzen im Wasser brauchen die gemessene Tiefe.** In der Reed Bay wuchs fast nichts, weil die Bucht tiefer ist als das höchste Schilf.
- **Pflanzen nie über den Weg neigen:** `tools/check_cover.luau` misst jeden Horst gegen alle Wege.
- **`highland.py clear` ist kein Aufräumen mehr.** Der Befehl stammt aus der Zeit, als die Wiese nur eine Probebühne war. Kurz vor dem Speichern hat er den ganzen Ort und alle 805 Modelle aus dem offenen
  Place genommen. Gemerkt hat es die Prüfung vor dem Speichern, gespeichert war nichts, der Neubau dauerte 4 Minuten. Der Befehl bricht jetzt ab, solange nicht `--everything` dabeisteht.
  Warum er lief: Die Hilfe sagte „immer vor save_place“, und ich habe der Hilfe geglaubt statt nachzusehen, was er löscht. Die Zeile ist geändert.
  **Regel: kein Löschen ganzer Ordner im Place ohne vorherige Sicherung (gespeicherte Version oder Neubau aus dem Repo nachweislich möglich) und ohne Zählung vorher und nachher** (`state`-Abfrage: Zahl der Nachfahren je Ordner).
- **Bei `git add` nur nennen, was hineinsoll.** `git add tools` nahm vier alte Entwürfe mit, die nur lokal liegen sollten. Sie sind wieder draußen und stehen jetzt in `.git/info/exclude`.
- **Nach jedem Neubau die Prüfungen wiederholen.** Ein Ergebnis gilt nur für den Bau, auf dem es gemessen wurde.
- **Gedrehtes im Spiel ansehen, nicht nur den Wert lesen.** Der Pfeil am grauen Knopf hatte den richtigen Winkel und stand trotzdem gerade: Was eine `UIListLayout` anordnet, dreht Roblox nicht.
  Lösung `Kit.turningArrow`: Der Platz steht in der Liste, der Pfeil liegt darin.
- **Was ein Spieler in der Hand hält, in Bewegung prüfen.** Die Lampe war im Stehen und beim Fang richtig, beim Laufen schlug der Arm unnatürlich aus. Jacob hat es gesehen, nicht ich.
  Prüfschritt: `tools/catch_shots.py … --walk` (stehen, gehen, rennen, springen), vor jeder Meldung „liegt gut in der Hand“.
- **Nach dem Hochladen das hochgeladene Modell ansehen, nicht nur die Vorschau.** `upload_models.py` hat Modelle ohne „_skin“ im Namen neu aufgebaut und dabei Texturlage und Knochen verloren.
  Drei Modelle mussten doppelt hochgeladen werden. `heroes.py` gibt jetzt `--ready` mit.
- **Vorschau-Modelle (ohne ID) gibt es im Playtest nicht.** Die Lampe war dort ein weißer Kasten. Bewegung und Haltung trotzdem erst mit der Vorschau in Edit prüfen, dann hochladen.
- **Langes Bestücken nicht in `head` leiten:** `head` beendet das Programm nach den ersten Zeilen, der Rest fehlt im Place.

## Heldenstücke einbauen (01.01.2027, nachts)
- **Einen Fehler überall suchen, nicht nur an der gemeldeten Stelle.** Der zweite Pfeil stand noch in der Anzeige der Spuren, nachdem der erste repariert war.
- **Neue Modelle blitzten weiß auf,** solange Roblox die Textur lädt. `PreloadAsync` am Start verhindert es nicht. Unter jeder Textur liegt jetzt die Durchschnittsfarbe des Bildes (`heroes.py`, Feld `color`).
- **Was getragen wird, auch von genau hinten ansehen.** Der Scanner war schräg gut sichtbar und von hinten ganz vom Körper verdeckt.
- **Loses darf nur vom Körper weg schwingen.** Seilenden und Becher am Sack liegen auf dem Stoff an. Erst den Spielraum messen (`hero_pack.py --check`), dann Ruhelage und Ausschlag setzen.
- **Den zusammengelegten Zustand zuerst prüfen.** Der Schirm von Scanner 4 war offen stark und beim Tragen ein Windrad, und beim Tragen sieht man ihn am längsten.
- **Umriss auf Lücken prüfen:** Ein sichtbarer Spalt im Hals lässt den Kopf schweben. Achsen durchgehend bauen.
- **Gespiegelte Haut braucht eine gespiegelte Form,** und Glieder vor dem Backen der Schatten auseinanderziehen, sonst liegen Schatten an falschen Stellen.
- **Ein Teil, das seine Größe ändert, braucht eine eigene geschlossene Haut** (Kehlsack von Blibbo), sonst reißt der Rand.
- **Studio zeichnet manchmal kein 3D mehr** (nach langer Auslastung der Grafik). Place schließen und öffnen, notfalls zweimal. Nicht am Modell suchen.
- **Ein Schiff landete auf der unsichtbaren Kiste des Standes** (nur manchmal, ein Wettlauf zwischen Landung und Client). Was nur Fußgänger aufhalten soll, gehört in die Kollisionsgruppe der Schiffe. Nach der Landung
  die Lage des Servers übernehmen, nicht die zuletzt selbst gerechnete.
- **Köder liegen im hohen Gras.** Was der Spieler sehen soll, braucht Platz: Das Gras legt sich beim Aufprall etwas zur Seite.
- **Im Flug überschreibt die Flugkamera jede Testkamera.** Für Bilder von außen zuerst `UnbindFromRenderStep("StarPalsFlightCamera")`.
- **Flügel und Rad ragten durch Felsen,** weil nur die Kiste des Rumpfs fest war. Was über den Rumpf hinausragt, bekommt eigene unsichtbare Stoßteile (`BUMPERS` in `tools/rocket_stock.py`), dann gegen Felsen, Bäume und Weltrand fliegen.
- **Falsches Schiff auf dem Foto:** Auf dem Platz stand noch das gelandete Schiff des vorigen Testlaufs. Nach einem Kauf räumt der Server das alte Schiff jetzt weg. Für Blattfotos immer mit frischem Spielstand beginnen.
- **Ob etwas die Sicht stört, nur mit der echten Spielkamera beurteilen** (`catch_shots.py … --beamer 5 --full`), nicht mit einer Testkamera direkt an der Schulter.
- **41 von 48 Rundgangsbildern waren leer,** weil Studio mitten im Lauf aufhörte, 3D zu zeichnen. `tour.py` bricht jetzt beim ersten leeren Bild ab, und Kritiker bekommen Bilder aus dem laufenden Spiel (`--play`).
- **Gamepad-Knöpfe lassen sich in Studio nicht drücken.** `pad_keys.py` löst die Aktionen aus, an denen der Knopf hängt. Hardware, Sticks und Hinweise auf dem Bildschirm bleiben ungeprüft.
- **Nach jedem Menütest die Konsole lesen.** Das Alien-Buch warf einen Fehler (geheime Orte haben keine Karten), obwohl alle 17 Prüfungen grün waren.
- **Türkises Gelände:** `ReadVoxels`/`WriteVoxels` kennt unsere eigenen Bodenarten nicht und macht daraus nacktes Gras. Gelände nur mit `ReadVoxelChannels`/`WriteVoxelChannels` ändern (Bodenarten: `world/Look.luau`).
- **Ein Steg stand unter Wasser,** weil seine Höhe aus dem Plan kam und niemand den Wasserspiegel maß. Jede begehbare Fläche am Wasser gegen den Wasserspiegel messen, nicht gegen den Grund.
- **Neue, breitere Modelle am alten Platz** (Katapulte) hingen über die Inselkante. Nach jedem Tausch den Rand des neuen Modells rundum gegen den Boden messen.

## Nach Jacobs Runde auf Version 381 (02.01.2027)
- **Vier Funde in zehn Minuten, die keine Prüfung gemeldet hat:** Seilrutsche ohne Geländer, Ende im Rahmen, Katapult im Steg, Rutsche hinter Zaun und Fels und nicht benutzbar. Ursachen: `overlaps()` nahm Katapulte am Steg aus,
  niemand maß freie Zugänge, und der Test löste Fahrten aus, statt hinzulaufen. Jetzt: `placement.py fit` vor dem Setzen, „door blocked“ in `check`, echte Läufe.
- **Grün heißt nur: Das Gemessene stimmt.** Nach jeder Etappe zehn Minuten wie ein Spieler alles benutzen, was man sieht.
- **Schräge Stufe vor der Rutsche warf jeden zurück:** Jede Schräge einer Rutsche löst die Fahrt aus, auch die Trittstufe am Einstieg. Stufen an Rutschen immer waagrecht, und im Test vom Weg aus hinlaufen, nicht auf das Podest setzen.
- **Handarbeit am Gelände gehört in `world/patches/meadow_terrain.json`:** `tools/terrain_patch.py save NAME` direkt nach der Änderung. `highland.py build` schreibt sie am Ende selbst zurück.
- **Gelände schreiben:** nur die drei Kanäle zurückgeben (nicht `Size`), sichtbare Fläche liegt 2 Studs über der geschriebenen Füllung, Strahlen treffen das neue Gelände erst im nächsten Aufruf.
- **Im Bearbeiten-Modus zeigt Studio Höhleneingänge manchmal als geschlossene Wand** (grobe Fernfassung). Eingänge nur im laufenden Spiel beurteilen. Bilder für den Kopf erst nach der letzten Änderung machen, sonst zeigen sie behobene Fehler.
- **Warnung „re-entrancy“ ist eine Schleife, kein Schönheitsfehler** (02.01.2027): Ein Textfeld mit `AutomaticSize` und ein Bild darin haben sich gegenseitig vergrößert. Erst das Feld finden (Zähler als Attribut, `GetFullName`), dann mit Toleranz schreiben (`Kit.inlineArt`).
- **Testskript ohne `return` meldet still `nil`** (02.01.2027): `flight_test.py` hängt die Ergebniszeilen jetzt selbst an. Keine Ergebniszeilen heißt nicht bestanden.
- **Im Test nie ein Modul der Spielskripte mit `require` laden**, das ist eine zweite Kopie ohne Wirkung. Über `DevClient:Invoke("call", …)` gehen.
- **Löcher im Gelände auf Bildern im Bearbeiten-Modus** (02.01.2027): Studio baut nahes Gelände nur dort, wo seine eigene Kamera steht. Erst die Kamera hinsetzen, 6 Sekunden warten, dann aufnehmen (`sample.py shots`).
- **Flache Sandplatten** nur auf ebene oder gleichmäßig geneigte Stellen setzen (`even` in `sample.py`), sonst stehen ihre Ecken ab.
- **Felswand-Modelle vor den Hang stellen, nicht hinein** (02.01.2027): halb versunken blieben vom Basalt nur die hellen Köpfe übrig. Erst den Fuß des Hangs im Relief suchen, Modell davor, Gelände steigt dahinter an. Runde Füße (Felsnadeln) 3 Studs tief in einen kleinen Kegel des Geländes setzen.
- **Shell führt Text aus (02.01.2027):** Ein Python-Stück ging mit `<<E` ohne Anführungszeichen an bash, der Markdown-Text darin enthielt Backticks. Bash hat sie als Befehle ausgeführt (alle scheiterten, kein Schaden, aber die Stellen fehlten im Text). Heredocs immer mit `<<'E'`, Pfade als Argument übergeben.
- **Ferne Modelle als Schachbrett-Kisten (02.01.2027):** in der Welt standen Vorschauteile ohne ID, gesetzt vor dem Hochladen. Nach jedem Hochladen alles neu setzen, und vor dem Speichern `pre.luau` (Teile ohne ID zählen).
- **Testfigur fällt durch den Boden (02.01.2027):** Der Drehpunkt (`GetPivot`) einer kopierten Fangzone lag am Boden, die Mitte sechs Studs höher. Der Test maß vom Drehpunkt und setzte die Figur unter den Boden. Regel: Stellen im Test immer mit `Position` messen oder nach oben zugeben, und erst die Höhe der Figur ausgeben, bevor am Ort gesucht wird. Ein abgebrochener Testlauf (`timeout`) lässt den Spieltest in Studio laufen: danach immer `list_roblox_studios` ansehen und den eigenen Lauf beenden.
- **Zahl nach der letzten Änderung neu messen (02.01.2027):** Die Fläche der Fanggründe stand mit 33 % im Bericht, gemessen vor den letzten Änderungen. Danach waren es 30 %. Zahlen für Bericht und STAND immer aus dem letzten Lauf nehmen.
- **Höhlen von innen im laufenden Spiel ansehen (02.01.2027):** Die Summende Halle war am Tag stockdunkel, auf den Bildern von außen fiel das nicht auf. Jede Höhle braucht eigenes Licht, das Tag und Nacht brennt (`lit=True`).
- **Versteckte Teile mit Schrift (02.01.2027):** `HiddenMark` blendete das Schild aus, die Schrift darauf blieb in der Luft stehen. Ausgeblendete Teile nehmen ihre `SurfaceGui` jetzt mit. Versteckte Plätze auch unentdeckt ansehen.
- **Probe ohne Zielbild beurteilt (02.01.2027):** Die erste Probe von Crystal Hollow habe ich für bestanden gehalten, der Kopf nicht. Vor jeder Meldung das eigene Bild neben das Zielbild legen und die Unterschiede aufschreiben.
- **Bilder ohne Hochladen (02.01.2027):** `Sky` und `SurfaceAppearance` zeigen in Edit kein `EditableImage`. Für den Himmel helfen sechs Bildtafeln in 310 Studs, für Modelle `MeshPart.TextureContent`.
- **Alte Kästen in Studio (02.01.2027):** Beim ersten Ablaufen von Crystal Hollow waren sieben Strecken versperrt, eine Testfigur fiel aus der Welt. Studio kannte die Kästen der neuen Modelle nicht, und Modelle ohne Endung (`gh_cap_a`, `gh_lumen`) waren ein voller Klotz. `layout.py place` schickt die Liste (`ModelFacts`) jetzt immer selbst mit. Wege ablaufen, **bevor** Bilder gemacht werden.
- **Fernfassung überschreibt das Original (02.01.2027):** In der Modelldatei steht der Name noch einmal innen. Beim Umbenennen einer Datei auch `name` ändern, sonst ersetzt die leichte Fassung im Vorrat die volle.
