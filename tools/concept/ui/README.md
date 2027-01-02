# Entwürfe für den neuen Look der Menüs (02.01.2027)

Drei Richtungen als HTML-Bilder: `a` Feldbuch, `b` Bordgerät, `c` Klare Sicht. Je vier Ansichten: `?v=hud`, `book`, `phud`, `pbook` (p = Handy, 844 × 390).
Nur Bilder, nichts davon läuft im Spiel. Raritäten stehen als 1 bis 6 Punkte oder Striche da, nie als Wort.

Die Skripte erwarten diesen Ordner als `/tmp/ui`, dazu `fonts.css`, `f/` und `img/` aus `/mnt/project-files/ui-look/quellen/`.
`node cut.js` schneidet die Tiere aus `docs/konzept-art/*.svg` frei, `node shot.js abc hud,book,phud,pbook 2` macht die Bilder, `node board.js` die Tafeln.
Die Tafeln liegen in `/mnt/project-files/ui-look/`.
