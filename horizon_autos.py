"""Seiten rund ums Auto: Mein Auto, Werkstatt mit Tank, Sammlung, Lizenzen."""
import kurier_bilder
import kurier_fahrt as fahrt
import kurier_klasse
import kurier_leben as leben
import kurier_pro as pro
import kurier_sprache as sprache
from horizon_basis import schauen
from horizon_menue import LINKS, OBEN, RECHTS, UNTEN
from kurier_stil import WEISS, euro, gross, zahl

SCHLECHT = 0.2  # darunter wird ein Teil rot


class Autos:
    """Ergänzt die Klasse Design."""

    # ---------- Mein Auto ----------
    def autoseite(self, t):
        """Alles, was Forza über dein Auto verrät."""
        s, b = self.spiel, RECHTS - LINKS
        nummer, a = self.mein_wagen()
        with self.kachel(t, LINKS, OBEN, b, 330, farbe=None):
            self.szene(t, LINKS, OBEN, b, 330, "ort_werkstatt", 0.5)
            self.held(t, "Tuner Kenji", RECHTS - 14, OBEN + 330, 352)
            if not a:
                t.text(LINKS + 38, OBEN + 130, "NOCH KEIN AUTO", 64, WEISS,
                       art="titel")
                t.text(LINKS + 40, OBEN + 190, "Fahr in Forza kurz los, dann "
                       "steht es hier.", 27, WEISS)
                return
            unten = self.wagen_text(t, LINKS + 38, OBEN + 28, 880, 66, nummer,
                                    WEISS)
            t.text(LINKS + 40, unten + 28, self.wagen_art(nummer), 25, "#e8eaef")
            self.plakette(t, LINKS + 40, OBEN + 226, 78, a["pi"])
            self.leiter(t, LINKS + 300, OBEN + 252, 640, a["pi"], WEISS,
                        "#c9ced8", True)
        werte, e = a.get("werte", {}), s.einheit
        kacheln = [("blitzer", "Spitze", "kmh", e.tempo),
                   ("motor", "Leistung", "watt", e.leistung),
                   ("kurve", "Drehmoment", "nm", e.drehmoment),
                   ("turbo", "Ladedruck", "bar", e.druck)]
        kacheln = [(bild if bild != "blitzer" else "tempo", name,
                    zeigen(werte[k]) if werte.get(k, 0) > 0.05 else "–")
                   for bild, name, k, zeigen in kacheln]
        kacheln.insert(1, ("stoppuhr", *e.sprint(werte)))
        y, breit = OBEN + 344, (b - 4 * 14) / 5
        for i, (bild, name, wert) in enumerate(kacheln):
            x = LINKS + i * (breit + 14)
            with self.kachel(t, x, y, breit, 132, schauen,
                             hilfe="Dein bester Wert mit diesem Auto."):
                t.symbol(bild, x + 40, y + 40, 34, "akzent")
                t.text(x + 66, y + 40, name, 19, "grau", platz=breit - 84)
                t.text(x + 22, y + 94, wert, 38, art="zahl", platz=breit - 40)
        y, h = y + 146, UNTEN - y - 146
        stufe, stufen = s.auto_stufe(a), fahrt.AUTO_STUFEN
        ziel = stufen[min(stufe, len(stufen) - 1)]
        with self.kachel(t, LINKS, y, 713, h, lambda: self.oeffnen("Sammlung"),
                         tut="Sammlung", hilfe="Jede Stufe bringt 2 % mehr Lohn "
                         "mit diesem Auto."):
            t.text(LINKS + 28, y + 40, f"{zahl(e.km(a['meter'] / 1000))} {e.weit} "
                   "gefahren", 28, art="fett")
            t.text(LINKS + 685, y + 40, f"+{stufe * 2} % Lohn", 25, "akzent", "r",
                   "zahl")
            self.stufen(t, LINKS + 28, y + 72, 657, len(stufen), stufe, h=14)
            t.text(LINKS + 28, y + 114, "Höchste Auto-Stufe" if
                   stufe >= len(stufen) else f"Nächste Stufe bei "
                   f"{e.km(ziel):.0f} {e.weit}", 21, "grau")
        x = LINKS + 727
        for i, (typ, (bedingung, _)) in enumerate(fahrt.SPEZIAL.items()):
            links, breit = x + i * 181.7, 168
            passt = bool(s.auto) and s.auto_passt(typ)
            with self.kachel(t, links, y, breit, h, schauen,
                             hilfe=f"{typ}: {pro.JOBS[typ][4]}"):
                if passt:
                    self.job_feld(t, typ, links + 18, y + 18, 58)
                    t.symbol("haken_kreis", links + breit - 34, y + 46, 34,
                             "gruen")
                else:
                    t.rect(links + 18, y + 18, 58, 58, "feld", r=5)
                    t.symbol(kurier_bilder.JOBS[typ], links + 47, y + 47, 38,
                             "matt")
                t.text(links + 18, y + 98, typ, 19, "tinte" if passt else "grau",
                       art="fett", platz=breit - 30)
                t.text(links + 18, y + 122, "passt" if passt else bedingung, 16,
                       "gruen" if passt else "grau", platz=breit - 30)

    # ---------- Werkstatt, Tank und Kanister ----------
    def werkstatt(self, t):
        s = self.spiel
        teile, hier, b = s.zustand_auto(), s.an_werkstatt(), 349.5
        for i, teil in enumerate(leben.TEILE):
            x, wert = LINKS + i * (b + 14), teile[teil]
            schlecht, kosten = wert < SCHLECHT, s.kosten_teil(teil)
            with self.kachel(t, x, OBEN, b, 300, lambda k=teil: s.warten([k]),
                             aktiv=hier and bool(kosten), tut="Warten",
                             hilfe="Hier wird nur dieses Teil erneuert." if hier
                             else "Warten geht nur beim Mechaniker.") as nah:
                self.aufkleber(t, teil, x + b - 76, OBEN + 82, 128, 0, nah)
                t.text(x + 26, OBEN + 44, gross(teil), 27, art="titel")
                t.text(x + 24, OBEN + 140, f"{wert * 100:.0f} %", 60,
                       "rot" if schlecht else "tinte", art="zahl")
                self.stufen(t, x + 26, OBEN + 186, b - 52, 10,
                            max(round(wert * 10), wert > 0),
                            "rot" if schlecht else "tinte", 14)
                t.rect(x + 26, OBEN + 226, b - 52, 50, "knopf" if hier and kosten
                       else "feld", r=4)
                t.text(x + b / 2, OBEN + 251, euro(kosten) if kosten else
                       "Wie neu", 22, "knopftext" if hier and kosten else "grau",
                       "m", "zahl")
        y, gesamt = OBEN + 314, sum(map(s.kosten_teil, leben.TEILE))
        if hier:
            self.knopf(t, LINKS, y, 713, f"Alles warten: {euro(gesamt)}",
                       lambda: s.warten(list(leben.TEILE)), bool(gesamt), 76,
                       "akzent", "werkzeug", hilfe="Danach ist alles wie neu.")
        else:
            self.knopf(t, LINKS, y, 713, "Route beenden" if s.navi else
                       "Route zum Mechaniker", s.zum_mechaniker,
                       bool(s.werkstaetten), 76, symbol="navi",
                       hilfe="Es sind noch keine Mechaniker gesetzt." if not
                       s.werkstaetten else "Dort wird alles repariert.")
        darf = bool(s.haken or (s.werkstaetten and s.pos and not hier
                                and s.braucht_hilfe()))
        self.knopf(t, LINKS + 727, y, 713, "Abschleppwagen abbestellen"
                   if s.haken else f"Abschleppen: {euro(s.wagen_preis())}",
                   s.wagen_rufen, darf, 76, symbol="abschleppdienst",
                   hilfe="Kommt, wenn dein Auto nicht mehr kann. Danach ist "
                   "alles repariert.")
        self.tankfeld(t, LINKS, y + 90, 1076, UNTEN - y - 90)
        x, h = LINKS + 1090.5, (UNTEN - y - 90 - 14) / 2
        zapf = s.an_tankstelle()
        self.knopf(t, x, y + 90, b, f"Kanister: {euro(leben.KANISTER_PREIS)}",
                   s.kanister_kaufen, zapf and s.kanister < 2, h,
                   symbol="kanister", hilfe="Höchstens zwei Kanister passen "
                   "rein." if zapf else "Kanister gibt es an der Tankstelle.")
        self.knopf(t, x, y + 104 + h, b, f"Kanister nutzen: {s.kanister}",
                   s.kanister_nutzen, bool(s.kanister), h, symbol="tank",
                   hilfe="Füllt 40 % Sprit nach.")

    def tankfeld(self, t, x, y, b, h):
        s, e = self.spiel, self.spiel.einheit
        knapp, station = s.tank < SCHLECHT, s.station_nah()
        with self.kachel(t, x, y, b, h, s.zur_tankstelle, tut="Route starten",
                         aktiv=bool(station), hilfe="Route zur nächsten "
                         "Tankstelle." if station else "Es sind noch keine "
                         "Tankstellen gesetzt.") as nah:
            self.aufkleber(t, "Tankstelle", x + b - 136, y + h / 2, 214, 0, nah)
            t.text(x + 28, y + 42, "TANK", 29, art="titel")
            t.text(x + 26, y + 104, e.tank(s.tank), 54, "rot" if knapp else
                   "tinte", art="zahl")
            t.text(x + 770, y + 104, f"reicht {e.km(s.reichweite()):.0f} "
                   f"{e.weit}", 24, "grau", "r")
            self.stufen(t, x + 28, y + 142, 742, 20, round(s.tank * 20),
                        "rot" if knapp else "tinte", 20)
            t.text(x + 28, y + h - 32, "Preis heute: "
                   + e.spritpreis(s.spritpreis(station)) if station
                   else "Noch keine Tankstelle in der Karte", 20, "grau")

    # ---------- Sammlung ----------
    def wagen_nennen(self, nummer):
        self.wagen = nummer
        self.netzdaten["auto"] = self.spiel.sammlung[nummer]["name"]
        self.tippen("auto")

    def sammlung(self, t):
        s = self.spiel
        autos = sorted(s.sammlung.items(), key=lambda a: -a[1]["meter"])
        if not autos:
            with self.kachel(t, LINKS, OBEN, RECHTS - LINKS, 300, farbe=None):
                self.bunt(t, LINKS, OBEN, RECHTS - LINKS, 300, "akzent")
                self.aufkleber(t, "schluessel", RECHTS - 190, OBEN + 150, 250)
                t.text(LINKS + 48, OBEN + 120, "NOCH LEER", 60, "auf_akzent",
                       art="titel")
                t.text(LINKS + 50, OBEN + 184, "Jedes Auto, das du fährst, "
                       "erscheint hier.", 27, "auf_akzent")
            return
        b, h, weit = 470, 196, s.einheit
        for i, (nummer, a) in enumerate(autos[:9]):
            x, y = LINKS + i % 3 * (b + 15), OBEN + i // 3 * (h + 14)
            stufe = s.auto_stufe(a)
            tippt = self.feld == "auto" and self.wagen == nummer
            with self.kachel(t, x, y, b, h, lambda n=nummer: self.wagen_nennen(n),
                             name=f"auto{nummer}", tut="Umbenennen",
                             hilfe="Gib deinem Auto einen eigenen Namen."):
                self.plakette(t, x + 24, y + 22, 40, a["pi"])
                if str(s.auto) == nummer:
                    self.marke(t, x + b - 22, y + 42, "Aktuell", anker="r")
                name = (self.eingabe_text("auto") if tippt
                        else self.wagen_name(nummer))
                t.text(x + 24, y + 92, name, 25, "akzent" if tippt else "tinte",
                       art="fett", platz=b - 48)
                fahrten = a["fahrten"]
                antrieb = fahrt.ANTRIEB[max(0, min(2, a["antrieb"]))]
                t.text(x + 24, y + 122, f"{antrieb}, {fahrten} Lieferung"
                       f"{'en' * (fahrten != 1)}, "
                       f"{zahl(weit.km(a['meter'] / 1000))} {weit.weit}", 18,
                       "grau", platz=b - 48)
                self.stufen(t, x + 24, y + 156, b - 150, len(fahrt.AUTO_STUFEN),
                            stufe, h=12)
                t.text(x + b - 24, y + 162, f"+{stufe * 2} %", 24, anker="r",
                       art="zahl")

    # ---------- Lizenzen ----------
    def lizenzen(self, t):
        s, v2 = self.spiel, pro.v2
        voll, b = s.stufe >= len(v2.PREIS), 470
        _, a = self.mein_wagen()
        with self.kachel(t, LINKS, OBEN, 955, 250):
            t.text(LINKS + 32, OBEN + 48, "DU DARFST FAHREN BIS", 24, "grau",
                   art="titel")
            self.plakette(t, LINKS + 32, OBEN + 78, 64, v2.PI_LIMIT[s.stufe])
            t.text(LINKS + 232, OBEN + 110, f"{s.lizenz_lohn():.2f}-facher Lohn"
                   .replace(".", sprache.komma), 27, art="fett")
            self.leiter(t, LINKS + 32, OBEN + 182, 891, a and a["pi"], h=20)
        x = LINKS + 970
        ab, preis = (0, 0) if voll else (v2.AB_LEVEL[s.stufe],
                                         v2.PREIS[s.stufe])
        with self.kachel(t, x, OBEN, b, 250, None if voll else s.kaufen, None,
                         aktiv=s.level() >= ab and s.konto >= preis,
                         tut="Kaufen", hilfe="Stärkere Autos, bessere Aufträge, "
                         "mehr Lohn.") as nah:
            self.bunt(t, x, OBEN, b, 250, "akzent")
            self.aufkleber(t, "Lizenz", x + b - 104, OBEN + 122, 178, 6, nah)
            if voll:
                t.text(x + 30, OBEN + 60, "ALLE LIZENZEN", 34, "auf_akzent",
                       art="titel")
                t.text(x + 30, OBEN + 106, "Du darfst jedes Auto fahren.", 21,
                       "auf_akzent")
            else:
                t.text(x + 30, OBEN + 46, "Nächste Lizenz", 21, "auf_akzent")
                self.plakette(t, x + 30, OBEN + 72, 54, v2.PI_LIMIT[s.stufe + 1])
                t.text(x + 30, OBEN + 170, euro(preis), 34, "auf_akzent",
                       art="zahl")
                t.text(x + 30, OBEN + 214, f"Ab Level {ab}" if s.level() < ab
                       else "Bereit zum Kaufen" if s.konto >= preis else
                       f"Es fehlen {euro(preis - s.konto)}", 20, "auf_akzent",
                       art="fett")
        self.lizenz_reihe(t)

    def lizenz_reihe(self, t):
        """Alle zehn Lizenzen als Karten."""
        s, v2 = self.spiel, pro.v2
        b, h = (RECHTS - LINKS - 4 * 14) / 5, (UNTEN - OBEN - 264 - 14) / 2
        for i, grenze in enumerate(v2.PI_LIMIT):
            x, y = LINKS + i % 5 * (b + 14), OBEN + 264 + i // 5 * (h + 14)
            da = i <= s.stufe
            name, _, farbe, tinte = kurier_klasse.klasse(min(grenze, 998))
            hilfe = ("Diese Lizenz hast du schon." if da else
                     f"Kostet {euro(v2.PREIS[i - 1])}, ab Level "
                     f"{v2.AB_LEVEL[i - 1]}.")
            with self.kachel(t, x, y, b, h, schauen, hilfe=hilfe):
                if da:
                    t.rect(x, y, b, h, farbe, r=6)
                    t.muster("streifen", x, y, b, h, 60, tinte, 0.09, 6)
                t.text(x + 24, y + h / 2 - 14, name, 72, tinte if da else "leise",
                       art="titel")
                t.text(x + b - 24, y + 44, grenze, 40, tinte if da else "matt",
                       "r", "zahl")
                if da:
                    t.symbol("haken_kreis", x + b - 42, y + h - 40, 40, tinte)
                else:
                    t.symbol("schloss", x + b - 42, y + h - 40, 32, "matt")
                    t.text(x + 24, y + h - 34, f"Level {v2.AB_LEVEL[i - 1]}", 19,
                           "grau")
