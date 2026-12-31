"""Einstellungen: Anzeige, Spiel, Design, Einheiten und Steuerung."""
import kurier_einheiten
import kurier_menu as km
import kurier_sprache as sprache
import kurier_stil as stil
import kurier_tasten
import kurier_thema
from horizon_menue import LINKS, OBEN, RECHTS, UNTEN
from kurier_stil import LIMETTE, NEBEL, SCHWARZ, WEISS, euro, gross

pro = km.pro
AN_AUS = ([True, False], ["An", "Aus"])
MAL = ([False, 1, 2, 3], ["Aus", "Einfach", "Zweifach", "Dreifach"])
# Schlüssel: (Name, Werte, Anzeigetexte, Erklärung)
ANZEIGE = {
    "sprache": ("Sprache", ["auto", *sprache.SPRACHEN],
                ["Wie Windows", *map(sprache.Fertig, sprache.SPRACHEN.values())],
                "Menü, HUD und alle Gespräche."),
    "groesse": ("HUD-Größe", [0.8, 1.0, 1.2], ["Klein", "Normal", "Groß"],
                "Wie groß Auftrag, Meldungen und Anzeigen beim Fahren sind."),
    "deckkraft": ("HUD-Deckkraft", [0.7, 0.85, 0.96], ["70 %", "85 %", "96 %"],
                  "Weniger Deckkraft lässt mehr vom Spiel durchscheinen."),
    "tafel": ("Auftragskarte", ["links", "mitte"], ["Oben links", "Oben Mitte"],
              "Wo beim Fahren Ziel, Zeit und Richtung stehen."),
    "kontostand": ("Geld und Level", ["kurz", "immer"],
                   ["Nur bei Änderung", "Immer"],
                   "Kurz einblenden, wenn sich etwas ändert, oder immer zeigen."),
    "ansagen": ("Abbiegehinweise", *AN_AUS,
                "Pfeil und Entfernung vor jeder Kreuzung auf deiner Route."),
    "aufgaben": ("Tagesaufgaben im HUD", *AN_AUS,
                 "Zeigt rechts die Aufgaben, solange du keinen Auftrag hast."),
    "funk": ("Funksprüche", *AN_AUS,
             "Kunden, Zentrale und Fahrgäste melden sich unterwegs."),
    "gebiete": ("Gebietsnamen", *AN_AUS,
                "Name und Ruf, wenn du in ein neues Gebiet fährst."),
    "tankuhr": ("Tankuhr", ["links", "oben", "aus"],
                ["Links am Tacho", "Über dem Tacho", "Aus"],
                "Wo die Tankuhr neben dem Tacho von Forza sitzt."),
    "ton": ("Töne", ["laut", "normal", "leise", "aus"],
            ["Laut", "Normal", "Leise", "Aus"],
            "Klicks im Menü, Geld, Sterne, Funk und Warnungen."),
    "bewegung": ("Bewegter Hintergrund", *AN_AUS,
                 "Das Paketmuster im Menü wandert langsam weiter."),
    "discord": ("Discord-Status", *AN_AUS,
                "Zeigt auf Discord dein Gebiet, deinen Auftrag und dein Auto."),
}
SPIEL = {
    "himmel": ("Nacht erkennen", ["auto", "hand"], ["Automatisch", "Von Hand"],
               "Automatisch misst Kurier die Helligkeit vom Himmel. Von Hand "
               "startest du die Nachtschicht selbst."),
    "sprit": ("Spritverbrauch", *MAL,
              "Wie schnell der Tank leer wird. Aus heißt: nie tanken."),
    "verschleiss": ("Verschleiß", *MAL,
                    "Wie schnell Reifen, Öl, Bremsen und Fahrwerk altern."),
    "schaden": ("Realistische Schäden", *AN_AUS,
                "Mit kaputten Teilen darfst du nur noch langsam fahren."),
    "pedal": ("Auto wirklich abbremsen", *AN_AUS,
              "Drückt bei Schäden deine Bremstaste. Von Forza nicht bestätigt, "
              "also auf eigenes Risiko."),
    "blitzer": ("Blitzer", *AN_AUS,
                "Zu schnell am Blitzer vorbei kostet Geld."),
    "polizei": ("Polizei und Räuber", *AN_AUS,
                "Verfolgungen, wenn du auffällst oder wertvolle Fracht hast."),
    "ereignisse": ("Zufallsereignisse", *AN_AUS,
                   "Verlorene Pakete und Eilaufträge unterwegs."),
    "fahrstil": ("Fahrstil-Wertung", *AN_AUS,
                 "Drifts und Sprünge bringen Stilpunkte und mehr Lohn."),
}
EINHEITEN = {
    **{k: (*v, h) for (k, v), h in zip(kurier_einheiten.OPTIONEN.items(), (
        "Gilt für Entfernungen und Tagesaufgaben.",
        "Gilt für Blitzer, Bestwerte und Hinweise.",
        "Wie Tankinhalt und Spritpreis angezeigt werden.",
        "Nur das Zeichen ändert sich, nicht der Betrag."))}}
LISTEN = {"Anzeige": ANZEIGE, "Spiel": SPIEL, "Einheiten": EINHEITEN}
ALLE = {**ANZEIGE, **SPIEL, **EINHEITEN}
# Akzentfarben zur Auswahl
AKZENTE = [("Pink", "#ff2d87"), ("Cyan", "#35e0ff"), ("Orange", "#ffb020"),
           ("Violett", "#b36bff"), ("Rot", "#ff3b3b"), ("Gelb", "#ffd200"),
           ("Grün", "#1fbf62"), ("Blau", "#2f6bff")]
THEMEN = [("hell", "Hell"), ("dunkel", "Dunkel"), ("glas", "Glas"),
          ("eigen", "Eigenes")]


class Optionen:
    """Ergänzt die Klasse Design."""

    def __init__(self):
        super().__init__()
        opt = self.spiel.opt
        opt["eigen"] = kurier_thema.sauber(opt["eigen"])
        for schluessel, (_, werte, *_) in ALLE.items():
            if opt[schluessel] not in werte:  # z. B. aus einer alten Version
                opt[schluessel] = km.STANDARD[schluessel]
        if opt["thema"] not in [name for name, _ in THEMEN]:
            opt["thema"] = "hell"
        if opt["farbe"] not in [farbe for _, farbe in AKZENTE]:
            opt["farbe"] = km.STANDARD["farbe"]
        self.ungesichert, self.farbnummer = False, 0
        self.farbwahl = None

    @property
    def eigen(self):
        return self.spiel.opt["eigen"]

    def sichern(self):
        pro.schreibe(km.DATEI, self.spiel.opt)

    # ---------- Werte ändern ----------
    def aendern(self, schluessel, schritt):
        werte = ALLE[schluessel][1]
        alt = self.spiel.opt[schluessel]
        i = werte.index(alt) if alt in werte else 0
        self.spiel.opt[schluessel] = werte[(i + schritt) % len(werte)]
        if schluessel == "sprache":
            sprache.setzen(self.spiel.opt[schluessel])
        self.sichern()

    def einheiten(self, satz):
        self.spiel.opt.update(satz)
        self.sichern()

    def thema_waehlen(self, name):
        self.spiel.opt["thema"] = name
        self.sichern()

    def akzent_waehlen(self, farbe):
        self.spiel.opt["farbe"] = farbe
        self.eigen["farben"][2] = farbe
        self.sichern()

    def eigen_setzen(self, **werte):
        self.spiel.opt["eigen"] = kurier_thema.sauber({**self.eigen, **werte})
        self.ungesichert = True  # gespeichert wird beim Loslassen

    def loslassen(self):
        self.zug = None
        if self.ungesichert:
            self.ungesichert = False
            self.sichern()

    # ---------- Seite ----------
    def einstellungen(self, t):
        name = self.SEITEN["Einstellungen"][1][self.unterseite]
        {"Design": self.aussehen, "Steuerung": self.tasten}.get(
            name, lambda t: self.liste(t, name))(t)

    def liste(self, t, name):
        """Zeilen mit einem Wert, rechts die Erklärung."""
        s, optionen, b = self.spiel, LISTEN[name], 880
        zeile = min(64, (UNTEN - OBEN + 8) / len(optionen))
        gewaehlt = next(iter(optionen))
        for i, (schluessel, (titel, werte, namen, _)) in enumerate(
                optionen.items()):
            y, h = OBEN + i * zeile, zeile - 8
            if self.fokus == schluessel:
                gewaehlt = schluessel
            wert = s.opt[schluessel]
            anzeige = namen[werte.index(wert)] if wert in werte else str(wert)
            with self.kachel(t, LINKS, y, b, h, name=schluessel, r=4, wert=(
                    lambda d, k=schluessel: self.aendern(k, d))) as nah:
                t.text(LINKS + 24, y + h / 2, titel, 22, art="fett")
                t.text(LINKS + b - 190, y + h / 2, anzeige, 21,
                       "akzent" if nah > 0.5 else "tinte", "m", "fett",
                       platz=240)
                for px, bild, d in ((LINKS + b - 340, "links", -1),
                                    (LINKS + b - 40, "rechts", 1)):
                    t.symbol(bild, px + d * 4 * nah, y + h / 2, 24,
                             "akzent" if nah > 0.5 else "matt")
            self.klickfeld(LINKS + b - 372, y, 180, h, lambda k=schluessel:
                           self.wert_klick(k, -1))
            self.klickfeld(LINKS + b - 192, y, 192, h, lambda k=schluessel:
                           self.wert_klick(k, 1))
        self.erklaerung(t, name, optionen[gewaehlt], gewaehlt)

    def wert_klick(self, schluessel, schritt):
        self.fokus = schluessel
        self.ton("wert")
        self.aendern(schluessel, schritt)

    def erklaerung(self, t, seite, option, schluessel):
        """Rechte Spalte: was die gewählte Einstellung macht."""
        s, (titel, werte, namen, text) = self.spiel, option
        x, b, e = LINKS + 894, 546, s.einheit
        with self.kachel(t, x, OBEN, b, 300):
            t.absatz(x + 32, OBEN + 56, gross(titel), 32, b - 64, "tinte", 1.15,
                     "titel", 2)
            unten = OBEN + 56 + 37 * len(stil.umbruch(t, gross(titel), 32, b - 64,
                                                      "titel"))
            t.absatz(x + 32, unten + 14, text, 22, b - 64)
            nr = werte.index(s.opt[schluessel]) if s.opt[
                schluessel] in werte else 0
            for i in range(len(werte)):
                t.rect(x + 32 + i * 34, OBEN + 262, 26, 7,
                       "akzent" if i == nr else "leise", r=2)
        y = OBEN + 314
        if seite == "Einheiten":
            self.knopf(t, x, y, b, "Alles metrisch", lambda: self.einheiten(
                kurier_einheiten.METRISCH), h=62)
            self.knopf(t, x, y + 76, b, "Alles imperial", lambda: self.einheiten(
                kurier_einheiten.IMPERIAL), h=62)
            with self.kachel(t, x, y + 152, b, UNTEN - y - 152):
                for i, (wort, wert) in enumerate((
                        ("Strecke", e.strecke(3500)), ("Tempo", e.tempo(130)),
                        ("Tank", e.tank(0.65)), ("Geld", euro(2500)))):
                    t.text(x + 32 + i % 2 * 250, y + 180 + i // 2 * 66, wort, 17,
                           "grau")
                    t.text(x + 32 + i % 2 * 250, y + 208 + i // 2 * 66, wert, 27,
                           art="zahl", platz=230)
        elif seite == "Anzeige":
            self.schirm(t, x, y, b, UNTEN - y)
        elif seite == "Spiel":
            self.knopf(t, x, UNTEN - 72, b, "Karriere neu anfangen",
                       self.neu_anfangen, h=72, symbol="wenden",
                       hilfe="Der alte Stand wird vorher gesichert.")

    def schirm(self, t, x, y, b, h):
        """Kleiner Bildschirm, der zeigt, wo beim Fahren was steht."""
        opt = self.spiel.opt
        with self.kachel(t, x, y, b, h, farbe=None):
            self.szene(t, x, y, b, h, "ort_tag", 0.7, 0)
            for px, py, r in ((x + 62, y + h - 58, 40), (x + b - 62, y + h - 58, 42)):
                t.kreis(px, py, r, SCHWARZ, 0.55)  # Minimap und Tacho von Forza
                t.kreis(px, py, r - 4, None, 0.8, WEISS, 2)
            g, alpha = opt["groesse"], opt["deckkraft"]
            links = x + 22 if opt["tafel"] == "links" else x + b / 2 - 66 * g
            t.rect(links, y + 20, 132 * g, 27 * g, SCHWARZ, alpha, 2)
            t.rect(links, y + 20, 27 * g, 27 * g, "akzent", alpha, 2)
            t.rect(links + 34 * g, y + 20 + 7 * g, 44 * g, 6 * g, WEISS, alpha, 1)
            t.rect(links + 34 * g, y + 20 + 17 * g, 70 * g, 4 * g, NEBEL, alpha, 1)
            t.rect(links, y + 20 + 28 * g, 132 * g, 11 * g, WEISS, alpha, 2)
            oben = y + 20
            if opt["kontostand"] == "immer":
                t.rect(x + b - 22 - 66 * g, oben, 66 * g, 16 * g, SCHWARZ, alpha, 2)
                t.rect(x + b - 22 - 66 * g, oben + 14 * g, 40 * g, 3 * g, LIMETTE,
                       alpha)
                oben += 24 * g
            for i in range(3 * opt["aufgaben"]):
                t.rect(x + b - 22 - 92 * g, oben + i * 14 * g, 92 * g, 12 * g,
                       SCHWARZ, 0.8 * alpha, 2)
                t.rect(x + b - 18 - 92 * g, oben + (i * 14 + 5) * g, 50 * g, 3 * g,
                       WEISS, alpha)
            if opt["funk"]:
                t.rect(x + 22, y + h - 138, 120 * g, 26 * g, SCHWARZ, alpha, 2)
                t.rect(x + 22, y + h - 138, 26 * g, 26 * g, "#ff5fa6", alpha, 2)
                t.rect(x + 28 + 26 * g, y + h - 138 + 8 * g, 60 * g, 4 * g, WEISS,
                       alpha)
            if opt["gebiete"]:
                t.kreis(x + b / 2 - 60 * g, y + h * 0.42, 14 * g, WEISS, alpha)
                t.text(x + b / 2 - 40 * g, y + h * 0.42, "OHTANI", 22 * g, WEISS,
                       art="titel", alpha=alpha, schatten=True)
            if opt["tankuhr"] != "aus":
                px, py = ((x + b - 132, y + h - 40) if opt["tankuhr"] == "links"
                          else (x + b - 62, y + h - 128))
                t.kreis(px, py, 21 * g, SCHWARZ, 0.7)
                t.kreis(px, py, 17 * g, None, 1, "akzent", 3)

    def neu_anfangen(self):
        self.fragen("Neu anfangen?", "Geld, Level, Lizenzen und Story beginnen "
                    "von vorn. Der alte Stand bleibt im Ordner „alter_stand“.",
                    "Neu anfangen", self.wirklich_neu)

    def wirklich_neu(self):
        self.schnell.schliessen()
        self.spiel.von_vorn()

    # ---------- Hell, Dunkel, Glas, Eigenes ----------
    def aussehen(self, t):
        jetzt, b = self.spiel.opt["thema"], 349.5
        for i, (name, titel) in enumerate(THEMEN):
            x = LINKS + i * (b + 14)
            with self.kachel(t, x, OBEN, b, 196, lambda n=name:
                             self.thema_waehlen(n), None, name=f"thema{i}",
                             tut="Nehmen", hilfe={
                                 "hell": "Weiße Kacheln auf Limette.",
                                 "dunkel": "Schont die Augen bei Nacht.",
                                 "glas": "Das Spiel scheint unscharf durch.",
                                 "eigen": "Misch deine eigenen Farben."}[name]):
                self.vorschau(t, x, OBEN, b, 196, name, titel)
                if name == jetzt:
                    t.kreis(x + b - 32, OBEN + 32, 18, "akzent")
                    t.symbol("haken", x + b - 32, OBEN + 32, 24, "auf_akzent")
        if jetzt == "eigen":
            self.mischen(t, LINKS, OBEN + 210, 955, UNTEN - OBEN - 210)
            self.vorlagen(t, LINKS + 969, OBEN + 210, 471, UNTEN - OBEN - 210)
            return
        y = OBEN + 210
        with self.kachel(t, LINKS, y, RECHTS - LINKS, UNTEN - y):
            t.text(LINKS + 32, y + 52, "AKZENTFARBE", 32, art="titel")
            t.text(LINKS + 32, y + 92, "Für Rahmen, Pfeile, Balken und die "
                   "wichtigsten Knöpfe.", 21, "grau")
        breit = (RECHTS - LINKS - 64 - 3 * 14) / 4
        for i, (name, farbe) in enumerate(AKZENTE):
            x, oben = LINKS + 32 + i % 4 * (breit + 14), y + 126 + i // 4 * 134
            with self.kachel(t, x, oben, breit, 120, lambda f=farbe:
                             self.akzent_waehlen(f), None, name=f"akzent{i}",
                             tut="Nehmen"):
                self.bunt(t, x, oben, breit, 120, farbe)
                tinte = stil.auf(farbe)
                t.text(x + 24, oben + 60, gross(name), 28, tinte, art="titel")
                if farbe == self.akzent:
                    t.symbol("haken_kreis", x + breit - 40, oben + 60, 38, tinte)

    def vorschau(self, t, x, y, b, h, name, titel):
        """Kleines Bild vom Menü in diesem Thema."""
        th = self.farbthema(name)
        a = (kurier_thema.akzent(self.eigen) if name == "eigen"
             else self.spiel.opt["farbe"])
        if name == "glas":
            self.szene(t, x, y, b, h, "ort_abend", schatten=0)
            t.rect(x, y, b, h, "#0b0c0f", 0.45, r=6)
        else:
            t.verlauf(x, y, b, h, *th["hg"], r=6)
            t.muster("paket", x, y, b, h, 90, *th["muster"], r=6)
        t.text(x + 24, y + 38, gross(titel), 28, th["auf"], art="titel")
        breit = (b - 48 - 2 * 8) / 3
        for i in range(3):
            links = x + 24 + i * (breit + 8)
            farbe, deckung = (a, 1.0) if not i else th["kachel"]
            t.rect(links, y + 72, breit, 98, farbe, deckung, r=4)
            tinte = stil.auf(a) if not i else th["tinte"]
            t.rect(links + 12, y + 88, breit * 0.6, 9, tinte, r=2)
            t.rect(links + 12, y + 106, breit * 0.4, 6, tinte, 0.6, r=2)

    def mischen(self, t, x, y, b, h):
        """Regler für die eigenen Farben."""
        eigen, nr = self.eigen, self.farbnummer
        with self.kachel(t, x, y, b, h):
            pass
        for i, titel in enumerate(("Farbe 1", "Farbe 2", "Akzent")):
            links = x + 28 + i * 304
            with self.kachel(t, links, y + 24, 292, 62, lambda i=i: setattr(
                    self, "farbnummer", i), "feld", 4, name=f"farbe{i}",
                    tut="Mischen"):
                t.kreis(links + 34, y + 55, 19, eigen["farben"][i])
                t.text(links + 68, y + 55, titel, 22, "tinte" if i == nr
                       else "grau", art="fett")
                if i == nr:
                    t.rect(links, y + 80, 292, 6, "akzent")
        h_, s_, v_ = self.hsv(eigen["farben"][nr])

        def farbe(**neu):
            w = {"h": h_, "s": s_, "v": v_, **neu}
            self.farbwahl = (w["h"], w["s"], w["v"])
            farben = list(self.eigen["farben"])
            farben[nr] = kurier_thema.von_hsv(*self.farbwahl)
            self.eigen_setzen(farben=farben)

        regler = (("Farbton", h_, lambda a: kurier_thema.von_hsv(a, 0.85, 0.95),
                   lambda a: farbe(h=min(a, 0.999))),
                  ("Sättigung", s_, lambda a: kurier_thema.von_hsv(
                      h_, a, max(v_, 0.4)), lambda a: farbe(s=a)),
                  ("Helligkeit", v_, lambda a: kurier_thema.von_hsv(h_, s_, a),
                   lambda a: farbe(v=a)),
                  ("Stärke", eigen["staerke"], lambda a: kurier_thema.mischen(
                      "#14161b" if eigen["dunkel"] else "#f1f2f5",
                      eigen["farben"][0], a),
                   lambda a: self.eigen_setzen(staerke=a)))
        for i, (titel, wert, ton, aktion) in enumerate(regler):
            self.regler(t, x + 28, y + 130 + i * 52, b - 56, titel, wert, ton,
                        aktion)
        self.knopf(t, x + 28, y + h - 76, 292, "Helle Basis" if eigen["dunkel"]
                   else "Dunkle Basis", lambda: (self.eigen_setzen(
                       dunkel=not self.eigen["dunkel"]), self.loslassen()),
                   symbol="sonne" if eigen["dunkel"] else "nacht")
        self.knopf(t, x + 332, y + h - 76, 292, "Zufall", lambda: (
            self.eigen_setzen(**kurier_thema.zufall()), self.loslassen()),
                   symbol="glueck")
        t.text(x + b - 28, y + h - 49, "Text bleibt immer lesbar", 18, "grau",
               "r")

    def hsv(self, farbe):
        """Farbton merken, sonst springt er bei Grau und Schwarz auf Rot."""
        if self.farbwahl and kurier_thema.von_hsv(*self.farbwahl) == farbe:
            return self.farbwahl
        return kurier_thema.zu_hsv(farbe)

    def regler(self, t, x, y, b, titel, wert, ton, aktion):
        """Farbregler: ziehen mit der Maus oder links und rechts drücken."""
        links, breit, n = x + 156, b - 176, 48

        def setzen(mx, _=0):
            aktion(stil.begrenzt((mx - links) / breit))

        def schritt(d):
            aktion(stil.begrenzt(wert + d * 0.04))
            self.loslassen()

        self.zone(x - 8, y - 22, b + 16, 44, ziehen=setzen, wert=schritt,
                  name=f"regler_{titel}", rund=4)
        t.text(x, y, titel, 21, art="fett")
        for i in range(n):
            t.rect(links + i * breit / n, y - 10, breit / n + 0.6, 20,
                   ton(i / (n - 1)))
        px = links + wert * breit
        t.kreis(px, y, 18, SCHWARZ)
        t.kreis(px, y, 15, WEISS)
        t.kreis(px, y, 11, ton(wert))

    def vorlagen(self, t, x, y, b, h):
        with self.kachel(t, x, y, b, h):
            t.text(x + 28, y + 42, "VORLAGEN", 27, art="titel")
        hoch, breit = (h - 80 - 3 * 10) / 4, (b - 56 - 10) / 2
        for i, (name, (a, zweite, c, dunkel)) in enumerate(
                kurier_thema.VORLAGEN.items()):
            links = x + 28 + i % 2 * (breit + 10)
            oben = y + 74 + i // 2 * (hoch + 10)
            with self.kachel(t, links, oben, breit, hoch,
                             lambda f=(a, zweite, c), d=dunkel: (
                                 self.eigen_setzen(farben=list(f), dunkel=d,
                                                   staerke=1.0),
                                 self.loslassen()), None, 4, name=f"vorlage{i}",
                             tut="Nehmen"):
                t.verlauf(links, oben, breit, hoch, a, zweite, 4)
                t.kreis(links + breit - 20, oben + 20, 8, c)
                t.text(links + 16, oben + hoch - 24, name, 20,
                       WEISS if dunkel else SCHWARZ, art="fett",
                       platz=breit - 30)

    # ---------- Steuerung ----------
    def tasten(self, t):
        w, namen = self.spiel.tasten, self.spiel.tasten.sichtbar()
        b, h = 713, 84
        for i, aktion in enumerate(namen):
            x, y = LINKS + i % 2 * (b + 14), OBEN + i // 2 * (h + 12)
            wartet = w.fange == aktion
            with self.kachel(t, x, y, b, h, lambda a=aktion: self.taste_neu(a),
                             name=f"taste_{aktion}", tut="Ändern",
                             hilfe="Danach die neue Taste drücken, Esc bricht "
                             "ab."):
                if wartet:
                    t.rect(x, y, 8, h, "akzent")
                titel, unter = kurier_tasten.AKTIONEN[aktion][0], (
                    kurier_tasten.HILFE[aktion])
                t.text(x + 28, y + 31, titel, 23, art="fett", platz=460)
                t.text(x + 28, y + 58, unter, 17, "grau", platz=470)
                if wartet:
                    self.marke(t, x + b - 24, y + h / 2, "Taste drücken", g=19,
                               anker="r")
                    continue
                name = w.name(aktion)
                breit = t.kappe_breite(name, 34)
                t.kappe(x + b - 24 - breit, y + h / 2, name, 34,
                        t.farbe("tinte")[0], t.farbe("knopftext")[0])
        y = OBEN + (len(namen) + 1) // 2 * (h + 12) + 4
        self.knopf(t, LINKS, y, 349.5, "Zurücksetzen", w.zuruecksetzen, h=64,
                   symbol="wenden", hilfe="Alle Tasten wie am Anfang.")
        if w.meldung:
            t.text(LINKS + 380, y + 32, w.meldung, 22, "auf", art="fett",
                   platz=1040)
        with self.kachel(t, LINKS, y + 82, RECHTS - LINKS, UNTEN - y - 82):
            t.text(LINKS + 28, y + 118, "IM MENÜ", 22, art="titel")
            px = LINKS + 28
            for taste, wort in (("←", ""), ("↑", ""), ("↓", ""),
                                ("→", "Auswählen und Werte ändern"),
                                ("Enter", "Öffnen und kaufen"),
                                ("Esc", "Zurück"), ("Bild auf", ""),
                                ("Bild ab", "Reiter wechseln")):
                px += t.kappe(px, y + 160, taste, 24, t.farbe("tinte")[0],
                              t.farbe("knopftext")[0]) + 6
                if wort:
                    t.text(px + 4, y + 160, wort, 19, "grau")
                    px += t.breite(wort, 19) + 34

    def taste_neu(self, aktion):
        self.spiel.tasten.aendern(aktion, self.gedrueckt)
