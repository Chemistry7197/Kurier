"""Bausteine für HUD und Menü: Fläche, Fokus, Kacheln, Knöpfe, Balken.

Farben sind Rollen aus kurier_thema.py ("kachel", "tinte" ...) oder "#rrggbb".
"""
import math
import re
import time
from contextlib import contextmanager
from dataclasses import dataclass

import kurier_sprache as sprache
import kurier_stil as stil
from kurier_stil import SCHWARZ, WEISS

# So stehen lange Tastennamen auf der Kappe
KAPPEN = {"Hoch": "↑", "Runter": "↓", "Links": "←", "Rechts": "→",
          "Bild auf": "Bild ↑", "Bild ab": "Bild ↓"}
TASTE = re.compile("⟦(.+?)⟧")  # im Text: wird als Taste gezeichnet
# Wie breit eine Wiederholung ist
MUSTER = {"paket": 150, "punkte": 18, "streifen": 64, "pfeile": 84, "wellen": 70}


def schauen():
    """Aktion für Kacheln, die man nur ansieht: wählbar, aber ohne Enter."""


class Flaeche:
    """Rechnet Einheiten in Bildpunkte um und kennt die Farben des Themas.

    Im Menü ist die Fläche 1600 x 900 groß, im HUD so groß wie bei 1080p.
    """

    def __init__(self, st, f, ox, oy, farben):
        self.st, self.f, self.ox, self.oy, self.farben = st, f, ox, oy, farben

    def farbe(self, name, alpha=1.0):
        """Rolle oder feste Farbe -> (Farbe, Deckkraft)."""
        wert = self.farben.get(name, name)
        return (wert[0], wert[1] * alpha) if isinstance(wert, tuple) else (
            wert, alpha)

    def x(self, x):
        return self.ox + x * self.f

    def y(self, y):
        return self.oy + y * self.f

    def punkte(self, liste):
        return [(self.x(x), self.y(y)) for x, y in liste]

    # ---------- Formen ----------
    def rect(self, x, y, b, h, farbe, alpha=1.0, r=0, rand=None, breite=0):
        if farbe:
            farbe, alpha = self.farbe(farbe, alpha)
        rand = rand and self.farbe(rand)[0]
        self.st.rect(self.x(x), self.y(y), b * self.f, h * self.f, farbe, alpha,
                     min(r, h / 2, b / 2) * self.f, rand, breite * self.f)

    def verlauf(self, x, y, b, h, farbe, zweite, r=0, alpha=1.0, ende=None,
                richtung="schraeg"):
        self.st.verlauf(self.x(x), self.y(y), b * self.f, h * self.f,
                        self.farbe(farbe)[0], self.farbe(zweite)[0], r * self.f,
                        alpha, ende, richtung)

    def schein(self, x, y, r, farbe, alpha=1.0):
        self.st.schein(self.x(x), self.y(y), r * self.f, self.farbe(farbe)[0],
                       alpha)

    def poly(self, punkte, farbe, alpha=1.0):
        farbe, alpha = self.farbe(farbe, alpha)
        self.st.poly(self.punkte(punkte), farbe, alpha)

    def kreis(self, x, y, r, farbe, alpha=1.0, rand=None, breite=0):
        if farbe:
            farbe, alpha = self.farbe(farbe, alpha)
        self.st.kreis(self.x(x), self.y(y), r * self.f, farbe, alpha,
                      rand and self.farbe(rand)[0], breite * self.f)

    def linie(self, punkte, farbe, breite, alpha=1.0, rund=True):
        farbe, alpha = self.farbe(farbe, alpha)
        self.st.linie(self.punkte(punkte), farbe, breite * self.f, alpha, rund)

    # ---------- Text ----------
    def breite(self, inhalt, groesse, art="text"):
        inhalt = sprache.t(inhalt)
        if TASTE.search(inhalt):
            return sum(self.kappe_breite(teil, groesse * 0.9) if i % 2
                       else self.breite(sprache.Fertig(teil), groesse, art)
                       for i, teil in enumerate(TASTE.split(inhalt)))
        return self.st.breite(inhalt, groesse * self.f, art) / self.f

    def text(self, x, y, inhalt, groesse, farbe="tinte", anker="l", art="text",
             alpha=1.0, platz=0, schatten=False):
        """platz = höchstens so breit, sonst kleiner und zuletzt gekürzt."""
        inhalt = sprache.t(inhalt if isinstance(inhalt, str) else str(inhalt))
        if platz and self.breite(inhalt, groesse, art) > platz:
            kleiner = stil.passend(self, inhalt, groesse, platz, art,
                                   groesse * 0.76)
            groesse = math.floor(kleiner * self.f) / self.f  # ganze Bildpunkte
            inhalt = stil.kuerzen(self, inhalt, groesse, platz, art)
        if groesse * self.f < 1:  # ploppt gerade erst auf
            return
        farbe, alpha = self.farbe(farbe, alpha)
        if TASTE.search(inhalt):
            x -= self.breite(inhalt, groesse, art) * {"l": 0, "m": 0.5, "r": 1}[anker]
            for i, teil in enumerate(TASTE.split(inhalt)):
                if i % 2:
                    x += self.kappe(x, y, teil, groesse * 0.9, farbe,
                                    stil.auf(farbe), alpha)
                elif teil:
                    teil = sprache.Fertig(teil)
                    self.text(x, y, teil, groesse, farbe, "l", art, alpha, 0,
                              schatten)
                    x += self.breite(teil, groesse, art)
            return
        self.st.text(self.x(x), self.y(y), inhalt, groesse * self.f, farbe,
                     anker, art, alpha, schatten)

    # ---------- Tasten ----------
    def kappe_breite(self, name, g=22):
        name = KAPPEN.get(name, name)
        return max(g * 1.5, self.breite(name, g * 0.74, "fett") + g * 0.8)

    def kappe(self, x, y, name, g=22, farbe=WEISS, tinte=SCHWARZ, alpha=1.0):
        """Taste wie auf der Tastatur, y ist die Mitte. Gibt die Breite zurück."""
        b, name = self.kappe_breite(name, g), KAPPEN.get(name, name)
        kante = WEISS if stil.auf(farbe) == WEISS else "#000000"
        self.rect(x, y - g * 0.75, b, g * 1.5, farbe, alpha, r=g * 0.24)
        self.rect(x, y + g * 0.51, b, g * 0.24, kante, 0.24 * alpha, r=g * 0.12)
        self.text(x + b / 2, y - g * 0.09, name, g * 0.74, tinte, "m", "fett",
                  alpha)
        return b

    def absatz(self, x, y, inhalt, groesse, breite, farbe="grau", zeile=1.4,
               art="text", hoechstens=99, alpha=1.0):
        """Mehrzeiliger Text, gibt die Höhe der nächsten Zeile zurück."""
        zeilen = stil.umbruch(self, inhalt, groesse, breite, art)
        if len(zeilen) > hoechstens:
            zeilen = zeilen[:hoechstens]
            zeilen[-1] = stil.kuerzen(
                self, sprache.Fertig(zeilen[-1] + " …"), groesse, breite, art)
        for i, text in enumerate(zeilen):
            self.text(x, y + i * groesse * zeile, text, groesse, farbe, art=art,
                      alpha=alpha)
        return y + len(zeilen) * groesse * zeile

    # ---------- Bilder ----------
    def bild(self, name, x, y, b, h=None, alpha=1.0, fenster=None, dreh=0):
        if fenster:
            fx, fy, fb, fh, r = fenster
            fenster = (self.x(fx), self.y(fy), fb * self.f, fh * self.f,
                       r * self.f)
        self.st.bild(name, self.x(x), self.y(y), b * self.f, h and h * self.f,
                     alpha, fenster, dreh)

    def symbol(self, name, x, y, g, farbe="tinte", alpha=1.0, dreh=0, h=None):
        farbe, alpha = self.farbe(farbe, alpha)
        self.st.symbol(name, self.x(x), self.y(y), g * self.f, farbe, alpha,
                       dreh, h and h * self.f)

    def muster(self, name, x, y, b, h, g, farbe, alpha=1.0, r=0, versatz=(0, 0)):
        farbe, alpha = self.farbe(farbe, alpha)
        self.st.muster(name, self.x(x), self.y(y), b * self.f, h * self.f,
                       g * self.f, farbe, alpha, versatz, r * self.f)

    def ebene(self, x=0.0, y=0.0, faktor=1.0, dx=0.0, dy=0.0, alpha=1.0):
        return self.st.ebene(self.x(x), self.y(y), faktor, dx * self.f,
                             dy * self.f, alpha)


@dataclass
class Zone:
    """Feld zum Anklicken, die Pfeiltasten springen von Zone zu Zone."""
    name: str
    x: float
    y: float
    b: float
    h: float
    aktion: object = None  # Klick oder Enter
    wert: object = None  # f(-1 oder 1): links und rechts ändern einen Wert
    ziehen: object = None  # f(x, y): Maus gedrückt halten, z. B. Farbregler
    hilfe: str = ""  # Erklärung unten im Bild
    tut: str = "Auswählen"  # steht neben der Enter-Taste
    aktiv: bool = True
    rund: float = 6

    def trifft(self, x, y):
        return self.x <= x <= self.x + self.b and self.y <= y <= self.y + self.h

    def mitte(self):
        return self.x + self.b / 2, self.y + self.h / 2


class Bausteine:
    """Unterste Schicht der Klasse Design."""

    def __init__(self):
        self.zonen, self.kopffelder = [], []
        self.fokus, self.fokus_ort = None, (0.0, 0.0)
        self.glut = {}  # Zone -> 0 bis 1, wie stark sie hervorgehoben ist
        self.rahmen = None  # wo der Auswahlrahmen gerade ist
        self.seit = 0.0  # seit wann die Seite offen ist
        self.nummer = 0  # wievielte Kachel gerade gezeichnet wird
        self.jetzt, self.dt = time.time(), 0.016

    # im Hauptprogramm mit kurier_ton.py verbunden
    @staticmethod
    def ton(name):
        pass

    def neues_bild(self):
        """Am Anfang jedes Bildes: Zeit messen, Zonen leeren."""
        jetzt = time.time()
        self.dt = max(0.001, min(0.1, jetzt - self.jetzt))
        self.jetzt, self.nummer = jetzt, 0
        self.zonen, self.kopffelder = [], []

    # ---------- Fokus ----------
    def zone(self, x, y, b, h, aktion=None, name=None, **mehr):
        """Zone anmelden. Gibt zurück, wie stark sie hervorgehoben ist (0-1)."""
        name = name or f"{x:.0f}|{y:.0f}"
        self.zonen.append(Zone(name, x, y, b, h, aktion, **mehr))
        ziel = 1.0 if name == self.fokus else 0.0
        alt = self.glut.get(name, 0.0)
        self.glut[name] = alt + (ziel - alt) * min(1.0, self.dt * 18)
        return self.glut[name]

    def gewaehlt(self):
        return next((z for z in self.zonen if z.name == self.fokus), None)

    def fokus_setzen(self, zone, leise=False):
        if zone.name != self.fokus and not leise:
            self.ton("tick")
        self.fokus, self.fokus_ort = zone.name, zone.mitte()

    def fokus_pruefen(self):
        """Ist die gewählte Zone weg, nimmt der Fokus die nächste daneben."""
        zone = self.gewaehlt()
        if zone:
            self.fokus_ort = zone.mitte()
        elif self.zonen:
            nah = min(self.zonen, key=lambda z: math.dist(z.mitte(),
                                                          self.fokus_ort))
            self.fokus_setzen(nah, True)

    def bewegen(self, dx, dy):
        """Pfeiltaste: zur nächsten Zone in dieser Richtung springen."""
        alt = self.gewaehlt()
        if not alt:
            return
        if dx and alt.wert:
            alt.wert(dx)
            self.ton("wert")
            return
        beste, weite = None, 1e9
        for z in self.zonen:
            if z is alt:
                continue
            (zx, zy), (ax, ay) = z.mitte(), alt.mitte()
            if dx:
                davor = zx - alt.x - alt.b if dx > 0 else alt.x - zx
                weg = z.x - alt.x - alt.b if dx > 0 else alt.x - z.x - z.b
                quer = max(z.y - alt.y - alt.h, alt.y - z.y - z.h)
                mitte = abs(zy - ay)
            else:
                davor = zy - alt.y - alt.h if dy > 0 else alt.y - zy
                weg = z.y - alt.y - alt.h if dy > 0 else alt.y - z.y - z.h
                quer = max(z.x - alt.x - alt.b, alt.x - z.x - z.b)
                mitte = abs(zx - ax)
            if davor < 0:  # liegt nicht in dieser Richtung
                continue
            # überlappt die Zone, zählt nur der Weg, sonst auch das Danebenliegen
            strecke = max(0.0, weg) + max(0.0, quer) * 2.5 + mitte * 0.12
            if strecke < weite:
                beste, weite = z, strecke
        if beste:
            self.fokus_setzen(beste)

    def ausloesen(self, zone=None):
        """Enter oder Klick auf eine Zone."""
        zone = zone or self.gewaehlt()
        if not zone or zone.aktion is schauen:
            return
        if zone.aktion:
            self.ton("ok" if zone.aktiv else "nein")
            zone.aktion()
        elif zone.wert:
            self.ton("wert")
            zone.wert(1)

    def rahmen_zeigen(self, t):
        """Der Auswahlrahmen gleitet von Zone zu Zone."""
        zone = self.gewaehlt()
        if not zone:
            self.rahmen = None
            return
        ziel = zone.x, zone.y, zone.b, zone.h
        if self.rahmen is None or self.jetzt - self.seit < 0.06:
            self.rahmen = ziel
        tempo = min(1.0, self.dt * 24)
        self.rahmen = tuple(a + (b - a) * tempo
                            for a, b in zip(self.rahmen, ziel))
        x, y, b, h = self.rahmen
        dx, dy = 7 + b * 0.008, 7 + h * 0.008
        t.rect(x - dx, y - dy, b + 2 * dx, h + 2 * dy, None, r=zone.rund + 6,
               rand="akzent", breite=5)

    # ---------- Kacheln und Knöpfe ----------
    def auftritt(self, schritt=0.018, dauer=0.24):
        """Jede Kachel kommt ein kleines bisschen nach der vorigen."""
        self.nummer += 1
        start = self.seit + min(self.nummer, 16) * schritt
        return stil.sanft(stil.ablauf(self.jetzt, start, dauer))

    @contextmanager
    def kachel(self, t, x, y, b, h, aktion=None, farbe="kachel", r=6, **zone):
        """Fläche, auf der der Inhalt mit wächst, wenn sie gewählt ist."""
        nah = (self.zone(x, y, b, h, aktion, rund=r, **zone)
               if aktion or zone.get("wert") else 0.0)
        rein = self.auftritt()
        gross = 1 + nah * min(0.05, 11 / max(b, h))
        with t.ebene(x + b / 2, y + h / 2, gross, 0, (1 - rein) * 26, rein):
            if nah > 0.02:  # weicher Schatten
                for weit, deckung in ((14, 0.05), (9, 0.07), (4, 0.10)):
                    t.rect(x - weit, y - weit + 9, b + 2 * weit, h + 2 * weit,
                           "#000000", deckung * nah, r + weit)
            if farbe:
                t.rect(x, y, b, h, farbe, r=r)
            yield nah

    def bunt(self, t, x, y, b, h, farbe, muster="paket", r=6):
        """Farbige Kachel mit einem zarten Muster."""
        farbe = t.farbe(farbe)[0]
        t.rect(x, y, b, h, farbe, r=r)
        hell = stil.auf(farbe) == WEISS
        t.muster(muster, x, y, b, h, MUSTER[muster], WEISS if hell else SCHWARZ,
                 0.10 if hell else 0.075, r)

    def knopf(self, t, x, y, b, text, aktion, aktiv=True, h=54, art="knopf",
              symbol=None, **zone):
        """art: "knopf" schwarz, "hell" für Bilder, "akzent" für das Wichtigste."""
        farbe, tinte = {"knopf": ("knopf", "knopftext"), "hell": (WEISS, SCHWARZ),
                        "akzent": ("akzent", "auf_akzent")}[art]
        if not aktiv:
            farbe, tinte = "leise", "matt"
            if art == "hell":
                farbe, tinte = "#3a3d45", "#a9aeb8"
        with self.kachel(t, x, y, b, h, aktion, farbe, 4, aktiv=aktiv, **zone):
            text, g = stil.gross(text), min(23, h * 0.40)
            platz = b - 28 - (g * 1.7 if symbol else 0)
            g = stil.passend(t, text, g, platz, "titel", g * 0.6)
            breit = t.breite(text, g, "titel")
            links = x + (b - breit) / 2 + (g * 0.85 if symbol else 0)
            if symbol:
                t.symbol(symbol, links - g * 1.0, y + h / 2, g * 1.35, tinte)
            t.text(links, y + h / 2, text, g, tinte, art="titel")

    # ---------- Anzeigen ----------
    def balken(self, t, x, y, b, anteil, farbe="akzent", h=10, grund="leise",
               deckung=1.0):
        t.rect(x, y, b, h, grund, deckung, r=2)
        if anteil > 0:
            t.rect(x, y, max(4, b * min(1.0, anteil)), h, farbe, r=2)

    def stufen(self, t, x, y, b, anzahl, voll, farbe="akzent", h=10,
               grund="leise", deckung=1.0):
        """Balken aus einzelnen Feldern."""
        breit = (b - 4 * (anzahl - 1)) / anzahl
        for n in range(anzahl):
            da = n < voll
            t.rect(x + n * (breit + 4), y, breit, h, farbe if da else grund,
                   1.0 if da else deckung, r=2)

    def sterne(self, t, x, y, g, voll, anzahl=3, farbe="gold", grund="leise",
               deckung=1.0, abstand=2.3):
        for n in range(anzahl):
            da = n < voll
            t.poly(stil.stern(x + n * g * abstand, y, g), farbe if da else grund,
                   1.0 if da else deckung)

    def herzen(self, t, x, y, g, voll, anzahl=5, farbe="akzent", grund="leise"):
        for n in range(anzahl):
            t.symbol("herz", x + n * g * 1.18, y, g, farbe if n < voll else grund)

    def geschafft(self, t, x, y, b, h=34, text="Geschafft"):
        """Grüner Streifen mit Haken unten auf einer fertigen Kachel."""
        t.rect(x, y, b, h, "gruen", r=4)
        text = stil.gross(text)
        breit = t.breite(text, 18, "titel")
        t.symbol("haken", x + b / 2 - breit / 2 - 10, y + h / 2, 22, WEISS)
        t.text(x + b / 2 + 12, y + h / 2, text, 18, WEISS, "m", "titel")

    def marke(self, t, x, y, text, farbe="akzent", g=17, anker="l"):
        """Kleines farbiges Schild, z. B. „NEU“. Gibt die Breite zurück."""
        text, farbe = stil.gross(text), t.farbe(farbe)[0]
        b = t.breite(text, g, "titel") + g * 1.1
        x -= b if anker == "r" else 0
        t.rect(x, y - g * 0.82, b, g * 1.64, farbe, r=3)
        t.text(x + b / 2, y, text, g, stil.auf(farbe), "m", "titel")
        return b

