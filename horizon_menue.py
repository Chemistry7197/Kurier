"""Rahmen vom Menü: Leiste, Reiter, Seiten, Fußzeile, Dialoge und Eingaben.

Welche Seiten es gibt, steht in horizon_design.py.
"""
import time

import kurier_pfade
import kurier_stil as stil
import kurier_thema
from horizon_basis import Flaeche, schauen
from horizon_figuren import Figuren
from kurier_stil import SCHWARZ, WEISS, euro

AUF_DAUER, ZU_DAUER = 0.24, 0.16  # Sekunden
LINKS, RECHTS, OBEN, UNTEN = 80, 1520, 172, 800  # Platz für den Inhalt
LUECKE = 14
SPALTE = (RECHTS - LINKS - 3 * LUECKE) / 4  # vier Spalten
REIHE = (UNTEN - OBEN - 2 * LUECKE) / 3  # drei Reihen


def raster(spalte, reihe, breit=1, hoch=1):
    """Lage einer Kachel: (x, y, Breite, Höhe)."""
    return (LINKS + spalte * (SPALTE + LUECKE), OBEN + reihe * (REIHE + LUECKE),
            breit * SPALTE + (breit - 1) * LUECKE,
            hoch * REIHE + (hoch - 1) * LUECKE)


class Menue(Figuren):
    """Dritte Schicht der Klasse Design."""

    REITER, HUBS, SEITEN = [], [], {}  # füllt horizon_design.py

    def __init__(self):
        super().__init__()
        self.offen, self.offen_seit, self.zu_seit = False, 0.0, None
        self.wahl = False  # Startbildschirm mit Solo und Multiplayer
        self.reiter = 0
        self.pfad = []  # offene Seiten, die letzte ist zu sehen
        self.unter = {}  # Seite -> gewählte Unterseite
        self.gemerkt = {}  # Seite -> wo der Fokus zuletzt war
        self.richtung = 0  # aus welcher Richtung die Seite hereinkommt
        self.frage = None  # Dialog: (Titel, Text, [(Knopf, Aktion)])
        self.feld = None  # Textfeld, in das gerade getippt wird
        self.zug = None  # Regler, den die Maus gerade zieht
        self.blatt = None  # letzte Fläche, für die Maus
        self.geld = float(self.spiel.konto)
        self.meldung, self.meldung_seit = "", 0.0

    # ---------- Farben ----------
    @property
    def akzent(self):
        opt = self.spiel.opt
        if opt["thema"] == "eigen":
            return kurier_thema.akzent(opt["eigen"])
        return opt["farbe"]

    def farbthema(self, name=None):
        name = name or self.spiel.opt["thema"]
        if name == "eigen":
            thema = kurier_thema.eigenes(self.spiel.opt["eigen"])
        else:
            thema = kurier_thema.FERTIG[name]
        return {**thema, "akzent": self.akzent, "hg_flach": thema["hg"][0],
                "auf_akzent": stil.auf(self.akzent)}

    # ---------- Öffnen, Blättern, Zurück ----------
    def umschalten(self):
        if self.offen and self.zu_seit is None:
            self.schliessen()
            return
        self.offen, self.offen_seit, self.zu_seit = True, time.time(), None
        self.wahl, self.frage = False, None
        self.neue_seite(0)
        self.ton("auf")

    def schliessen(self):
        """Startet die Bewegung, das Hauptprogramm macht das Fenster danach zu."""
        if self.offen and self.zu_seit is None:
            self.zu_seit = time.time()
            self.feld = self.spiel.tasten.fange = None
            self.ton("zu")

    def zu_fertig(self):
        """Ist die Schließbewegung vorbei, ist das Menü wirklich zu."""
        if self.zu_seit is not None and time.time() - self.zu_seit > ZU_DAUER:
            self.offen, self.zu_seit, self.wahl = False, None, False

    @property
    def seite(self):
        """Name der offenen Seite, auf der obersten Ebene der Reiter."""
        return self.pfad[-1] if self.pfad else self.REITER[self.reiter]

    @property
    def unterseite(self):
        return self.unter.get(self.seite, 0)

    def neue_seite(self, richtung):
        self.seit, self.richtung = time.time(), richtung
        self.fokus, self.glut, self.rahmen = self.gemerkt.get(self.seite), {}, None
        self.fokus_ort = (LINKS, OBEN)
        self.feld = self.spiel.tasten.fange = None

    def erster_fokus(self):
        """Womit eine Seite beim ersten Öffnen beginnt, sonst links oben."""
        s = self.spiel
        return {"Story": f"kapitel{min(s.kapitel, 9)}", "Jobbörse": "job0",
                "Titel": f"titel{s.titel}", "Navigation": "ziel0"}.get(self.seite)

    def merken(self):
        self.gemerkt[self.seite] = self.fokus

    def oeffnen(self, seite, unter=None):
        self.merken()
        self.pfad.append(seite)
        if unter is not None:
            self.unter[seite] = unter
        self.neue_seite(1)
        self.ton("seite")

    def zurueck(self):
        """Eine Ebene zurück, ganz oben schließt das Menü."""
        if self.feld or self.spiel.tasten.fange:
            self.feld = self.spiel.tasten.fange = None
        elif self.frage:
            self.frage = None
            self.neue_seite(0)
            self.ton("zurueck")
        elif self.pfad:
            self.pfad.pop()
            self.neue_seite(-1)
            self.ton("zurueck")
        else:
            self.schliessen()

    def waehle_reiter(self, nummer):
        self.merken()
        richtung = 1 if nummer > self.reiter else -1
        self.reiter, self.pfad = nummer % len(self.REITER), []
        self.neue_seite(richtung)
        self.ton("reiter")

    def waehle_unter(self, nummer):
        namen = self.SEITEN[self.seite][1]
        richtung = 1 if nummer > self.unterseite else -1
        self.unter[self.seite] = nummer % len(namen)
        self.neue_seite(richtung)
        self.ton("reiter")

    def blaettern(self, schritt):
        """Bild auf und Bild ab: nächster Reiter oder nächste Unterseite."""
        if self.wahl or self.frage:
            return
        if not self.pfad:
            self.waehle_reiter(self.reiter + schritt)
        elif self.SEITEN[self.seite][1]:
            self.waehle_unter(self.unterseite + schritt)

    def fragen(self, titel, text, ja, aktion):
        """Dialog in der Bildmitte. Erst der Knopf führt die Aktion aus."""
        def los():
            self.frage = None
            self.neue_seite(0)
            aktion()

        self.frage = titel, text, [(ja, los), ("Nein", self.zurueck)]
        self.merken()
        self.fokus, self.seit = "frage1", time.time()  # „Nein“ ist gewählt

    # ---------- Maus und Tastatur ----------
    def enter(self):
        self.ausloesen()

    def ort(self, x, y):
        """Bildpunkte -> Einheiten der Menüfläche."""
        t = self.blatt
        return ((x - t.ox) / t.f, (y - t.oy) / t.f) if t else (-1, -1)

    def treffer(self, x, y):
        x, y = self.ort(x, y)
        return next((z for z in reversed(self.zonen) if z.trifft(x, y)), None)

    def klick(self, x, y):
        self.feld = self.spiel.tasten.fange = None
        mx, my = self.ort(x, y)
        for fx, fy, b, h, aktion in reversed(self.kopffelder):
            if fx <= mx <= fx + b and fy <= my <= fy + h:
                aktion()
                return
        zone = self.treffer(x, y)
        if not zone:
            return
        self.fokus_setzen(zone, True)
        if zone.ziehen:
            self.zug = zone.ziehen
            self.zug(*self.ort(x, y))
        else:
            self.ausloesen(zone)

    def ziehen(self, x, y):
        """Maus bewegt sich: Regler ziehen oder die Kachel darunter wählen."""
        if self.zug:
            self.zug(*self.ort(x, y))
            return
        zone = self.treffer(x, y)
        if zone and not self.feld:
            self.fokus_setzen(zone)

    # ---------- Zeichnen ----------
    def grund(self, st, W, H, thema):
        """Hintergrund: Farbe mit langsam wanderndem Paketmuster."""
        art = self.spiel.opt["thema"]
        farbe, deckung = thema["muster"]
        weg = self.jetzt * 9 * H / 900 if self.spiel.opt["bewegung"] else 0.0
        g = 300 * H / 900
        versatz = weg % g, (weg * 0.35) % (g * 0.866)
        if art == "glas" and st.blick(0, 0, W, H):
            st.rect(0, 0, W, H, thema["hg"][0], 0.42)
            return
        if art == "eigen":
            st.verlauf(0, 0, W, H, *thema["hg"])
            st.muster("paket", 0, 0, W, H, g, farbe, deckung, versatz)
            return
        st.tapete("paket", 0, 0, W, H, g, thema["hg"][0], farbe, deckung, versatz)

    def menue(self, st, W, H):
        """Das ganze Menü, auf 1600 x 900 gedacht und mittig skaliert."""
        self.neues_bild()
        f = min(W / 1600, H / 900)
        thema = self.farbthema()
        rein = stil.sanft((self.jetzt - self.offen_seit) / AUF_DAUER)
        if self.zu_seit is not None:
            rein = 1 - stil.begrenzt((self.jetzt - self.zu_seit) / ZU_DAUER)
        st.deck = rein
        self.grund(st, W, H, thema)
        t = Flaeche(st, f, (W - 1600 * f) / 2, (H - 900 * f) / 2, thema)
        self.blatt = t
        if self.wahl:
            self.startbild(t, W / f, H / f)
        else:
            self.leiste(t, W / f)
            self.kopf(t)
            weg = 70 * self.richtung * (1 - stil.sanft(
                (self.jetzt - self.seit) / 0.26))
            with t.ebene(dx=weg, alpha=stil.sanft((self.jetzt - self.seit) / 0.2)):
                if self.pfad:
                    if self.fokus is None:
                        self.fokus = self.erster_fokus()
                    getattr(self, self.SEITEN[self.seite][0])(t)
                else:
                    getattr(self, "hub_" + self.HUBS[self.reiter])(t)
        if self.frage:
            self.dialog(t, W / f, H / f)
        self.fokus_pruefen()
        self.rahmen_zeigen(t)
        self.fusszeile(t)
        st.deck = 1.0

    def leiste(self, t, breit):
        """Ganz oben: Zeichen, Auto, Geld und Level."""
        s, y, h = self.spiel, 26, 58
        t.rect((1600 - breit) / 2, y, breit, h, "leiste")
        dunkel = stil.auf(t.farbe("tinte")[0]) == SCHWARZ
        t.bild("logo_dunkel" if dunkel else "logo_hell", LINKS - 6, y + 7, 197)
        # ---- rechts: Geld, Name und Level
        self.geld_zaehlen()
        geld = euro(round(self.geld))
        b = t.breite(geld, 27, "zahl") + 40
        t.rect(RECHTS - b, y, b + (breit - 1440) / 2, h, SCHWARZ)
        t.text(RECHTS, y + h / 2, geld, 27, WEISS, "r", "zahl")
        rechts = RECHTS - b - 24
        self.level_zeichen(t, rechts - 21, y + h / 2, 46)
        rechts -= 56
        name = self.netzdaten["name"]
        t.text(rechts, y + 19, name, 19, art="fett", anker="r")
        t.text(rechts, y + 41, self.titel_name(), 16, "grau", "r")
        rechts -= max(t.breite(name, 19, "fett"), t.breite(self.titel_name(), 16))
        # ---- links: dein Auto
        x = 306
        t.rect(x - 20, y + 14, 2, h - 28, "leise")
        nummer, auto = self.mein_wagen()
        if not auto:
            t.text(x, y + h / 2, "Noch kein Auto erkannt", 20, "grau")
            return
        x = self.plakette(t, x, y + 14, 30, auto["pi"]) + 16
        jahr = s.auto_original(nummer)[0]
        if jahr and not auto["name"]:
            t.text(x, y + h / 2, jahr, 20, "grau", art="fett")
            x += t.breite(str(jahr), 20, "fett") + 10
        t.text(x, y + h / 2, stil.gross(self.wagen_name(nummer)), 20, art="titel",
               platz=rechts - 30 - x)

    def geld_zaehlen(self):
        """Der Kontostand zählt weich hoch und runter."""
        self.geld += (self.spiel.konto - self.geld) * min(1.0, self.dt * 7)
        if abs(self.spiel.konto - self.geld) < 1:
            self.geld = float(self.spiel.konto)

    def level_zeichen(self, t, x, y, g, farbe="akzent", tinte="auf_akzent"):
        t.symbol("flamme_level", x, y, g, farbe)
        t.text(x, y, self.spiel.level(), g * 0.42, tinte, "m", "titel",
               platz=g * 0.66)

    def kopf(self, t):
        """Reiter oder, auf einer Seite, der Titel mit Unterseiten."""
        y = 127
        if not self.pfad:
            x = LINKS + self.blaetter_taste(t, LINKS, y, "Bild auf", -1) + 26
            for i, name in enumerate(self.REITER):
                x = self.reiter_wort(t, x, y, name, i == self.reiter,
                                     lambda i=i: self.waehle_reiter(i)) + 38
            self.blaetter_taste(t, x - 12, y, "Bild ab", 1)
            return
        name = self.seite
        t.rect(LINKS, y - 21, 42, 42, "auf", r=4)
        t.symbol("zurueck", LINKS + 21, y, 26, "hg_flach")
        self.klickfeld(LINKS, y - 21, 42, 42, self.zurueck)
        t.text(LINKS + 60, y, stil.gross(name), 34, "auf", art="titel")
        x = LINKS + 60 + t.breite(stil.gross(name), 34, "titel") + 46
        namen = self.SEITEN[name][1]
        if namen:
            x += self.blaetter_taste(t, x, y, "Bild auf", -1) + 22
            for i, wort in enumerate(namen):
                x = self.reiter_wort(t, x, y, wort, i == self.unterseite,
                                     lambda i=i: self.waehle_unter(i), 21) + 28
            self.blaetter_taste(t, x - 8, y, "Bild ab", 1)

    def klickfeld(self, x, y, b, h, aktion):
        """Nur für die Maus, die Pfeiltasten lassen dieses Feld aus."""
        self.kopffelder.append((x, y, b, h, aktion))

    def reiter_wort(self, t, x, y, wort, aktiv, aktion, g=25):
        wort = stil.gross(wort)
        b = t.breite(wort, g, "titel")
        t.text(x, y, wort, g, "auf" if aktiv else "auf_leise", art="titel",
               alpha=1.0 if aktiv else 0.78)
        if aktiv:
            weit = stil.sanft((self.jetzt - self.seit) / 0.2)
            t.rect(x + b / 2 * (1 - weit), y + 21, b * weit, 6, "akzent", r=1)
        self.klickfeld(x - 12, y - 26, b + 24, 56, aktion)
        return x + b

    def blaetter_taste(self, t, x, y, name, schritt):
        b = t.kappe(x, y, name, 20, t.farbe("auf")[0], t.farbe("hg_flach")[0])
        self.klickfeld(x - 6, y - 24, b + 12, 48, lambda: self.blaettern(schritt))
        return b

    def fusszeile(self, t):
        """Was die Tasten gerade tun, rechts die Erklärung zur Kachel."""
        zone = self.gewaehlt()
        tasten = []
        if zone and zone.wert:
            tasten.append((("Links", "Rechts"), "Ändern", zone.wert))
        if zone and zone.aktion and zone.aktion is not schauen:
            tasten.append((("Enter",), zone.tut, zone.aktion))
        tasten.append((("Esc",), "Zurück" if self.pfad or self.frage
                       else "Schließen", self.zurueck))
        x, y = LINKS, 848
        for namen, wort, aktion in tasten:
            breit = (sum(t.kappe_breite(n, 20) + 6 for n in namen)
                     + t.breite(wort, 20, "fett") + 36)
            t.rect(x, y - 23, breit, 46, "kachel", r=4)
            self.klickfeld(x, y - 23, breit, 46,
                           lambda a=aktion, z=zone: a(1) if z and a is z.wert
                           else a())
            px = x + 13
            for n in namen:
                px += t.kappe(px, y, n, 20, t.farbe("tinte")[0],
                              t.farbe("knopftext")[0]) + 6
            t.text(px + 4, y, wort, 20, art="fett")
            x += breit + 10
        self.merke_meldung(self.jetzt)
        frisch = self.jetzt - self.meldung_seit < 5
        text = self.meldung if frisch else zone.hilfe if zone else ""
        if text:
            b = min(RECHTS - x - 30, t.breite(text, 20, "fett") + 40)
            t.rect(RECHTS - b, y - 23, b, 46, SCHWARZ if frisch else "kachel", r=4)
            t.text(RECHTS - b / 2, y, text, 20, WEISS if frisch else "grau", "m",
                   "fett", platz=b - 30)
        t.text(RECHTS, 884, f"Kurier {kurier_pfade.VERSION}, inoffizielles "
               "Fanprojekt", 14, "auf_leise", "r", alpha=0.8)

    def merke_meldung(self, jetzt):
        if self.spiel.meldung != self.meldung:
            self.meldung, self.meldung_seit = self.spiel.meldung, jetzt

    def dialog(self, t, breit, hoch):
        """Frage in der Bildmitte, alles dahinter wird dunkel."""
        titel, text, knoepfe = self.frage
        self.zonen, self.kopffelder = [], []
        rein = stil.sanft((self.jetzt - self.seit) / 0.18)
        t.rect((1600 - breit) / 2, (900 - hoch) / 2, breit, hoch, "#000000",
               0.62 * rein)
        x, y, b, h = 430, 300, 740, 290
        with t.ebene(800, 450, 0.94 + 0.06 * rein, alpha=rein):
            t.rect(x, y, b, h, "kachel" if self.spiel.opt["thema"] != "glas"
                   else "#16181d", r=6)
            t.rect(x, y, b, 10, "akzent", r=0)
            t.text(x + 40, y + 66, stil.gross(titel), 36, art="titel",
                   platz=b - 80)
            t.absatz(x + 40, y + 120, text, 23, b - 80)
            for i, (wort, aktion) in enumerate(knoepfe):
                self.knopf(t, x + 40 + i * 336, y + h - 88, 324, wort, aktion,
                           art="akzent" if i == 0 else "knopf",
                           name=f"frage{i}")
