# Kurier für Forza Horizon 6

Kurier bringt mehr Leben in Forza Horizon 6: Aufträge, Taxifahrten, Stammkunden, Polizei, eine eigene Firma und eine Geschichte in zehn Kapiteln. Alles erscheint als HUD und Menü direkt über dem Spiel.

**Inoffizielles Fanprojekt**, nicht mit Microsoft oder Playground Games verbunden.

![Kurier beim Fahren](vorschau/fahren.jpg)

## Was drin ist

- **Aufträge:** 128 Lieferziele auf der ganzen Karte, dazu Taxi, Torten, Patienten, Rennen und Nachtschicht
- **Navigation:** sagt jede Abzweigung an und meldet sich, wenn du wenden musst
- **Polizei und Blitzer:** 30 Blitzer, Verfolgungen und Fahndung
- **Autos:** Lizenzen von PI 100 bis 999, Tank, Schäden, Werkstatt und Abschleppdienst
- **Mein Kurier:** eigene Firma mit Mitarbeitern, Schwarzmarkt und Kredit
- **Mit Freunden:** Rennen, Konvoi und Räuberjagd

![Menü](vorschau/menue.jpg)
![Navigation](vorschau/navigation.jpg)

## Starten

Du brauchst Windows und [Python](https://www.python.org/downloads/) 3.14.

1. Oben auf **Code**, dann **Download ZIP**, und alles entpacken.
2. `Exe bauen.bat` doppelklicken. Nach ein paar Minuten liegt **Kurier** auf dem Desktop.
3. In Forza unter „HUD und Gameplay“ einstellen: Data Out **An**, IP `127.0.0.1`, Port `5607`.
4. Kurier starten und losfahren.

`Start.bat` startet ohne Bauen, `Vorschau ohne Spiel.bat` zeigt HUD und Menü ohne Forza. Tasten und Tipps stehen in der [LIESMICH.txt](LIESMICH.txt).

## Was Kurier nicht tut

Kurier ändert keine Spieldateien und liest keinen Spielspeicher. Es nutzt nur die Daten, die Forza über „Data Out“ selbst sendet. Tag und Nacht erkennt es an der Helligkeit von zwei kleinen Stellen im Bild, nichts davon wird gespeichert.

## Mehr

- [Was ist neu?](CHANGELOG.txt)
- [Für Entwickler](ENTWICKLER.txt)
- [Quellen und Lizenzen](LIZENZEN.txt)

Code, Zeichnungen und Töne sind mit Hilfe von KI entstanden.
