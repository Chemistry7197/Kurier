"""Die Reiter vom Menü: Kacheln mit dem Wichtigsten, ein Klick öffnet die Seite."""
from contextlib import contextmanager

import kurier_bilder
import kurier_fahrt as fahrt
import kurier_grind as grind
import kurier_laden as laden
import kurier_leben as leben
import kurier_pro as pro
import kurier_sprache as sprache
import kurier_stil as stil
from horizon_menue import Menue, raster
from kurier_stil import BLAU, GELB, LIMETTE, SCHWARZ, WEISS, euro, gross, uhr, zahl

NACHTBLAU = "#1b1440"


class Hub(Menue):
    """Vierte Schicht der Klasse Design."""

    @contextmanager
    def feld_kachel(self, t, platz, titel, ziel, farbe="kachel", muster=None,
                    tinte="tinte", **zone):
        """Kachel im Raster. ziel = Name einer Seite oder eine Funktion."""
        x, y, b, h = raster(*platz)
        aktion = ziel if callable(ziel) else lambda: self.oeffnen(ziel)
        zone.setdefault("tut", "Öffnen")
        with self.kachel(t, x, y, b, h, aktion, None if muster else farbe,
                         **zone) as nah:
            if muster:
                self.bunt(t, x, y, b, h, farbe, muster)
                tinte = stil.auf(t.farbe(farbe)[0])
            if titel:
                t.text(x + 24, y + 37, gross(titel), 29, tinte, art="titel",
                       platz=b - 48)
            yield x, y, b, h, nah

    # ---------- Karriere ----------
    def hub_karriere(self, t):
        s = self.spiel
        self.kachel_story(t)
        self.kachel_jobs(t)
        with self.feld_kachel(t, (3, 0), "Navigation", "Navigation",
                              hilfe="Lass dich zu einem Ort führen, auch mitten "
                              "im Auftrag.") as (x, y, b, h, nah):
            self.aufkleber(t, "karte", x + b - 74, y + h - 66, 128, -6, nah)
            if s.navi:
                t.text(x + 24, y + 74, self.navi_name(), 21, "grau",
                       platz=b - 48)
                if s.pos:
                    t.text(x + 24, y + h - 34, s.einheit.strecke(
                        s.reststrecke()), 34, "akzent", art="zahl")
            else:
                t.text(x + 24, y + 74, "Wohin?", 21, "grau")
        lage, frei = s.nacht_lage()
        with self.feld_kachel(t, (3, 1), "Nachtschicht", s.nachtschicht,
                              NACHTBLAU, "punkte", aktiv=frei, tut="Starten",
                              hilfe="Nachts gibt es 25 % mehr Lohn und eigene "
                              "Jobs.") as (x, y, b, h, nah):
            self.aufkleber(t, "mond", x + b - 74, y + h - 64, 130, -4, nah)
            if s.nacht():
                self.marke(t, x + 24, y + 80, "Läuft", LIMETTE)
            else:
                t.absatz(x + 24, y + 76, lage, 19, 190, "#cfc9ec", 1.3,
                         hoechstens=4)
        with self.feld_kachel(t, (0, 2, 2), "Tagesaufgaben", "Tagesaufgaben",
                              hilfe="Jeden Tag drei neue Aufgaben."
                              ) as (x, y, b, h, nah):
            self.tagesaufgaben(t, x + 24, y + 78, b - 48)
        with self.feld_kachel(t, (2, 2), "Pannenhilfe", s.panne, "#ffd200",
                              "streifen", tut="Goro rufen",
                              aktiv=bool(s.helfer) or s.braucht_hilfe(),
                              hilfe=f"Goro bringt Sprit und flickt dein Auto. "
                              f"Kostet {euro(leben.HELFER_PREIS)}."
                              ) as (x, y, b, h, nah):
            self.portraet(t, "Goro", x + b - 150, y + 62, 126, h - 62, 0.0, 3)
            t.absatz(x + 24, y + 78, "Goro ist unterwegs" if s.helfer else
                     "Tank leer? Auto kaputt?", 20, 160, SCHWARZ, 1.35)
        with self.feld_kachel(t, (3, 2), "Einstellungen", "Einstellungen",
                              hilfe="Anzeige, Spielregeln, Design, Einheiten und "
                              "Tasten.") as (x, y, b, h, nah):
            self.aufkleber(t, "zahnrad", x + b - 72, y + h - 66, 126, 0, nah)
            t.text(x + 24, y + 74, f"Kurier {self.version}", 21, "grau")

    def kachel_story(self, t):
        s = self.spiel
        x, y, b, h = raster(0, 0, 2, 2)
        fertig = s.kapitel >= len(leben.STORY)
        titel, von, text, aufgabe, name, ziel, geld = leben.STORY[
            min(s.kapitel, len(leben.STORY) - 1)]
        bilder = kurier_bilder.figur(von)
        with self.kachel(t, x, y, b, h, lambda: self.oeffnen("Story"), None,
                         hilfe="Die Geschichte von Kurier in zehn Kapiteln.",
                         tut="Öffnen") as nah:
            self.szene(t, x, y, b, h, bilder[1] if bilder else "ort_tag",
                       zoom=1.0 + 0.05 * nah)
            self.held(t, von, x + b - 6, y + h, h * 1.06)
            self.marke(t, x + 28, y + 42, "Story" if fertig else
                       f"Kapitel {s.kapitel + 1} von {len(leben.STORY)}")
            titel = "Geschafft!" if fertig else titel
            zeilen = stil.umbruch(t, gross(titel), 46, 400, "titel")[:2]
            for i, zeile in enumerate(zeilen):
                t.text(x + 26, y + 96 + i * 46, zeile, 46, WEISS, art="titel",
                       platz=400)
            unten = y + 100 + 46 * len(zeilen)
            if fertig:
                t.absatz(x + 28, unten, "Du hast alle Kapitel gespielt. Jetzt "
                         "bist du eine Legende.", 23, 370, "#e8eaef")
                return
            t.absatz(x + 28, unten, f"„{text}“", 22, 370, "#e8eaef", 1.35)
            wert = min(ziel, s.zaehler(name))
            t.text(x + 28, y + h - 104, aufgabe, 24, WEISS, art="fett",
                   platz=370)
            self.balken(t, x + 28, y + h - 76, 360, wert / ziel, "akzent", 12,
                        WEISS, 0.30)
            t.text(x + 28, y + h - 38, f"{wert} von {ziel}", 21, WEISS,
                   art="fett")
            t.text(x + 388, y + h - 38, "+" + euro(geld), 21, WEISS, "r", "fett")

    def kachel_jobs(self, t):
        s, a = self.spiel, self.spiel.auftrag
        with self.feld_kachel(t, (2, 0, 1, 2), "Dein Auftrag" if a else "Jobbörse",
                              self.jobs_oeffnen, "akzent", "paket",
                              hilfe="Such dir den nächsten Auftrag aus."
                              ) as (x, y, b, h, nah):
            tinte = "auf_akzent"
            if a:
                self.job_feld(t, a["typ"], x + 24, y + 76, 92, 6)
                t.text(x + 24, y + 208, gross(a["typ"]), 34, tinte, art="titel",
                       platz=b - 48)
                t.text(x + 24, y + 250, f"{s.einheit.strecke(s.reststrecke())} "
                       "bis zum Ziel" if s.pos else "", 21, tinte)
                rest = a["soll"] - a["zeit"]
                self.balken(t, x + 24, y + h - 92, b - 48, rest / a["soll"],
                            WEISS, 12, "#000000", 0.25)
                t.text(x + 24, y + h - 46, uhr(rest), 40, tinte, art="zahl")
                t.text(x + b - 24, y + h - 46, euro(s.lohn()), 24, tinte, "r",
                       "fett")
                return
            self.aufkleber(t, "stapel", x + b / 2, y + 192, 224, -4, nah)
            anzahl = len(s.angebote)
            t.text(x + 24, y + h - 78, f"{anzahl} Aufträge warten" if anzahl > 1
                   else "Neue Aufträge", 26, tinte, art="fett", platz=b - 48)
            t.text(x + 24, y + h - 42, f"+{round(s.bonus() * 100)} % Lohn durch "
                   "Level und Serie", 19, tinte, platz=b - 48)

    def tagesaufgaben(self, t, x, y, b):
        """Drei Aufgaben nebeneinander."""
        s = self.spiel
        s.neuer_tag()
        breit = (b - 2 * 26) / 3
        for i, (nr, stand) in enumerate(s.tag["stand"].items()):
            text, name, ziel, geld = grind.AUFGABEN[int(nr)]
            links, fertig = x + i * (breit + 26), stand >= ziel
            t.text(links, y, s.einheit.aufgabe(text, name, ziel), 20, art="fett",
                   platz=breit)
            self.balken(t, links, y + 22, breit, stand / ziel,
                        "gruen" if fertig else "akzent", 12)
            if fertig:
                t.symbol("haken_kreis", links + 13, y + 64, 28, "gruen")
                t.text(links + 36, y + 64, "Geschafft", 20, "gruen", art="fett")
            else:
                t.text(links, y + 64, s.einheit.zaehler(name, stand, ziel), 28,
                       art="zahl")
                t.text(links + breit, y + 64, "+" + euro(geld), 19, "grau", "r")

    # ---------- Autos ----------
    def hub_autos(self, t):
        s = self.spiel
        nummer, a = self.mein_wagen()
        x, y, b, h = raster(0, 0, 2, 2)
        with self.kachel(t, x, y, b, h, lambda: self.oeffnen("Mein Auto"), None,
                         hilfe="Alles, was Forza über dein Auto verrät.",
                         tut="Öffnen") as nah:
            self.szene(t, x, y, b, h, "ort_werkstatt", 0.5, zoom=1 + 0.05 * nah)
            self.held(t, "Tuner Kenji", x + b - 4, y + h, h * 1.04)
            self.marke(t, x + 28, y + 42, "Mein Auto")
            if a:
                unten = self.wagen_text(t, x + 26, y + 70, 430, 48, nummer, WEISS)
                t.text(x + 28, unten + 22, self.wagen_art(nummer), 21, "#e8eaef",
                       platz=430)
                self.plakette(t, x + 28, y + h - 108, 76, a["pi"])
            else:
                t.text(x + 26, y + 96, "NOCH KEIN AUTO", 46, WEISS, art="titel")
                t.absatz(x + 28, y + 146, "Fahr in Forza kurz los, dann steht es "
                         "hier.", 23, 380, "#e8eaef")
        self.kachel_werkstatt(t)
        station = s.station_nah()
        with self.feld_kachel(t, (3, 0), "Tanken", s.zur_tankstelle,
                              aktiv=bool(station), tut="Route starten",
                              hilfe="Route zur nächsten Tankstelle." if station
                              else "Es sind noch keine Tankstellen gesetzt."
                              ) as (x, y, b, h, nah):
            self.aufkleber(t, "Tankstelle", x + b - 76, y + h - 62, 128, 0, nah)
            t.text(x + 24, y + 92, s.einheit.tank(s.tank), 44,
                   "rot" if s.tank < 0.2 else "tinte", art="zahl")
            t.text(x + 24, y + 132, f"Reicht {s.einheit.km(s.reichweite()):.0f} "
                   f"{s.einheit.weit}", 19, "grau")
            self.stufen(t, x + 24, y + h - 36, 170, 10, round(s.tank * 10),
                        "rot" if s.tank < 0.2 else "tinte", 12)
        with self.feld_kachel(t, (3, 1), "Sammlung", "Sammlung", BLAU,
                              "paket", hilfe="Jedes Auto sammelt eigene Kilometer "
                              "und bringt mehr Lohn.") as (x, y, b, h, nah):
            self.aufkleber(t, "schluessel", x + b - 78, y + h - 70, 136, 0, nah)
            t.text(x + 24, y + 96, len(s.sammlung), 52, SCHWARZ, art="zahl")
            t.text(x + 24, y + 140, "Auto gefahren" if len(s.sammlung) == 1
                   else "Autos gefahren", 20, SCHWARZ)
        with self.feld_kachel(t, (0, 2, 2), "Lizenzen", "Lizenzen",
                              hilfe="Mit jeder Lizenz darfst du stärkere Autos "
                              "fahren.") as (x, y, b, h, nah):
            t.text(x + b - 24, y + 37, self.lizenz_text(), 20, "grau", "r")
            self.leiter(t, x + 24, y + 96, b - 48, a and a["pi"], h=22)
            t.text(x + 24, y + h - 28, f"Du darfst bis PI "
                   f"{pro.v2.PI_LIMIT[s.stufe]} fahren", 20, art="fett")
        with self.feld_kachel(t, (2, 2), "Spezialjobs", "Mein Auto",
                              hilfe="Manche Aufträge gibt es nur mit dem "
                              "passenden Auto.") as (x, y, b, h, nah):
            for i, (typ, (bedingung, _)) in enumerate(fahrt.SPEZIAL.items()):
                passt = bool(s.auto) and s.auto_passt(typ)
                links = x + 24 + i * 77
                if passt:
                    self.job_feld(t, typ, links, y + 72, 66)
                else:
                    t.rect(links, y + 72, 66, 66, "feld", r=5)
                    t.symbol(kurier_bilder.JOBS[typ], links + 33, y + 105, 42,
                             "matt")
            passend = sum(bool(s.auto) and s.auto_passt(j) for j in fahrt.SPEZIAL)
            t.text(x + 24, y + h - 30, f"{passend} von {len(fahrt.SPEZIAL)} "
                   "passen zu deinem Auto", 19, "grau", platz=b - 48)
        hier = s.an_werkstatt()
        darf = bool(s.haken or (s.werkstaetten and s.pos and not hier
                                and s.braucht_hilfe()))
        with self.feld_kachel(t, (3, 2), "Abschleppen", s.wagen_rufen, GELB,
                              "streifen", aktiv=darf, tut="Abbestellen"
                              if s.haken else "Rufen", hilfe="Der Wagen bringt "
                              "dich zur Werkstatt, dort wird alles repariert."
                              ) as (x, y, b, h, nah):
            self.aufkleber(t, "abschleppen", x + b - 84, y + h - 58, 150, 0, nah)
            t.text(x + 24, y + 80, "Kommt schon" if s.haken
                   else euro(s.wagen_preis()), 26, SCHWARZ, art="zahl")

    def kachel_werkstatt(self, t):
        s = self.spiel
        teile = s.zustand_auto()
        with self.feld_kachel(t, (2, 0, 1, 2), "Werkstatt", "Werkstatt",
                              hilfe="Zustand, Reparatur, Tank und Kanister."
                              ) as (x, y, b, h, nah):
            self.aufkleber(t, "werkzeug", x + b - 58, y + 46, 92, 6, nah)
            for i, teil in enumerate(leben.TEILE):
                oben, wert = y + 104 + i * 62, teile[teil]
                farbe = "rot" if wert < 0.2 else "tinte"
                t.text(x + 24, oben, teil, 21, art="fett")
                t.text(x + b - 24, oben, f"{wert * 100:.0f} %", 21, farbe, "r",
                       "zahl")
                self.balken(t, x + 24, oben + 18, b - 48, wert, farbe, 10)
            schwach = min(teile, key=teile.get)
            t.text(x + 24, y + h - 34, "Alles in Ordnung" if teile[schwach] >= 0.2
                   else f"{schwach} prüfen", 21, "gruen" if teile[schwach] >= 0.2
                   else "rot", art="fett")

    # ---------- Mein Kurier ----------
    def hub_kurier(self, t):
        s = self.spiel
        level = s.level()
        von, bis = 250 * (level - 1) ** 2, 250 * level ** 2
        with self.feld_kachel(t, (0, 0, 2, 2), "", "Statistik", SCHWARZ, "paket",
                              hilfe="Alle Zahlen aus deiner Karriere."
                              ) as (x, y, b, h, nah):
            t.symbol("flamme_level", x + 120, y + 124, 192 * (1 + 0.04 * nah),
                     LIMETTE)
            t.text(x + 120, y + 100, "LEVEL", 20, SCHWARZ, "m", "titel")
            t.text(x + 120, y + 140, level, 58, SCHWARZ, "m", "zahl", platz=112)
            t.text(x + 242, y + 70, gross(self.netzdaten["name"]), 46, WEISS,
                   art="titel", platz=b - 268)
            t.text(x + 244, y + 114, self.titel_name(), 23, LIMETTE, art="fett")
            self.balken(t, x + 244, y + 148, b - 270, (s.xp - von) / (bis - von),
                        LIMETTE, 16, WEISS, 0.20)
            t.text(x + 244, y + 190, f"Noch {zahl(bis - s.xp)} XP", 20, "#c9ced8")
            t.text(x + b - 26, y + 190, f"+{round(s.bonus() * 100)} % Lohn", 20,
                   WEISS, "r", "fett")
            schnitt = s.sterne / s.fahrten if s.fahrten else 0
            werte = [("Lieferungen", zahl(s.fahrten)),
                     ("Sterne im Schnitt", f"{schnitt:.1f}".replace(".", sprache.komma)
                      if s.fahrten else "–"),
                     ("Meilen" if s.einheit.weit == "mi" else "Kilometer",
                      zahl(s.einheit.km(s.zahlen.get("km", 0)))),
                     ("Serie", s.serie)]
            breit = (b - 48 - 3 * 12) / 4
            for i, (name, wert) in enumerate(werte):
                links = x + 24 + i * (breit + 12)
                t.rect(links, y + h - 146, breit, 122, "#23262f", r=5)
                t.text(links + breit / 2, y + h - 98, wert, 44, WEISS, "m",
                       "zahl", platz=breit - 20)
                t.text(links + breit / 2, y + h - 50, name, 17, "#c9ced8", "m",
                       platz=breit - 14)
        x, y, b, h = raster(2, 0, 1, 2)
        with self.kachel(t, x, y, b, h, lambda: self.oeffnen("Firma"), None,
                         hilfe="Mitarbeiter fahren für dich, auch wenn du nicht "
                         "spielst.", tut="Öffnen") as nah:
            self.szene(t, x, y, b, h, "ort_abend", 0.5, 1.6)
            self.aufkleber(t, "lkw", x + b / 2 + 20, y + 214, 230, 0, nah)
            t.text(x + 24, y + 37, "FIRMA", 29, WEISS, art="titel")
            anzahl = len(s.leute)
            t.text(x + 24, y + 72, "Noch keine Mitarbeiter" if not anzahl else
                   "Ein Mitarbeiter" if anzahl == 1 else f"{anzahl} Mitarbeiter",
                   21, WEISS)
            t.text(x + 24, y + h - 78, euro(s.kasse), 40, WEISS, art="zahl",
                   platz=b - 48)
            t.text(x + 24, y + h - 38, "liegen in der Kasse", 20, "#e8eaef")
        with self.feld_kachel(t, (3, 0), "Stammkunden", "Stammkunden",
                              hilfe="Wer dich mag, zahlt besser."
                              ) as (x, y, b, h, nah):
            for i, name in enumerate(leben.KUNDEN):
                self.portraet(t, name, x + 24 + i % 6 * 51, y + 66, 46, 58)
                self.balken(t, x + 24 + i % 6 * 51, y + 130, 46,
                            s.herzen(name) / 5, h=7)
            herzen = sum(map(s.herzen, leben.KUNDEN))
            t.symbol("herz", x + 35, y + h - 30, 24, "akzent")
            t.text(x + 54, y + h - 30, f"{herzen} von {5 * len(leben.KUNDEN)}",
                   21, art="fett")
        with self.feld_kachel(t, (3, 1), "Gebiete", "Gebiete",
                              hilfe="In jedem Gebiet kannst du dir einen Namen "
                              "machen.") as (x, y, b, h, nah):
            da = [g for g in leben.GEBIETE if s.ruf_stufe(g)]
            for i, name in enumerate((da or list(leben.GEBIETE))[:3]):
                self.stempel(t, name, x + b - 62 - i * 76, y + h - 62 - i % 2 * 20,
                             104, None if da else "leise", 1.0, (-12, 9, -6)[i])
            t.text(x + 24, y + 78, f"{len(da)} von {len(leben.GEBIETE)}", 26,
                   art="zahl")
        self.kachel_erfolge(t)
        ziele, geld = leben.SOLOZIELE, s.solo_tag.get("geld", 0)
        stufe = s.solo_tag.get("stufe", 0)
        with self.feld_kachel(t, (2, 2), "Tagesziele", "Statistik",
                              hilfe="Verdiene heute genug, dann gibt es etwas "
                              "obendrauf.") as (x, y, b, h, nah):
            t.text(x + 24, y + 84, euro(geld), 32, art="zahl", platz=b - 48)
            for i, (ziel, lohn) in enumerate(ziele):
                vorher = ziele[i - 1][0] if i else 0
                self.balken(t, x + 24 + i * 102, y + 112, 98,
                            (geld - vorher) / (ziel - vorher),
                            "gruen" if i < stufe else "akzent", 12)
            t.text(x + 24, y + h - 34, "Alle drei geschafft" if stufe >= len(ziele)
                   else f"Bei {euro(ziele[stufe][0])}: +{euro(ziele[stufe][1])}",
                   19, "grau", platz=b - 48)
        with self.feld_kachel(t, (3, 2), "Titel", "Titel", GELB, "punkte",
                              hilfe="Dein Titel steht neben deinem Namen."
                              ) as (x, y, b, h, nah):
            self.aufkleber(t, "krone", x + b - 78, y + h - 62, 138, 8, nah)
            t.absatz(x + 24, y + 80, self.titel_name(), 24, 190, SCHWARZ,
                     art="fett")

    def kachel_erfolge(self, t):
        s = self.spiel
        with self.feld_kachel(t, (0, 2, 2), "Erfolge", "Erfolge",
                              hilfe="Jede Stufe bringt Geld."
                              ) as (x, y, b, h, nah):
            da = sum(min(s.erreicht.get(n, 0), len(z))
                     for n, (_, z) in grind.ERFOLGE.items())
            alle = sum(len(z) for _, z in grind.ERFOLGE.values())
            t.text(x + b - 24, y + 37, f"{da} von {alle}", 24, "grau", "r", "zahl")
            breit = (b - 48 - 5 * 14) / 6
            for i, (name, (titel, ziele)) in enumerate(grind.ERFOLGE.items()):
                links, n = x + 24 + i * (breit + 14), s.erreicht.get(name, 0)
                if name == "km" and s.einheit.weit == "mi":
                    titel = "Meilen"
                t.symbol(kurier_bilder.ERFOLGE[name], links + breit / 2, y + 92,
                         46, "tinte" if n else "matt")
                t.text(links + breit / 2, y + 136, titel, 16, "grau", "m",
                       platz=breit + 8)
                self.stufen(t, links + 6, y + h - 36, breit - 12, len(ziele), n,
                            "gold", 10)

    # ---------- Shop ----------
    def hub_shop(self, t):
        s = self.spiel
        x, y, b, h = raster(0, 0, 2, 2)
        with self.kachel(t, x, y, b, h, lambda: self.oeffnen("Häuser"), None,
                         hilfe="Ein Haus bringt Miete und mehr Lohn in seinem "
                         "Gebiet.", tut="Öffnen") as nah:
            self.szene(t, x, y, b, h, self.ort_jetzt("ort_kirsche"), 0.6,
                       zoom=1 + 0.05 * nah)
            self.aufkleber(t, "Villa", x + b - 190, y + h - 178, 330, 0, nah)
            self.marke(t, x + 28, y + 42, f"{len(s.haeuser)} von "
                       f"{len(laden.HAEUSER)}")
            t.text(x + 26, y + 96, "HÄUSER", 46, WEISS, art="titel")
            t.text(x + 28, y + 148, "Miete", 22, "#e8eaef")
            t.text(x + 26, y + 196, euro(s.miete), 50, WEISS, art="zahl",
                   platz=330)
            t.text(x + 28, y + 242, f"{euro(s.miete_rate())} je Stunde", 21,
                   "#e8eaef")
        with self.feld_kachel(t, (2, 0, 1, 2), "Extras", "Extras", "akzent",
                              "paket", hilfe="Kleine Helfer für den nächsten "
                              "Auftrag.") as (x, y, b, h, nah):
            for i, name in enumerate(laden.EXTRAS):
                mx, my = x + 96 + i % 2 * 158, y + 148 + i // 2 * 158
                self.aufkleber(t, name, mx, my, 128, (-6, 5, 4, -5)[i], nah)
                if s.extras[name]:
                    t.kreis(mx + 50, my + 44, 21, SCHWARZ)
                    t.text(mx + 50, my + 44, s.extras[name], 20, WEISS, "m",
                           "zahl")
        eigene = sum(bool(s.besitzt(ort)) for _, ort in s.alle_geschaefte())
        with self.feld_kachel(t, (3, 0), "Geschäfte", "Geschäfte",
                              hilfe="Tankstellen und Werkstätten, die dir "
                              "gehören.") as (x, y, b, h, nah):
            self.aufkleber(t, "Mechaniker", x + b - 76, y + h - 64, 132, 0, nah)
            t.text(x + 24, y + 90, eigene, 44, art="zahl")
            t.text(x + 24, y + 130, "gehören dir" if eigene != 1 else
                   "gehört dir", 20, "grau")
        with self.feld_kachel(t, (3, 1), "Schwarzmarkt", "Schwarzmarkt",
                              "#16181d", "punkte", hilfe="Billig kaufen, woanders "
                              "teuer verkaufen.") as (x, y, b, h, nah):
            self.aufkleber(t, "maske", x + b - 72, y + h - 62, 126, 0, nah)
            t.text(x + 24, y + 90, f"{s.geladen()} / {s.platz()}", 40, WEISS,
                   art="zahl")
            t.text(x + 24, y + 130, "im Kofferraum", 20, "#c9ced8")
        with self.feld_kachel(t, (0, 2, 2), "Upgrades", "Upgrades",
                              hilfe="Mehr Lohn, weniger Verbrauch, mehr Zeit."
                              ) as (x, y, b, h, nah):
            breit = (b - 48 - 2 * 20) / 3
            for i, (name, (wirkung, _)) in enumerate(grind.UPGRADES.items()):
                links, n = x + 24 + i * (breit + 20), s.upgrades.get(name, 0)
                self.aufkleber(t, name, links + 40, y + 116, 88, 0, nah)
                t.text(links + 92, y + 92, name, 21, art="fett",
                       platz=breit - 92)
                t.text(links + 92, y + 120, wirkung, 17, "grau",
                       platz=breit - 92)
                self.stufen(t, links + 92, y + 142, breit - 92, grind.MAX_STUFE,
                            n, h=10)
        with self.feld_kachel(t, (2, 2), "Kredit", "Kredit",
                              hilfe="Geld sofort, zurückgezahlt wird mit jeder "
                              "Lieferung.") as (x, y, b, h, nah):
            self.aufkleber(t, "sparschwein", x + b - 76, y + h - 64, 134, 0, nah)
            t.absatz(x + 24, y + 80, f"Noch {euro(s.schulden)}" if s.schulden
                     else "Schuldenfrei", 23, 180, "rot" if s.schulden else "gruen",
                     art="fett")
        with self.feld_kachel(t, (3, 2), "Titel", "Titel", GELB, "punkte",
                              hilfe="Dein Titel steht neben deinem Namen."
                              ) as (x, y, b, h, nah):
            self.aufkleber(t, "krone", x + b - 78, y + h - 62, 138, 8, nah)
            t.absatz(x + 24, y + 80, self.titel_name(), 24, 190, SCHWARZ,
                     art="fett")

    # ---------- Online ----------
    def hub_online(self, t):
        s, n = self.spiel, self.netz
        x, y, b, h = raster(0, 0, 2, 2)
        with self.kachel(t, x, y, b, h, lambda: self.oeffnen("Multiplayer"), None,
                         hilfe="Zusammen fahren, im WLAN oder über das Internet.",
                         tut="Öffnen") as nah:
            self.szene(t, x, y, b, h, self.ort_jetzt("ort_tag"), 0.6, 0.95,
                       zoom=1 + 0.05 * nah)
            self.held(t, "Hana", x + b - 166, y + h, h * 0.83)
            self.held(t, "DJ Mika", x + b - 4, y + h, h * 1.0)
            self.marke(t, x + 28, y + 42, "Verbunden" if n else "Mit Freunden",
                       "gruen" if n else "akzent")
            t.text(x + 26, y + 96, "MULTIPLAYER", 46, WEISS, art="titel")
            if n:
                t.absatz(x + 28, y + 146, self.netz_lage(), 23, 330, "#e8eaef")
            else:
                for i, (bild, text) in enumerate((
                        ("rennen", "Rennen fahren"), ("konvoi", "Konvoi bilden"),
                        ("jagd", "Räuber jagen"),
                        ("abschleppdienst", "Abschleppen"))):
                    t.symbol(bild, x + 42, y + 156 + i * 40, 28, WEISS)
                    t.text(x + 68, y + 156 + i * 40, text, 22, WEISS)
        frei = not s.auftrag and not s.schlepp and not s.jagd
        gegner = s.rivale["name"] if s.rivale else "Blitz-Kaito"
        with self.feld_kachel(t, (2, 0, 1, 2), "Rennen", s.rennen_starten if n
                              else s.solo_rennen, "akzent", "pfeile",
                              aktiv=frei and bool(not s.pos or s.rennziele()),
                              tut="Starten", hilfe="Wer zuerst am Ziel ist, "
                              f"bekommt {euro(leben.RENN_PREIS)} extra."
                              ) as (x, y, b, h, nah):
            self.held(t, "Hana" if n else gegner, x + b + 6, y + h, h * 0.80)
            t.text(x + 24, y + 74, "Gegen deine Freunde" if n
                   else f"Gegen {gegner}", 21, "auf_akzent", platz=b - 48)
        with self.feld_kachel(t, (3, 0), "Konvoi", s.konvoi_starten,
                              aktiv=frei and (not s.pos or s.konvoi_geht()),
                              tut="Starten", hilfe="Bleib in der Nähe, dann gibt "
                              "es bis zu 60 % mehr Lohn.") as (x, y, b, h, nah):
            self.aufkleber(t, "lkw", x + b - 82, y + h - 56, 144, 0, nah)
            t.text(x + 24, y + 74, "Mit Freunden" if n else "Mit einem LKW", 21,
                   "grau")
        with self.feld_kachel(t, (3, 1), "Räuberjagd", s.jagd_starten, "#16181d",
                              "punkte", aktiv=bool(n) and frei, tut="Starten",
                              hilfe="Einer liefert, alle anderen jagen ihn. Nur "
                              "im Multiplayer.") as (x, y, b, h, nah):
            self.aufkleber(t, "maske", x + b - 72, y + h - 62, 126, 0, nah)
            if not n:
                t.symbol("schloss", x + 36, y + 76, 24, "#c9ced8")
            t.text(x + (58 if not n else 24), y + 76, "Mit Freunden", 20,
                   "#c9ced8")
        with self.feld_kachel(t, (0, 2, 2), "Rangliste", "Multiplayer",
                              hilfe="Wer verdient am meisten?"
                              ) as (x, y, b, h, nah):
            if not n or not n.andere:
                t.text(x + 24, y + 84, "Hier stehen deine Freunde, sobald ihr "
                       "verbunden seid.", 21, "grau")
                t.text(x + 24, y + 118, "Eröffne einen Raum und schick ihnen den "
                       "Code.", 21, "grau")
            else:
                for i, (name, geld, level, farbe, ich, _) in enumerate(
                        n.rangliste(s)[:4]):
                    lx, ly = x + 24 + i % 2 * 340, y + 88 + i // 2 * 54
                    t.text(lx + 8, ly, i + 1, 24, "matt", "m", "zahl")
                    t.kreis(lx + 36, ly, 7, "tinte" if ich else farbe)
                    t.text(lx + 54, ly, name, 21, art="fett", platz=120)
                    t.text(lx + 316, ly, euro(geld), 20, "grau", "r")
        stufe = s.team.get("stufe", 0)
        with self.feld_kachel(t, (2, 2), "Teamziel", "Multiplayer", BLAU,
                              "paket", hilfe="Zusammen verdienen, jeder bekommt "
                              "die Prämie.") as (x, y, b, h, nah):
            if stufe < len(leben.TEAMZIELE):
                ziel, lohn = leben.TEAMZIELE[stufe]
                geld = s.teamgeld() if n else 0
                t.text(x + 24, y + 84, f"+{euro(lohn)}", 32, SCHWARZ, art="zahl")
                self.balken(t, x + 24, y + 112, b - 48, geld / ziel, SCHWARZ, 12,
                            SCHWARZ, 0.18)
                t.text(x + 24, y + h - 34, f"{euro(geld)} von {euro(ziel)}", 19,
                       SCHWARZ, platz=b - 48)
            else:
                t.text(x + 24, y + 84, "Alles geschafft", 24, SCHWARZ, art="fett")
        with self.feld_kachel(t, (3, 2), "Spielmodus", self.modus_zeigen,
                              tut="Ändern", hilfe="Solo oder zusammen mit "
                              "Freunden.") as (x, y, b, h, nah):
            self.aufkleber(t, "flagge", x + b - 70, y + h - 64, 122, 0, nah)
            t.text(x + 24, y + 78, "Solo" if s.solo else "Multiplayer", 24,
                   "akzent", art="fett")

    # ---------- Orte (nur Entwickler) ----------
    def hub_orte(self, t):
        s = self.spiel
        orte = (("Tankstelle", s.stationen, s.f1, "Tankstelle",
                 "Stell dich direkt an die Zapfsäule."),
                ("Mechaniker", s.werkstaetten, s.werkstatt_setzen, "Mechaniker",
                 "Stell dich direkt vor die Werkstatt."),
                ("Blitzer", s.blitzer, s.blitzer_setzen, "blitzer",
                 "Nochmal klicken ändert das Limit."),
                ("Lieferziel", s.ziele, s.ziel_speichern, "karte",
                 "Dorthin gehen später die Aufträge."))
        for i, (name, liste, aktion, bild, hilfe) in enumerate(orte):
            with self.feld_kachel(t, (i, 0, 1, 2), name, aktion, tut="Hier setzen",
                                  aktiv=bool(s.pos), hilfe=hilfe
                                  ) as (x, y, b, h, nah):
                self.aufkleber(t, bild, x + b / 2, y + 190, 200, 0, nah)
                t.text(x + b / 2, y + h - 70, len(liste), 64, "tinte", "m", "zahl")
        x, y, b, h = raster(0, 2, 3)
        with self.kachel(t, x, y, b, h):
            t.text(x + 28, y + 44, f"Du bist in {s.zone or 'keinem Gebiet'}", 26,
                   art="fett")
            t.text(x + 28, y + 90, "Fahr in Forza an den echten Ort und wähle hier "
                   "die Kachel. Beim Fahren geht das auch im Schnellmenü.", 21,
                   "grau")
            himmel = s.himmel
            t.text(x + 28, y + 128, "Ist schon einer in der Nähe, rückt er genau "
                   "hierher. Nochmal am selben Ort löscht ihn.", 21, "grau")
            t.text(x + 28, y + 166, "Himmel: " + (
                f"Helligkeit {himmel.wert:.0f}, unter {himmel.grenze:.0f} ist "
                f"Nacht. Erkannt: {(himmel.stand or 'noch nichts').capitalize()}"
                if himmel.wert is not None else "noch nichts gesehen"), 19, "matt")
        with self.feld_kachel(t, (3, 2), "Ziel löschen", s.ziel_loeschen,
                              tut="Löschen", aktiv=bool(s.pos and s.ziele),
                              hilfe="Löscht das nächste Lieferziel in 100 m."
                              ) as (x, y, b, h, nah):
            self.aufkleber(t, "stoppschild", x + b - 70, y + h - 64, 116, 0, nah)
            t.text(x + 24, y + 78, "Das nächste hier", 20, "grau")
