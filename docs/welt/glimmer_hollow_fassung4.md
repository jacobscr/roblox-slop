# Crystal Hollow, Fassung 4 (`glimmer_hollow`)

Plan des Kopfes, 02.01.2027. **Gültig.** Ersetzt Größe, Aufteilung und Ton der Fassung 3 (`glimmer_hollow_fassung3.md`, nur noch Ideensammlung). Gebaut wird auf dem Weg der Pink Dunes (`REZEPTE.md`, „Ganzer neuer Ort“, `tools/dunes4/`).
Jacob, 02.01.2027, 16:10: „fang ruhig schon an weil die system können wir ja danach auch ändern“. Früher gewählt: Karte „B: dunkler Schiefer“.

## 0. Rahmen
- **420 × 420 Studs, vier Viertel, Dichte wie Bubble Meadow.** Kleiner heißt weniger Dinge. Höhenunterschied mindestens 150.
- Zugang: Rakete Stufe 2 mit Hull Plating. Ort bleibt zu (`open = false`), bis der Spieltest besteht.
- Vorbild fürs Bild: `docs/bilder/orte/glimmer_hollow.jpg`. Koordinaten sind Startwerte, das Relief entscheidet.

## 1. Leitbild
**Eine Riesendruse, die vor langer Zeit aufgebrochen ist.** Außen stumpfer dunkler Schiefer, innen wächst Kristall. Die Wiese ist grün und üppig, die Dünen sind hell und weit, hier ist es dunkel, steil und still, und **fast alles Licht kommt aus dem Boden**.

1. **Entstehung sieht man am Fels:** Schiefer liegt in schrägen Platten, alle fallen nach Nordosten. Kristall wächst nur aus Spalten und Bruchflächen, nie aus flachem Boden. Große Kristalle stehen zu einer gemeinsamen Mitte geneigt.
2. **Drei Lichter, mehr nicht:** Cyan (Kristall und Wasser), Violett (alte Kristalle am Rand), warmes Laternenlicht dort, wo jemand arbeitet. Warm heißt immer: hier ist etwas für dich. Kein Rosa, kein Regenbogen.
3. **Kristall ist kein Neonstab:** trüber Kern, klare Kanten, Risse, abgebrochene Spitzen, Schiefer am Fuß. Leuchten als weicher Verlauf von unten, höchstens 15 % der Fläche hell.
4. **Man muss immer sehen, wohin man geht.** Wege aus hellem Schieferbruch, Rand durch niedrige Kristalle oder Laternen alle 25 bis 35 Studs. Boden nie schwarz, auch nachts nicht. Prüfung in Graustufen: Weg, Boden und Wand sind drei verschiedene Helligkeiten.
5. **„Tag“ ist Dämmerung** mit blauem Himmel über dem Rand, „Nacht“ hat Sterne, und die Kristalle werden stärker. Beides muss sich auf einen Blick unterscheiden.
6. **Leben:** Riesenpilze mit dunklem Hut und hellen Lamellen, Hängemoos, Leuchtfäden an Decken, Farn in Blaugrün. Gruppen mit Lücken dazwischen.

## 2. Viertel

| Viertel | Mitte (x, z) | Riese | Gefühl | Wer arbeitet hier | Bewegung |
|---|---|---|---|---|---|
| **Slate Camp** am Mirror Pool | (0, 110), y 10 | **The Three Sisters**, 120, 86 und 74, um (0, −20) am Nordufer, Spiegelbild im Wasser | ankommen, Lager mit Zelten und Laternen | Händler, Kristallschleifer, Laternenwart | Seilrutsche kommt an |
| **Lantern Grove** | (−130, 30), y 0 bis 25 | **Old Lumen**, Pilz, 84, Hut 70 breit | unter einem Dach aus Hüten, feucht, still | Pilzbauer, Sporensammler | Hutsprünge von Pilz zu Pilz |
| **The Broken Rim** | (70, −150), y 40 bis 130 | **The Split Crown**, Schieferzahn mit Kristallbruch, 90 | hinauf, Wind, Blick über alles | Sterngucker mit Teleskop, Vermesser | Seilrutsche zum Lager, Gleitstrecke |
| **The Deep Cut** | (140, 50), y 10 bis −40 | **The Lode**, liegende Kristallbalken quer über der Schlucht, 60 lang | hinunter, Bergwerk, eng und hoch | Bergleute mit Förderkorb, Lorenfahrer | Lore auf Schienen, Förderkorb |

- **Ein Wasser verbindet alles:** Quelle am Broken Rim, Fall in den Mirror Pool, Bach in die Deep Cut, dort Sturz in den leuchtenden Nebel unter dem Ort.
- **Technik** nach `STIL.md` im Baukasten-Stil: Bergwerk mit Förderturm, Lore, Lampenmasten, Generator, Gerüste. Sie gehört in die Deep Cut und ans Lager, sonst nirgends.
- **Rundweg** Camp, Grove, Rim, Cut, Camp, dazu je Viertel ein Abstecher mit Ziel. Vom Camp sieht man alle vier Riesen.
- **Drei Höhlen:** Glow Cave (Decke voll Leuchtfäden, unter der Grove), Gem Mine (Balken kreuz und quer, in der Cut), Echo Chamber (versteckt hinter dem Wasserfall). Eingänge nach `STIL.md`, „Höhleneingänge“.
- **Bewohner:** acht Roboter aus mindestens fünf Bauarten, jeder mit Arbeit, Werkzeug und zwei Orten. **Kleinleben, nicht fangbar:** Leuchtmücken, blinde Fische im Becken, Falter an Laternen, Steinkrebse.

## 3. Fanggründe
18 bis 24 Gründe, **35 bis 45 % der Lauffläche** (die Dünen kamen nur auf 30 %), kein Wegpunkt weiter als 60 Studs von einem. Deckung ist hier das, was leuchtet und hoch genug ist.

| Lebensraum | Deckung | Arten (fett: nur oder vor allem hier) |
|---|---|---|
| Shard Field | hüfthohe Kristallhalme | Prizzle, Glintle, Chimbo, **Quartzel** |
| Blue Fern | hoher Farn, Hängemoos | Glintle, Fungloo, Flapsi, Opalou |
| Mushroom Shade | kleine Pilze dicht an dicht | **Fungloo**, Flapsi, Lumello |
| Slate Scree | Schieferbruch mit Spalten | Prizzle, Chimbo, **Opalou** |
| Pool Edge | leuchtendes Schilf am Becken und Bach | Glintle, Prizzle, Opalou |
| Caves | Leuchtfäden, Tropfstein | Fungloo, **Lumello**, **Starloom** (nachts) |
| nur The Pale Hollow | siehe Abschnitt 4 | **Kaleidoo** |

Die IDs `hollow_garden` und `hollow_cave` bleiben, damit Buch und Speicherstände gelten. Besondere Plätze: Crystal Garden, Glow Cave, Rim Perch (sichtbar), Echo Chamber, The Pale Hollow (versteckt).
Seltenheiten stehen nirgends. Starloom und Kaleidoo sollen mächtig und etwas unheimlich wirken.

## 4. Gefahren (`docs/integration/gefahren.md`)
| Zone | Gefahr | Schutz |
|---|---|---|
| Camp, Landefeld, Wege bis 90 Studs vom Camp | keine | |
| Broken Rim, offene Halden | **Static Storm** | je Viertel zwei sichtbare Dächer: Zelt, Hut von Old Lumen, Förderhaus, Felsnische |
| Grund der Deep Cut und **The Pale Hollow** dahinter | schlechte Luft, `gas`, `Seconds = 6` | Lüftungsschacht auf halbem Weg als `HazardShelter`; der hintere Teil ist für Anzug Stufe 2 gerechnet (`HazardRules.reach`) |
- Man sieht das Gas: blasser, kniehoher Nebel, tote Kristalle ohne Licht, am Rand ein Warnmast. Nur Kaleidoo lebt dahinter, Gewöhnliches nie.
- Mirror Pool ist tief genug zum Ertrinken, das Ufer überall flach genug zum Herauskommen.

## 5. Stilprobe zuerst
130 × 130 Studs um (0, 45): Ufer des Mirror Pool mit den Three Sisters, ein Stück Camp, der erste Riesenpilz, ein Stück Schieferhang mit violetten Kristallen. Etwa 30 Modelle.
Fünf feste Kameras, „Tag“ und Nacht, dazu ein Graustufenbild: Ankommen, am Wasser, unter dem Pilzhut, Fuß der großen Kristalle, Fangfeld gegen Weg aus 40 Studs.
**Bestanden, wenn:** der Weg im Graustufenbild ohne Hilfe zu finden ist, kein Kristall wie ein Leuchtstab aussieht, das Spiegelbild der Schwestern im Becken zu lesen ist, nichts an Süßigkeiten erinnert.
Bilder an den Kopf. Jacob sieht sie, gewartet wird nicht, außer er sagt etwas dagegen.

## 6. Reihenfolge
1. Relief als Datei, Karte prüfen, Probeecke, Bilder. Speichern.
2. Ganzes Gelände, Wasser, Ferne, Licht, Wege, vier Viertel, Höhlen. Alle Wege ablaufen. Speichern.
3. Fanggründe und die zehn Arten nach `docs/stil/heldenstuecke.md` und den Vorlagen. Speichern.
4. Roboter, Kleinleben, Fahrten, Gefahren, Klang (`Config/Soundscape`, `hollow`, Musik steht). Speichern.
5. Spieltest in der Reihenfolge aus `REZEPTE.md`, Abschnitt 6a. Dann `open = false` entfernen.

**Aus den Dünen gelernt:** besondere Plätze zuerst sperren, dann Fanggründe wachsen lassen. Flächen für 35 % schon im Relief vorsehen. Höhlen von Anfang an mit Licht. Fahrten erst nach dem Gelände.
**Grenzen:** 600.000 Dreiecke je Blick, 60 Bilder je Sekunde am PC. Leuchten über Farbe und Material, echte Lampen nur 7 bis 14 gleichzeitig. Etwa 130 neue Modelle, Zähler bis 1400.
