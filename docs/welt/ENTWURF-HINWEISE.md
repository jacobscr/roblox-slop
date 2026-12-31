# Hinweise zu den drei Bauskript-Entwürfen (Etappe 3b)

Die Skripte `world/pompom_dunes.luau`, `world/glimmer_hollow.luau`, `world/glimmer_lake.luau` und die Dateien in `tools/paint/sites/`
stammen von Opus in der Cloud. **Sie sind nie in Studio gelaufen und nie gesehen worden.** Behandle sie als ersten Entwurf: bauen,
ansehen, kritisieren, verbessern, wie bei Bubble Meadow. Reihenfolge: Pink Dunes, Crystal Hollow, Frost Lake.

## Für alle drei
- `Config/Sites`: Licht nach Bauplan nachziehen (Haze 0, `paintedClockTime`, `latitude`), je Ort ein `event`-Preset ergänzen.
- `AmbientController.LIFE` hat für die drei Orte noch keinen Eintrag (Luftteilchen, Blasen, bewegtes Leben fehlen sonst).
- Tags `SP_EventOnly` und `SP_Aurora` haben noch keinen Handler im Client (Polarlicht-Strahlen, Eisleuchten, mythischer Schatten bleiben unsichtbar).
- Terrain-Slots: Dunes 26 bis 28, Hollow 29 bis 31, Lake 32 bis 34. Auf Überschneidung prüfen.
- Kit-Wünsche: Farbe für `Kit.contact`, Vorlagen `T_FacetRock`/`T_Crystal`, öffentliches Schnitzen (Carving), Randversenkung für `T_PancakeRock`,
  Terrain-Material je Fläche, Position des Leuchtfeuers.
- Dreiecke liegen laut Schätzung über den Bauplänen (Dunes rund 480k, Hollow rund 299k, Lake rund 290k). In Studio messen, Kakteen der Dunes zuerst prüfen.

## Pink Dunes
- Zuerst prüfen: Nähte am Fuß und Kopf der Rampe zu den Wind Rocks, Planet mittig im Steinring, Felsen an steilen Dünen, Sandrippen.
- Abweichungen vom Bauplan: Düne läuft durch den Ring, Ringweg, KioskArm, Schild und Kiosk leicht verschoben, ferne Dünen und Tafelberge höher, Planet lila wie auf der Wiese.
- Fehlt: Seifenfilm in der Oase braucht Client-Code.

## Crystal Hollow
- Kristalle und Felsen entstehen mit `SubtractAsync`/`UnionAsync`: echtes Ergebnis, Farben, Transparenz, Bloom und Leistung prüfen.
- Zuerst prüfen: Kamera in der Höhle, Terrain-Rundung an der Rampe, Kiosk verdeckt die Höhlenöffnung vom Spawn aus teilweise.
- Abweichungen: Höhlenwand Radius 29, Decke 16, eigene Rampenplatten, Kioskweg zweigt vom Höhlenweg ab, Herz-Emblem ergänzt.

## Frost Lake
- Zuerst prüfen: die zwei `IntersectAsync`-Eisformen, Uferlinie unter der Schneelippe, Ende des Hauptwegs unter dem Eis, Aussehen des Materials `Ice`,
  ob Haze die Monde schluckt, goldene Ringe auf Eis, schwebende Teile.
- Abweichungen: Gratweg nördlich am Kiosk vorbei, Komet 1,25-fach größer, Uferrampen als Terrain, Wegmaterial Schnee, 9 Lampen.
- Nicht gebaut: herausschauender Kopf, Lichtfische, Schneehüpfer, kreisender Schatten unter dem Eis.
