# Vorlagen für Werkzeuge, Raketen und Leckerlis

Gezeichnete Vorlagen nach `docs/stil/heldenstuecke.md`, Schritt 1 und 2. Je Stück ein Blatt (`<id>.png`, dazu `<id>.svg`): schräg, vorn, Seite,
Umriss in Schwarz, Palette, Steckbrief, Maße in Studs, wo es getragen wird und was sich bewegt. Je Linie ein Reihenbild (`reihe_<linie>.png`),
alles zusammen in `alle_werkzeuge.png`.

**Woher die Maße kommen:** Jedes Stück ist einmal als Form mit echten Maßen beschrieben (`tools/concept/<linie>.mjs`), alle Ansichten werden daraus
gezeichnet. Wer in Blender baut, kann dort jede Länge, jeden Radius und jede Lage ablesen. Achsen: +X rechts, +Y oben, +Z vorn, Einheit 1 Stud.
Neu zeichnen: `node tools/concept/sheet.mjs beamer.mjs beamer_5` (oder `all`, `collection`), danach `sh tools/concept/save.sh "Nachricht"`.

## Namen (Vorschlag, im Spiel noch nicht geändert)
| Linie, Stufe | bisher | Vorschlag | woran man es erkennt |
|---|---|---|---|
| Beamer 0 | Pocket Light | **Can Lamp** | Blechdose am Besenstiel, aufgebogener Deckel |
| Beamer 1 | Glow Stick | **Hand Lamp** | runder Scheinwerfer, Batteriekasten als Fuß |
| Beamer 2 | Bubble Beam | **Shutter Lamp** | vier schräge Klappen |
| Beamer 3 | Heart Beam | **Ring Lamp** | offener Lichtring mit Funken (Merkmal) |
| Beamer 4 | Prism Beam | **Tri-Arm Lamp** | drei Gelenkarme (Merkmal) |
| Beamer 5 | Star Beam | **Heliograph** | Krone aus neun Spiegelblättern (Merkmal) |
| Scanner 0 | Tin Dish | **Tin Dish** | Topfdeckel als Schüssel |
| Scanner 1 | Beep Box | **Signal Box** | zwei Stabantennen |
| Scanner 2 | Radar Buddy | **Yagi Scanner** | Kammantenne mit sechs Stäben |
| Scanner 3 | Comet Radar | **Sweep Radar** | breiter drehender Radarbalken (Merkmal) |
| Scanner 4 | Crystal Radar | **Deep Dish** | große Schüssel aus zwölf Blättern (Merkmal) |
| Scanner 5 | Galaxy Radar | **Gimbal Array** | drei drehende Ringe um einen Kern (Merkmal) |
| Rucksack 0 | Small Pouch | **Patched Sack** | zugebundener Sack mit Flicken |
| Rucksack 1 | Day Pack | **Day Pack** | Wanderrucksack mit Matte |
| Rucksack 2 | Puffy Pack | **Frame Pack** | Rohrgestell mit Wimpel |
| Rucksack 3 | Rover Pack | **Porthole Pack** | großes Bullauge (Merkmal) |
| Rucksack 4 | Orbit Pack | **Carousel Pack** | Riesenrad aus sechs Glasgondeln (Merkmal) |
| Rucksack 5 | Galaxy Pack | **Biosphere Pack** | drei Glastürme (Merkmal) |
| Rakete 0 | Little Hopper | **Hopper** | offenes Gitterheck, Kugeltanks |
| Rakete 1 | Dune Skipper | **Scout** | das jetzige Schiff, unverändert |
| Rakete 2 | Star Jumper | **Ranger** | zwei große Zusatzraketen (Merkmal) |
| Rakete 3 | Aurora Express | **Ring Cruiser** | drehendes Wohnrad am Heck (Merkmal) |
| Leckerli `speedy_snack` | Speedy Snack | **Scent Bar** | angebissener Riegel im Papier |
| Leckerli `star_candy` | Star Candy | **Honey Drops** | Einmachglas mit leuchtenden Tropfen |
| Leckerli `moon_cake` | Moon Cake | **Moon Cake** | Kuchen steht wie ein Mond in der Dose |
| Anzug 1 bis 3 | Dust Coat, Storm Suit, Polar Suit | unverändert | geteilter Mantelschoß; gestufte Platten mit Blitzstab; dicke Schultern mit Heizdraht (`suit_1` bis `suit_3`) |
| Schiffsteile | Heat Shield, Hull Plating, Engine Heater | unverändert | Kachelschale mit oranger Kante; genietete Platten; glühende Ringe (`part_1` bis `part_3`) |
| Ort | Zeichenstein | | runde Kerbe oben, drei Schalen (`sign_stone`) |

Die IDs im Code bleiben, geändert würden nur die Anzeigenamen in `Config/Gear` und `Config/Treats`.

## Familien
- **Beamer:** Lampe am senkrechten Stiel, rechte Hand, warmes Licht. Nie Pistolengriff, Lauf oder Abzug.
- **Scanner:** Kasten mit Schirm am kurzen Griff, linke Hand, darüber eine Antenne, die sich dreht. Türkises Licht. Der Schirm zeigt zum Spieler.
- **Rucksack:** ein Zuhause auf dem Rücken. Erst Stoff, dann Gestell, dann Glashäuser. Höchstens 2,7 Studs breit (Rumpf 2 Studs plus ein Drittel).
- **Rakete:** gleicher Bausatz wie `tools/model/glider.py`, Sitzpunkt und Boden (y = -3,4) in allen vier gleich, Beine als eigene Gruppe.

## Beim Zeichnen gelernt (gilt auch für den Bau)
- Griff hinten und runder Kopf vorn sieht von der Seite wie eine Waffe aus. Deshalb senkrechter Stiel.
- Zwei runde Teile links und rechts neben einer runden Mitte werden zum Gesicht (Lüfter am Biosphere Pack). Deshalb eckige Gitter.
- Spitze Nase und Flossen machen aus einer Zusatzrakete ein Geschoss. Deshalb stumpfe Kappen ohne Flossen.
- Eine große Platte hinter den Einzelteilen verschluckt den Umriss (Carousel Pack). Rückenplatten schmal halten.
- Das Wohnrad reicht bis knapp über den Boden. Vergrößern geht nur, wenn die Mitte mit nach oben wandert.

## Tiere
Die Blätter der Tiere (10 Arten von Bubble Meadow, Razkorn, `sammelblatt.png`) und alle Texte dazu stehen in `TIERE.md`. Maße und Formen je Art in `tools/concept/species/<id>.py`.
