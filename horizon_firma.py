"""Seiten zu „Mein Kurier“: Firma, Stammkunden, Gebiete, Titel."""
import math

import kurier_handel as handel
import kurier_laden as laden
import kurier_leben as leben
from horizon_basis import schauen
from horizon_menue import LINKS, OBEN, RECHTS, UNTEN
from kurier_stil import BLAU, GELB, SCHWARZ, WEISS, euro, gross, zahl

MAG = {"sanft": "Mag ruhige Fahrer", "schnell": "Mag schnelle Fahrer",
       "heil": "Mag keinen Crash"}


class Firma:
    """Ergänzt die Klasse Design."""

    # ---------- Firma und Mitarbeiter ----------
    def firma(self, t):
        s, f, b = self.spiel, self.spiel.firma, 470
        with self.kachel(t, LINKS, OBEN, b, 306, s.kasse_leeren, None,
                         aktiv=s.kasse >= 1, tut="Kasse leeren",
                         hilfe="Holt das Geld aus der Kasse auf dein Konto."
                         ) as nah:
            self.szene(t, LINKS, OBEN, b, 306, "ort_abend", 0.6, 1.4)
            self.aufkleber(t, "Geldtransport", LINKS + b - 92, OBEN + 214, 170, 5,
                           nah)
            t.text(LINKS + 28, OBEN + 46, "KASSE", 29, WEISS, art="titel")
            t.text(LINKS + 26, OBEN + 112, euro(s.kasse), 54, WEISS, art="zahl",
                   platz=b - 60)
            t.text(LINKS + 28, OBEN + 164, f"{euro(s.firma_rate())} je Minute",
                   22, WEISS, art="fett")
            t.text(LINKS + 28, OBEN + 196, f"Voll nach {leben.KASSE_MINUTEN // 60} "
                   "Stunden", 20, "#e8eaef")
        self.fuhrpark(t, LINKS, OBEN + 320, b, UNTEN - OBEN - 320)
        self.team(t, LINKS + 485, OBEN, 955, 416)
        self.bewerber(t, LINKS + 485, OBEN + 430, 955, UNTEN - OBEN - 430)

    def fuhrpark(self, t, x, y, b, h):
        s, f = self.spiel, self.spiel.firma
        if not f:
            frei = s.level() >= leben.FIRMA_LEVEL
            with self.kachel(t, x, y, b, h, s.firma_gruenden, None,
                             aktiv=frei and s.konto >= leben.FIRMA_PREIS,
                             tut="Gründen", hilfe="Mit eigener Firma haben bis zu "
                             f"{leben.MAX_FAHRER} Fahrer Platz.") as nah:
                self.bunt(t, x, y, b, h, BLAU)
                self.aufkleber(t, "lkw", x + b - 126, y + h - 90, 210, 0, nah)
                t.text(x + 28, y + 46, "EIGENE FIRMA", 32, SCHWARZ, art="titel")
                t.absatz(x + 28, y + 92, "Mehr Fahrer und ein Fuhrpark, der die "
                         "Einnahmen erhöht.", 21, b - 60, SCHWARZ)
                t.text(x + 28, y + h - 76, euro(leben.FIRMA_PREIS), 32, SCHWARZ,
                       art="zahl")
                t.text(x + 28, y + h - 36, "Bereit" if frei else
                       f"Ab Level {leben.FIRMA_LEVEL}", 21, SCHWARZ, art="fett")
            return
        voll, preis = f["fuhrpark"] >= leben.MAX_FUHRPARK, 0
        preis = 0 if voll else s.preis_fuhrpark()
        with self.kachel(t, x, y, b, h, s.fuhrpark_ausbauen, None,
                         aktiv=not voll and s.konto >= preis, tut="Ausbauen",
                         hilfe="Jede Stufe bringt 50 % mehr Einnahmen.") as nah:
            self.bunt(t, x, y, b, h, BLAU)
            self.aufkleber(t, "lkw", x + b - 126, y + h - 98, 214, 0, nah)
            t.text(x + 28, y + 46, "FUHRPARK", 32, SCHWARZ, art="titel")
            t.text(x + 28, y + 88, f"Stufe {f['fuhrpark']} von "
                   f"{leben.MAX_FUHRPARK}", 22, SCHWARZ)
            self.stufen(t, x + 28, y + 116, b - 56, leben.MAX_FUHRPARK,
                        f["fuhrpark"], SCHWARZ, 16, SCHWARZ, 0.18)
            t.text(x + 28, y + h - 42, "Voll ausgebaut" if voll else euro(preis),
                   30, SCHWARZ, art="zahl")

    def team(self, t, x, y, b, h):
        s, plaetze = self.spiel, self.spiel.plaetze()
        with self.kachel(t, x, y, b, h):
            t.text(x + 28, y + 42, "DEIN TEAM", 29, art="titel")
            t.text(x + b - 28, y + 42, f"{len(s.leute)} von {plaetze}", 24,
                   "grau", "r", "zahl")
        if not s.leute:
            self.aufkleber(t, "handy", x + b - 130, y + 220, 200, 6)
            t.absatz(x + 28, y + 130, "Mitarbeiter fahren Aufträge für dich, auch "
                     "wenn du nicht spielst. " + (
                         "Such dir unten jemanden aus." if plaetze else
                         "Deine erste Aushilfe gibt es ab Level "
                         f"{handel.AUSHILFE_LEVEL}."), 24, 600, "tinte")
        for i, p in enumerate(s.leute):
            oben = y + 74 + i * 66
            rest = max(1, math.ceil((p["bis"] - self.jetzt) / 60))
            self.portraet(t, p["name"], x + 28, oben, 58, 58)
            t.text(x + 104, oben + 18, p["name"], 23, art="fett", platz=180)
            t.text(x + 104, oben + 44, f"Werkstatt, noch {rest} min" if p["panne"]
                   else f"Nach {p['ort']}, noch {rest} min", 17,
                   "rot" if p["panne"] else "grau", platz=230)
            self.sterne(t, x + 362, oben + 29, 9, p["koennen"], handel.MAX_KOENNEN,
                        abstand=2.4)
            t.text(x + 602, oben + 29, f"{s.rate(p):.0f} €/min", 20, "grau", "r",
                   "zahl")
            self.knopf(t, x + 622, oben + 7, 158, handel.FAHRWEISEN[p["weise"]][0],
                       lambda n=p["name"]: s.fahrweise(n), h=44,
                       tut="Fahrweise ändern", hilfe="Riskant bringt mehr, "
                       "führt aber öfter in die Werkstatt.")
            self.knopf(t, x + 790, oben + 7, 137, "Entlassen",
                       lambda n=p["name"]: self.fragen(
                           f"{n} entlassen?", "Das Geld fürs Einstellen bekommst "
                           "du nicht zurück.", "Entlassen",
                           lambda: s.entlassen(n)), h=44, tut="Entlassen")

    def bewerber(self, t, x, y, b, h):
        s, liste = self.spiel, self.spiel.bewerber()
        t.text(x + 2, y + 18, "BEWERBER", 24, "auf", art="titel")
        t.text(x + b, y + 18, f"Alle {handel.BEWERBER_STUNDEN} Stunden neue", 19,
               "auf_leise", "r")
        y, h = y + 42, h - 42
        if not liste:
            with self.kachel(t, x, y, b, h):
                t.text(x + 28, y + h / 2, "Gerade sucht niemand Arbeit.", 24,
                       "grau")
        breit = (b - 2 * 14) / 3
        for i, (name, koennen, preis) in enumerate(liste):
            links = x + i * (breit + 14)
            with self.kachel(t, links, y, breit, h,
                             lambda n=name: s.einstellen(n), tut="Einstellen",
                             aktiv=len(s.leute) < s.plaetze() and s.konto >= preis,
                             hilfe="Mehr Sterne heißt: mehr Lohn, weniger Pannen."):
                self.portraet(t, name, links, y, 124, h, 0, 6)
                t.text(links + 144, y + 34, name, 25, art="fett",
                       platz=breit - 160)
                self.sterne(t, links + 155, y + 72, 11, koennen,
                            handel.MAX_KOENNEN)
                t.text(links + 144, y + h - 34, euro(preis), 25, art="zahl",
                       platz=breit - 160)

    # ---------- Stammkunden ----------
    def kunden(self, t):
        s, b, h = self.spiel, 470, 307
        for i, (name, (job, wunsch, *_)) in enumerate(leben.KUNDEN.items()):
            x, y = LINKS + i % 3 * (b + 15), OBEN + i // 3 * (h + 14)
            herzen = s.herzen(name)
            muede = s.dunkel() and name in leben.SCHLAEFT_NACHTS
            text = next(iter(leben.BESTELLT[name].values()))
            with self.kachel(t, x, y, b, h, schauen, name=f"kunde{i}",
                             hilfe=f"„{text}“"):
                self.portraet(t, name, x, y, 178, h, 0, 6)
                links = x + 202
                t.text(links, y + 44, name, 29, art="fett", platz=b - 220)
                self.herzen(t, links + 14, y + 92, 34, herzen)
                t.text(links, y + 142, f"+{herzen * 4} % Lohn", 26,
                       "tinte" if herzen else "matt", art="zahl")
                self.job_feld(t, job, links, y + 172, 44)
                t.text(links + 56, y + 194, job, 19, art="fett",
                       platz=b - 274)
                t.text(links, y + 250, "Schläft gerade" if muede else MAG[wunsch],
                       20, "grau", platz=b - 220)

    # ---------- Gebiete ----------
    def gebiete(self, t):
        """Stempelheft: ein Stempel je Gebiet, darunter dein Ruf."""
        s = self.spiel
        b, h = (RECHTS - LINKS - 4 * 14) / 5, (UNTEN - OBEN - 14) / 2
        for i, (name, ort) in enumerate(leben.GEBIETE.items()):
            x, y = LINKS + i % 5 * (b + 14), OBEN + i // 5 * (h + 14)
            stufe, punkte = s.ruf_stufe(name), s.ruf.get(name, 0)
            ziele = leben.RUF_STUFEN
            hilfe = (f"Noch {zahl(ziele[stufe] - punkte)} Ruf bis Stufe "
                     f"{stufe + 1}. Klick startet die Route."
                     if stufe < len(ziele) else "Höchste Stufe. Klick startet die "
                     "Route.")
            with self.kachel(t, x, y, b, h, lambda n=name, o=ort:
                             s.navi_starten(n, o), name=f"gebiet{i}", hilfe=hilfe,
                             tut="Route starten") as nah:
                if name == s.zone:
                    self.marke(t, x + b - 14, y + 28, "Hier", anker="r", g=15)
                self.stempel(t, name, x + b / 2, y + 122, 178 * (1 + 0.04 * nah),
                             None if stufe else "leise",
                             dreh=(-8, 6, -4, 9, -7)[i % 5])
                t.text(x + b / 2, y + 226, name, 23, "tinte", "m", "fett",
                       platz=b - 24)
                self.stufen(t, x + 24, y + 252, b - 48, 5, stufe, h=12)
                t.text(x + b / 2, y + 285, f"+{stufe * 3} % Lohn" if stufe
                       else "Noch kein Ruf", 18, "grau", "m")

    # ---------- Titel ----------
    def titel_name(self):
        return laden.TITEL[min(self.spiel.titel, len(laden.TITEL) - 1)][0]

    def titelseite(self, t):
        s = self.spiel
        b, h = (RECHTS - LINKS - 3 * 14) / 4, (UNTEN - OBEN - 14) / 2
        for i, (name, preis) in enumerate(laden.TITEL):
            x, y = LINKS + i % 4 * (b + 14), OBEN + i // 4 * (h + 14)
            da, an = i in s.titelliste, i == s.titel
            with self.kachel(t, x, y, b, h, lambda i=i: s.titel_waehlen(i),
                             None if an else "kachel", name=f"titel{i}",
                             aktiv=da or s.konto >= preis,
                             tut="Anlegen" if da else "Kaufen",
                             hilfe="Freunde sehen deinen Titel in der Rangliste."
                             ) as nah:
                if an:
                    self.bunt(t, x, y, b, h, GELB, "punkte")
                self.aufkleber(t, "krone", x + b / 2, y + 108, 120 + i * 9,
                               0, nah, 1.0 if da else 0.30)
                tinte = SCHWARZ if an else "tinte"
                t.text(x + b / 2, y + 212, gross(name), 27, tinte, "m", "titel",
                       platz=b - 40)
                if an:
                    self.marke(t, x + b / 2 - 46, y + 260, "Aktiv", SCHWARZ, 20)
                else:
                    t.text(x + b / 2, y + 260, "Gehört dir" if da else
                           euro(preis), 25, "gruen" if da else "grau", "m",
                           "zahl")
