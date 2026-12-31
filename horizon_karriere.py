"""Seiten zur Karriere: Story, Jobbörse, Navigation, Aufgaben, Erfolge, Zahlen."""
import math

import kurier_bilder
import kurier_grind as grind
import kurier_leben as leben
import kurier_pro as pro
import kurier_sprache as sprache
import kurier_stil as stil
from horizon_basis import schauen
from horizon_menue import LINKS, OBEN, RECHTS, UNTEN
from kurier_schnell import navi_bild
from kurier_stil import BLAU, GELB, SCHWARZ, WEISS, euro, gross, uhr, zahl

STARTER_BILD = {"Stadtflitzer": "auto", "Oldtimer": "schluessel",
                "Pickup": "lkw"}


class Karriere:
    """Ergänzt die Klasse Design."""

    # ---------- Story ----------
    def story(self, t):
        s, anzahl = self.spiel, len(leben.STORY)
        nummer = min(s.kapitel, anzahl - 1)
        if (self.fokus or "").startswith("kapitel"):
            nummer = int(self.fokus[7:])
        self.kapitel_bild(t, LINKS, OBEN, 876, UNTEN - OBEN, nummer)
        x, h = 970, (UNTEN - OBEN - (anzahl - 1) * 8) / anzahl
        for i, (titel, von, *_) in enumerate(leben.STORY):
            y, b = OBEN + i * (h + 8), RECHTS - x
            da, jetzt = i < s.kapitel, i == s.kapitel
            with self.kachel(t, x, y, b, h, schauen, name=f"kapitel{i}", r=4):
                if da or jetzt:
                    self.portraet(t, von, x, y, 62, h, 0, 4)
                    t.text(x + 80, y + h / 2, titel, 23, art="fett", platz=360)
                else:
                    t.rect(x, y, 62, h, "leise", r=4)
                    t.symbol("schloss", x + 31, y + h / 2, 26, "matt")
                    t.text(x + 80, y + h / 2, f"Kapitel {i + 1}", 22, "matt")
                if da:
                    t.symbol("haken_kreis", x + b - 32, y + h / 2, 30, "gruen")
                elif jetzt:
                    self.marke(t, x + b - 18, y + h / 2, "Jetzt", anker="r")

    def kapitel_bild(self, t, x, y, b, h, nummer):
        s = self.spiel
        titel, von, text, aufgabe, name, ziel, geld = leben.STORY[nummer]
        zu, bilder = nummer > s.kapitel, kurier_bilder.figur(von)
        with self.kachel(t, x, y, b, h, farbe=None):
            self.szene(t, x, y, b, h, bilder[1] if bilder else "ort_tag", 0.5)
            if not zu:
                self.held(t, von, x + b - 8, y + h, 560)
            self.marke(t, x + 40, y + 56, f"Kapitel {nummer + 1} von "
                       f"{len(leben.STORY)}")
            if zu:
                t.symbol("schloss", x + 84, y + 160, 96, WEISS)
                t.text(x + 38, y + 262, "NOCH GEHEIM", 58, WEISS, art="titel")
                t.text(x + 40, y + 316, "Spiel erst die Kapitel davor.", 26,
                       "#e8eaef")
                return
            unten = y + 84
            for i, zeile in enumerate(stil.umbruch(t, gross(titel), 62, 480,
                                                   "titel")):
                t.text(x + 37, y + 122 + i * 62, zeile, 62, WEISS, art="titel")
                unten = y + 122 + i * 62
            t.text(x + 40, unten + 62, von, 23, "akzent", art="fett")
            t.absatz(x + 40, unten + 100, f"„{text}“", 27, 430, WEISS)
            t.text(x + 40, y + h - 158, "Aufgabe", 20, "#c9ced8")
            t.text(x + 40, y + h - 122, aufgabe, 30, WEISS, art="fett",
                   platz=430)
            fertig = nummer < s.kapitel
            wert = ziel if fertig else min(ziel, s.zaehler(name))
            self.balken(t, x + 40, y + h - 88, 420, wert / ziel,
                        "gruen" if fertig else "akzent", 14, WEISS, 0.30)
            t.text(x + 40, y + h - 42, "Geschafft" if fertig else
                   f"{wert} von {ziel}", 25, WEISS, art="fett")
            t.text(x + 460, y + h - 42, "+" + euro(geld), 25, WEISS, "r", "zahl")

    # ---------- Jobbörse ----------
    def jobs_oeffnen(self):
        """Beim Öffnen liegen gleich drei Aufträge bereit."""
        s = self.spiel
        if s.starter and not s.auftrag and not s.angebote:
            s.boerse()
        self.oeffnen("Jobbörse")

    def jobs(self, t):
        s = self.spiel
        if not s.starter:
            self.startauto_waehlen(t)
        elif s.auftrag:
            self.auftrag_seite(t)
        else:
            self.angebote_seite(t)

    def startauto_waehlen(self, t):
        s, b = self.spiel, 470
        for i, (name, vorteil) in enumerate(pro.v2.STARTER.items()):
            x, farbe = LINKS + i * (b + 15), ("akzent", BLAU, GELB)[i]
            with self.kachel(t, x, OBEN, b, 470, lambda n=name: s.waehle(n), None,
                             tut="Nehmen", hilfe="Damit beginnt deine Karriere. "
                             "Die Wahl gilt für immer.") as nah:
                self.bunt(t, x, OBEN, b, 470, farbe)
                tinte = stil.auf(t.farbe(farbe)[0])
                self.aufkleber(t, STARTER_BILD[name], x + b / 2, OBEN + 200, 290,
                               0, nah)
                t.text(x + 32, OBEN + 382, gross(name), 38, tinte, art="titel")
                t.text(x + 32, OBEN + 426, vorteil, 22, tinte, platz=b - 64)
        self.startauto_hinweis(t, LINKS, OBEN + 486, RECHTS - LINKS, 142)

    def startauto_hinweis(self, t, x, y, b, h):
        """Dein jetziges Auto und ob es für den Anfang schwach genug ist."""
        s, grenze = self.spiel, pro.v2.PI_LIMIT[0]
        with self.kachel(t, x, y, b, h):
            if not s.auto:
                t.text(x + 32, y + h / 2 - 18, "Setz dich in Forza in dein Auto "
                       "und fahr kurz los.", 27, art="fett")
                t.text(x + 32, y + h / 2 + 24, "Das Startauto darf höchstens "
                       f"PI {grenze} haben, zum Beispiel {pro.v2.START_AUTOS}.",
                       21, "grau")
                return
            rechts = self.plakette(t, x + 32, y + h / 2 - 27, 54, s.pi)
            t.text(rechts + 24, y + h / 2 - 18, s.auto_name(), 27, art="fett",
                   platz=900)
            passt = s.pi <= grenze
            t.text(rechts + 24, y + h / 2 + 22, "Passt. Wähle oben, wie du "
                   "starten willst." if passt else f"Zu stark. Du startest bei PI "
                   f"{grenze}, zum Beispiel mit {pro.v2.START_AUTOS}.", 21,
                   "gruen" if passt else "rot", platz=1080)

    def angebote_seite(self, t):
        s, b, h = self.spiel, 470, 516
        grund = s.erlaubt() or ("" if s.pos else "Fahr kurz los, damit Kurier "
                                "dich findet.")
        if not s.angebote:
            with self.kachel(t, LINKS, OBEN, RECHTS - LINKS, h, farbe=None):
                self.bunt(t, LINKS, OBEN, RECHTS - LINKS, h, "akzent")
                self.aufkleber(t, "paket", 1240, OBEN + 250, 380, -5)
                t.text(LINKS + 48, OBEN + 190, "KEINE AUFTRÄGE", 64, "auf_akzent",
                       art="titel")
                t.absatz(LINKS + 50, OBEN + 256, grund or f"{s.kein_ziel()}.", 28,
                         640, "auf_akzent")
        for i, o in enumerate(s.angebote[:3]):
            self.angebot_karte(t, LINKS + i * (b + 15), OBEN, b, h, i, o)
        y = OBEN + h + 16
        self.knopf(t, LINKS, y, 470, "Andere Aufträge", self.neue_jobs, not grund,
                   96, symbol="wenden", hilfe="Holt drei neue Aufträge.")
        kein_taxi = "" if s.taxi else s.taxi_grund()
        self.knopf(t, LINKS + 485, y, 470, "Taxischicht beenden" if s.taxi else
                   "Taxischicht", s.taxi_schicht, not kein_taxi, 96,
                   symbol="taxi", hilfe=f"{kein_taxi}." if kein_taxi else
                   "Ein Fahrgast nach dem anderen, ohne Pause.")
        self.bonus_kachel(t, LINKS + 970, y)

    def neue_jobs(self):
        self.spiel.angebote = []
        self.spiel.boerse()
        self.neue_seite(0)

    def angebot_karte(self, t, x, y, b, h, i, o):
        s, (farbe, _, _, _, spruch) = self.spiel, pro.JOBS[o["typ"]]

        def nehmen():
            s.wahl = i
            s.annehmen()
            if s.auftrag:
                self.schliessen()

        tinte = stil.auf(farbe)
        with self.kachel(t, x, y, b, h, nehmen, name=f"job{i}", tut="Annehmen",
                         hilfe=spruch) as nah:
            t.rect(x, y, b, 214, farbe, r=6)
            t.rect(x, y + 200, b, 14, farbe)
            t.muster("streifen", x, y, b, 214, 60, tinte, 0.08, 6)
            kunde = o.get("kunde")
            if kunde:
                self.portraet(t, kunde, x + b - 170, y + 26, 142, 188, 0.06, 4)
            else:
                self.aufkleber(t, kurier_bilder.JOBDING[o["typ"]], x + b - 104,
                               y + 108, 168, 5, nah)
            t.symbol(kurier_bilder.JOBS[o["typ"]], x + 112, y + 108,
                     148 * (1 + 0.06 * nah), tinte)
            t.text(x + 28, y + 256, gross(o["typ"]), 34, art="titel",
                   platz=b - 56)
            t.text(x + 28, y + 292, f"für {kunde}" if kunde else spruch, 21,
                   "grau", platz=b - 56)
            stopps = len(o["stationen"])
            zeilen = [("ort", f"{stopps} Stopps bis" if stopps > 1 else "Ziel",
                       s.adresse(o["stationen"][-1]), "fett"),
                      ("tour", "Strecke", s.einheit.strecke(o["strecke"]), "zahl"),
                      ("stoppuhr", "Zeit", uhr(s.sollzeit(
                          o["typ"], o["strecke"])), "zahl")]
            for n, (bild, name, wert, art) in enumerate(zeilen):
                oben = y + 336 + n * 36
                t.symbol(bild, x + 40, oben, 25, "grau")
                t.text(x + 62, oben, name, 20, "grau")
                t.text(x + b - 28, oben, wert, 23, anker="r", art=art,
                       platz=b - 106 - t.breite(name, 20))
            t.rect(x + 20, y + h - 78, b - 40, 58, "knopf" if nah < 0.5
                   else "akzent", r=4)
            t.text(x + b / 2, y + h - 49, euro(s.schaetzung(o)), 30,
                   "knopftext" if nah < 0.5 else "auf_akzent", "m", "zahl")

    def auftrag_seite(self, t):
        """Ein Auftrag läuft: alles Wichtige auf einen Blick."""
        s, a = self.spiel, self.spiel.auftrag
        farbe, _, _, _, spruch = pro.JOBS[a["typ"]]
        tinte, y, h, b = stil.auf(farbe), OBEN, 516, RECHTS - LINKS
        wer = a["gast"]["name"] if a.get("gast") else a.get("kunde")
        with self.kachel(t, LINKS, y, b, h, farbe=None):
            t.rect(LINKS, y, b, h, farbe, r=6)
            t.muster("streifen", LINKS, y, b, h, 90, tinte, 0.07, 6)
            t.symbol(kurier_bilder.JOBS[a["typ"]], LINKS + 160, y + 170, 220,
                     tinte)
            t.text(LINKS + 306, y + 116, gross(a["typ"]), 68, tinte, art="titel",
                   platz=720)
            t.text(LINKS + 308, y + 182, f"Nächstes Ziel: {s.adresse(a['ziel'])}"
                   if a["rest"] else f"Ziel: {s.adresse(a['ziel'])}", 28,
                   tinte, platz=720)
            self.sterne(t, LINKS + 332, y + 244, 26, s.sterne_jetzt(a), 3, tinte,
                        tinte, 0.22)
            if wer:
                self.portraet(t, wer, RECHTS - 330, y + 40, 290, 330, 0.05, 4)
            else:
                self.aufkleber(t, kurier_bilder.JOBDING[a["typ"]], RECHTS - 190,
                               y + 200, 280, 5)
            rest = max(0, a["soll"] - a["zeit"])
            t.rect(LINKS, y + h - 146, b, 146, SCHWARZ, r=6)
            t.rect(LINKS, y + h - 146, b, 8, WEISS, 0.2)
            t.rect(LINKS, y + h - 146, b * rest / a["soll"], 8, WEISS)
            for i, (name, wert) in enumerate((
                    ("Strecke", s.einheit.strecke(s.reststrecke())
                     if s.pos else "–"), ("Zeit", uhr(rest)),
                    ("Lohn", euro(s.lohn())), ("Crashs", a["crashs"]))):
                x = LINKS + 40 + i * 350
                t.text(x, y + h - 84, wert, 46, WEISS, art="zahl", platz=330)
                t.text(x, y + h - 36, name, 20, "#c9ced8")
        self.knopf(t, LINKS, y + h + 16, 470, "Weiterfahren", self.schliessen,
                   h=96, art="akzent", symbol="weiter", tut="Weiterfahren",
                   name="job0", hilfe="Zurück ins Spiel.")
        self.knopf(t, LINKS + 485, y + h + 16, 470, "Auftrag abbrechen",
                   lambda: self.fragen(
                       "Auftrag abbrechen?", "Du bekommst kein Geld und deine "
                       "Serie beginnt von vorn.", "Abbrechen", s.abbrechen),
                   h=96, symbol="kreuz", hilfe="Deine Serie beginnt dann von "
                   "vorn.")
        self.bonus_kachel(t, LINKS + 970, y + h + 16)

    def bonus_kachel(self, t, x, y):
        s = self.spiel
        with self.kachel(t, x, y, 470, 96):
            t.text(x + 24, y + 34, f"Dein Bonus: +{round(s.bonus() * 100)} % "
                   "Lohn", 22, art="fett")
            t.text(x + 24, y + 66, f"Serie {s.serie}, jeder Auftrag ohne Crash "
                   "zählt", 18, "grau", platz=430)

    # ---------- Navigation ----------
    def navi_name(self):
        """Name vom Ziel, GROSSE Rufe wie „RENNEN“ werden normal."""
        name = self.spiel.navi[0]
        return name.capitalize() if name.isupper() else name

    def navi(self, t):
        s, b = self.spiel, 470
        with self.kachel(t, LINKS, OBEN, b, 250, farbe=None):
            self.bunt(t, LINKS, OBEN, b, 250, "akzent", "pfeile")
            self.aufkleber(t, "karte", LINKS + b - 100, OBEN + 150, 190, -6)
            if s.navi:
                t.text(LINKS + 28, OBEN + 46, "Du fährst nach", 21, "auf_akzent")
                t.text(LINKS + 26, OBEN + 92, gross(self.navi_name()), 38,
                       "auf_akzent", art="titel", platz=b - 60)
                if s.pos:
                    t.text(LINKS + 26, OBEN + 150, s.einheit.strecke(
                        s.reststrecke()), 44, "auf_akzent", art="zahl")
            else:
                t.text(LINKS + 26, OBEN + 62, "WOHIN?", 54, "auf_akzent",
                       art="titel")
                t.absatz(LINKS + 28, OBEN + 112, "Wähle rechts ein Ziel. Das geht "
                         "auch mitten im Auftrag.", 21, 250, "auf_akzent")
        y = OBEN + 264
        self.knopf(t, LINKS, y, b, "Route beenden", s.navi_beenden,
                   bool(s.navi) and not s.schlepp, 62, symbol="kreuz")
        self.knopf(t, LINKS, y + 76, b, "Ort hier merken", s.ort_merken,
                   bool(s.pos), 62, symbol="stern",
                   hilfe="Speichert, wo du gerade stehst.")
        with self.kachel(t, LINKS, y + 152, b, UNTEN - y - 152):
            t.text(LINKS + 24, y + 182, "EIGENE ORTE", 21, art="titel")
            if not s.orte:
                t.absatz(LINKS + 24, y + 216, "Merk dir Lieblingsplätze und fahr "
                         "später wieder hin.", 19, b - 48)
            for i, (name, _, _) in enumerate(s.orte):
                x, oben = LINKS + 18 + i % 2 * 218, y + 202 + i // 2 * 34
                self.zone(x, oben, 212, 30, lambda i=i: s.ort_vergessen(i),
                          tut="Löschen", hilfe=f"Löscht {name}.", rund=3)
                t.text(x + 6, oben + 15, name, 18, platz=170)
                t.symbol("kreuz", x + 196, oben + 15, 17, "matt")
        ziele = s.navi_ziele()[:22]
        for i, (name, zusatz, ort, freund) in enumerate(ziele):
            x, y = 564 + i // 11 * 485, OBEN + i % 11 * 57.4
            with self.kachel(t, x, y, 471, 50, lambda z=(name, ort, freund):
                             s.navi_starten(*z), r=4, tut="Route starten",
                             name=f"ziel{i}"):
                t.symbol(navi_bild(name, zusatz), x + 30, y + 25, 28,
                         "akzent" if s.navi and s.navi[1] == ort else "tinte")
                weg = (s.einheit.strecke(math.dist(ort, s.pos)) if s.pos else "")
                t.text(x + 455, y + 25, weg, 20, "grau", "r", "zahl")
                platz = 360 - t.breite(weg, 20, "zahl")
                t.text(x + 56, y + 25, name, 21, art="fett", platz=platz)
                links = x + 66 + t.breite(name, 21, "fett")
                if links + t.breite(zusatz, 17) < x + 56 + platz:
                    t.text(links, y + 25, zusatz, 17, "grau")

    # ---------- Tagesaufgaben und Tagesziele ----------
    def aufgabenseite(self, t):
        s, b, h = self.spiel, 470, 330
        s.neuer_tag()
        for i, (nr, stand) in enumerate(s.tag["stand"].items()):
            text, name, ziel, geld = grind.AUFGABEN[int(nr)]
            x, fertig = LINKS + i * (b + 15), stand >= ziel
            with self.kachel(t, x, OBEN, b, h, schauen,
                             hilfe="Jeden Tag um Mitternacht gibt es drei neue "
                             "Aufgaben.") as nah:
                self.aufkleber(t, ("klemmbrett", "zeitpuffer", "medaille")[i],
                               x + b - 88, OBEN + 92, 140, 4, nah)
                t.text(x + 28, OBEN + 48, f"Aufgabe {i + 1}", 21, "grau")
                t.absatz(x + 28, OBEN + 96, s.einheit.aufgabe(text, name, ziel),
                         30, b - 210, "tinte", 1.25, "fett")
                t.text(x + 28, OBEN + 200, s.einheit.zaehler(name, stand, ziel),
                       44, art="zahl")
                t.text(x + b - 28, OBEN + 200, "+" + euro(geld), 24, "grau", "r",
                       "zahl")
                self.balken(t, x + 28, OBEN + 236, b - 56, stand / ziel,
                            "gruen" if fertig else "akzent", 16)
                if fertig:
                    self.geschafft(t, x + 28, OBEN + 270, b - 56, 40)
        y, geld = OBEN + h + 16, s.solo_tag.get("geld", 0)
        stufe = s.solo_tag.get("stufe", 0)
        b, h = RECHTS - LINKS, UNTEN - y
        with self.kachel(t, LINKS, y, b, h, schauen,
                         hilfe="Zählt alles, was du heute mit Lieferungen "
                         "verdienst."):
            t.text(LINKS + 32, y + 50, "TAGESZIELE", 32, art="titel")
            t.text(LINKS + 32, y + 90, "Verdiene heute genug, dann gibt es etwas "
                   "obendrauf.", 21, "grau")
            t.text(RECHTS - 32, y + 62, euro(geld), 48, anker="r", art="zahl")
            breit = (b - 64 - 2 * 12) / 3
            for i, (ziel, lohn) in enumerate(leben.SOLOZIELE):
                x, da = LINKS + 32 + i * (breit + 12), i < stufe
                vorher = leben.SOLOZIELE[i - 1][0] if i else 0
                self.balken(t, x, y + 138, breit, (geld - vorher)
                            / (ziel - vorher), "gruen" if da else "akzent", 20)
                t.text(x, y + 194, euro(ziel), 28, art="zahl")
                t.text(x, y + 230, "Geschafft" if da else f"+{euro(lohn)}", 20,
                       "gruen" if da else "grau")
                if da:
                    t.symbol("haken_kreis", x + breit - 20, y + 200, 40, "gruen")

    # ---------- Erfolge ----------
    def erfolge(self, t):
        s, b, h = self.spiel, 470, 307
        for i, (name, (titel, ziele)) in enumerate(grind.ERFOLGE.items()):
            x, y = LINKS + i % 3 * (b + 15), OBEN + i // 3 * (h + 14)
            n, wert = s.erreicht.get(name, 0), s.zahlen.get(name, 0)
            alle, ziel = n >= len(ziele), ziele[min(n, len(ziele) - 1)]
            if name == "km" and s.einheit.weit == "mi":
                titel = "Meilen"
            preis = f"Die nächste Stufe bringt {euro(500 * (n + 1) ** 2)}."
            with self.kachel(t, x, y, b, h, schauen, hilfe="Alle Stufen geschafft."
                             if alle else preis) as nah:
                t.symbol("flamme_level", x + 86, y + 88, 124 * (1 + 0.05 * nah),
                         "gold" if n else "leise")
                t.symbol(kurier_bilder.ERFOLGE[name], x + 86, y + 88, 62,
                         SCHWARZ if n else "matt")
                t.text(x + 170, y + 66, gross(titel), 28, art="titel",
                       platz=b - 194)
                t.text(x + 170, y + 104, f"Stufe {n} von {len(ziele)}", 21,
                       "grau")
                self.stufen(t, x + 28, y + 174, b - 56, len(ziele), n, "gold", 14)
                if alle:
                    self.geschafft(t, x + 28, y + 230, b - 56, 44)
                    continue
                self.balken(t, x + 28, y + 210, b - 56, wert / ziel, h=8)
                t.text(x + 28, y + 258, s.einheit.zaehler(name, wert, ziel), 34,
                       art="zahl")
                t.text(x + b - 28, y + 260, "+" + euro(500 * (n + 1) ** 2), 22,
                       "grau", "r", "zahl")

    # ---------- Zahlen ----------
    def statistik(self, t):
        s = self.spiel
        e, z = s.einheit, s.zahlen
        schnitt = s.sterne / s.fahrten if s.fahrten else 0
        werte = [("kurier", "Lieferungen", zahl(s.fahrten)),
                 ("stern", "Sterne im Schnitt",
                  f"{schnitt:.2f}".replace(".", sprache.komma) if s.fahrten else "–"),
                 ("tempo", "Mit Auftrag gefahren",
                  f"{zahl(e.km(z.get('km', 0)))} {e.weit}"),
                 ("haken_kreis", "Ohne Crash", zahl(z.get("sauber", 0))),
                 ("feuerwerk", "Beste Serie", zahl(z.get("beste_serie", 0))),
                 ("nacht", "Nachts geliefert", zahl(z.get("nacht", 0))),
                 ("jagd", "Polizei abgehängt", zahl(z.get("flucht", 0))),
                 ("muenzen", "Heute verdient",
                  euro(s.solo_tag.get("geld", 0)))]
        b = 350
        with self.kachel(t, LINKS, OBEN, 714, UNTEN - OBEN, schauen):
            for i, (bild, name, wert) in enumerate(werte):
                y = OBEN + 42 + i * 78.5
                if i:
                    t.rect(LINKS + 28, y - 39, 658, 1.5, "leise")
                t.symbol(bild, LINKS + 50, y, 36, "akzent")
                t.text(LINKS + 86, y, name, 24)
                t.text(LINKS + 686, y, wert, 32, anker="r", art="zahl")
        x, b, h = 808, 174, 148.5
        for i, typ in enumerate(list(pro.JOBS)[:16]):
            links, y = x + i % 4 * (b + 5.3), OBEN + i // 4 * (h + 11.3)
            anzahl = int(z.get(typ, 0))
            with self.kachel(t, links, y, b, h, schauen, hilfe=pro.JOBS[typ][4]):
                if anzahl:
                    self.job_feld(t, typ, links + 16, y + 16, 58)
                else:
                    t.rect(links + 16, y + 16, 58, 58, "feld", r=5)
                    t.symbol(kurier_bilder.JOBS[typ], links + 45, y + 45, 38,
                             "matt")
                t.text(links + b - 16, y + 45, anzahl, 38, "tinte" if anzahl
                       else "matt", "r", "zahl")
                t.text(links + 16, y + 112, typ, 18, "tinte" if anzahl else
                       "grau", art="fett", platz=b - 28)
