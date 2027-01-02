# Entwürfe für den neuen Look der Menüs (02.01.2027)

Drei Richtungen als HTML-Bilder: `a` Feldbuch, `b` Bordgerät, `c` Klare Sicht. Je vier Ansichten: `?v=hud`, `book`, `phud`, `pbook` (p = Handy, 844 × 390).
Nur Bilder, nichts davon läuft im Spiel. 
**Beim Umsetzen anders als auf den Bildern (Jacob, 02.01.2027, 02:46):**
- Seltenheit gar nicht zeigen: kein Wort, keine Punkte, Striche, Lämpchen oder Farben. Die Punkte und Striche auf den Bildern fallen weg.
- Arten, die man noch nicht hat, mit Fragezeichen verdecken.
- Planeten kosten keinen Preis. Wo ein Ort noch nicht geht, sagt das Menü, was am Raumschiff fehlt.

Die Skripte erwarten diesen Ordner als `/tmp/ui`, dazu `fonts.css`, `f/` und `img/` aus `/mnt/project-files/ui-look/quellen/`.
`node cut.js` schneidet die Tiere aus `docs/konzept-art/*.svg` frei, `node shot.js abc hud,book,phud,pbook 2` macht die Bilder, `node board.js` die Tafeln.
Die Tafeln liegen in `/mnt/project-files/ui-look/`.
