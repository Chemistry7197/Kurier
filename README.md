# Kurier for Forza Horizon 6

**English** · [Deutsch](#deutsch)

Kurier brings more life to Forza Horizon 6: delivery jobs, taxi rides, regular customers, police, your own company and a story in ten chapters. Everything appears as a HUD and menu right on top of the game.

**Unofficial fan project**, not affiliated with Microsoft or Playground Games.

![HUD while driving, in English, French and Portuguese](vorschau/hud_en.jpg)

## Features

- **Jobs:** 128 destinations across the map, plus taxi, cakes, patients, races and night shifts
- **Navigation:** announces every junction and tells you when to turn around
- **Police and speed cameras:** 30 cameras, pursuits and a wanted level
- **Cars:** licences from PI 100 to 999, fuel, damage, garage and tow truck
- **Your business:** own company with employees, black market and loans
- **With friends:** races, convoys and robber hunts
- **Languages:** English, Deutsch, Español, Français, Português

![Menu](vorschau/menu_en.jpg)

## Getting started

You need Windows and [Python](https://www.python.org/downloads/) 3.14.

1. Click **Code**, then **Download ZIP**, and unpack everything.
2. Double-click `Exe bauen.bat`. After a few minutes **Kurier** is on your desktop.
3. In Forza under "HUD and Gameplay" set Data Out **On**, IP `127.0.0.1`, port `5607`.
4. Start Kurier and drive off.

`Start.bat` runs it without building, `Vorschau ohne Spiel.bat` shows the HUD and menu without Forza. Keys and tips are in [README.txt](README.txt).

## What Kurier does not do

Kurier does not change game files or read game memory. It only uses the data that Forza itself sends through "Data Out". It detects day and night from the brightness of two small spots in the picture, none of which is saved.

## More

- [What's new?](CHANGELOG.txt)
- [Sources and licences](LIZENZEN.txt) (German)
- **Improve a translation:** the texts are in [`sprachen`](sprachen), German on the left, the translation on the right.

Code, artwork and sounds were made with the help of AI.

---

## Deutsch

Kurier bringt mehr Leben in Forza Horizon 6: Aufträge, Taxifahrten, Stammkunden, Polizei, eine eigene Firma und eine Geschichte in zehn Kapiteln. Alles erscheint als HUD und Menü direkt über dem Spiel.

**Inoffizielles Fanprojekt**, nicht mit Microsoft oder Playground Games verbunden.

![Kurier beim Fahren](vorschau/fahren.jpg)

### Was drin ist

- **Aufträge:** 128 Lieferziele auf der ganzen Karte, dazu Taxi, Torten, Patienten, Rennen und Nachtschicht
- **Navigation:** sagt jede Abzweigung an und meldet sich, wenn du wenden musst
- **Polizei und Blitzer:** 30 Blitzer, Verfolgungen und Fahndung
- **Autos:** Lizenzen von PI 100 bis 999, Tank, Schäden, Werkstatt und Abschleppdienst
- **Mein Kurier:** eigene Firma mit Mitarbeitern, Schwarzmarkt und Kredit
- **Mit Freunden:** Rennen, Konvoi und Räuberjagd
- **Sprachen:** Englisch, Deutsch, Spanisch, Französisch, Portugiesisch

### Starten

Du brauchst Windows und [Python](https://www.python.org/downloads/) 3.14.

1. Oben auf **Code**, dann **Download ZIP**, und alles entpacken.
2. `Exe bauen.bat` doppelklicken. Nach ein paar Minuten liegt **Kurier** auf dem Desktop.
3. In Forza unter „HUD und Gameplay“ einstellen: Data Out **An**, IP `127.0.0.1`, Port `5607`.
4. Kurier starten und losfahren.

`Start.bat` startet ohne Bauen, `Vorschau ohne Spiel.bat` zeigt HUD und Menü ohne Forza. Tasten und Tipps stehen in der [LIESMICH.txt](LIESMICH.txt).

### Was Kurier nicht tut

Kurier ändert keine Spieldateien und liest keinen Spielspeicher. Es nutzt nur die Daten, die Forza über „Data Out“ selbst sendet. Tag und Nacht erkennt es an der Helligkeit von zwei kleinen Stellen im Bild, nichts davon wird gespeichert.

### Mehr

- [Was ist neu?](CHANGELOG.txt)
- [Für Entwickler](ENTWICKLER.txt)
- [Quellen und Lizenzen](LIZENZEN.txt)

Code, Zeichnungen und Töne sind mit Hilfe von KI entstanden.
