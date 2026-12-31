"""Seiten im Shop: Häuser, Geschäfte, Extras, Upgrades, Schwarzmarkt, Kredit."""
import math

import kurier_grind as grind
import kurier_handel as handel
import kurier_laden as laden
import kurier_leben as leben
import kurier_stil as stil
from horizon_basis import schauen
from horizon_menue import LINKS, OBEN, RECHTS, UNTEN
from kurier_stil import SCHWARZ, WEISS, euro, gross


class Shop:
    """Ergänzt die Klasse Design."""

    # ---------- Häuser ----------
    def haeuser(self, t):
        s, h = self.spiel, UNTEN - OBEN
        with self.kachel(t, LINKS, OBEN, 400, h, s.miete_abholen, None,
                         aktiv=s.miete >= 1, tut="Miete abholen",
                         hilfe="Legt die Miete auf dein Konto.") as nah:
            self.szene(t, LINKS, OBEN, 400, h, self.ort_jetzt("ort_kirsche"), 0.6,
                       2)
            self.aufkleber(t, "Villa", LINKS + 214, UNTEN - 158, 286, 0, nah)
            t.text(LINKS + 28, OBEN + 46, "MIETE", 29, WEISS, art="titel")
            t.text(LINKS + 26, OBEN + 116, euro(s.miete), 58, WEISS, art="zahl",
                   platz=348)
            t.text(LINKS + 28, OBEN + 172, f"{euro(s.miete_rate())} je Stunde",
                   23, WEISS, art="fett")
            t.text(LINKS + 28, OBEN + 206, f"Voll nach {laden.MIETE_STUNDEN} "
                   "Stunden", 21, "#e8eaef")
        b, hoch = 506, (h - 4 * 12) / 5
        for i, (name, preis) in enumerate(laden.HAEUSER.items()):
            x, y = LINKS + 414 + i % 2 * (b + 14), OBEN + i // 2 * (hoch + 12)
            da = name in s.haeuser
            with self.kachel(t, x, y, b, hoch, lambda n=name: s.haus_kaufen(n),
                             name=f"haus{i}", tut="Kaufen",
                             aktiv=not da and s.konto >= preis,
                             hilfe=f"Bringt in {name} 5 % mehr Lohn und jede "
                             "Stunde Miete.") as nah:
                self.aufkleber(t, "Villa" if preis >= 200000 else "Haus", x + 62,
                               y + hoch / 2, 100, 0, nah)
                t.text(x + 126, y + 40, name, 25, art="fett", platz=230)
                t.text(x + 126, y + 74, f"{euro(preis * laden.MIETE)} je Stunde",
                       19, "grau")
                if da:
                    t.symbol("haken_kreis", x + b - 146, y + hoch / 2, 30, "gruen")
                    t.text(x + b - 24, y + hoch / 2, "Gehört dir", 20, "gruen",
                           "r", "fett")
                else:
                    t.text(x + b - 24, y + hoch / 2, euro(preis), 25,
                           "tinte" if s.konto >= preis else "matt", "r", "zahl")

    # ---------- Geschäfte ----------
    def geschaefte(self, t):
        s, seite = self.spiel, self.unter.get("Geschäfte", 0)
        alle = s.alle_geschaefte()  # die nächsten zuerst
        liste = [g for g in alle if (True, g[0] == "Tankstelle",
                                     g[0] == "Mechaniker", s.besitzt(g[1])
                                     )[seite]][:8]
        if alle and not liste:
            self.leere_seite(t, "NOCH KEINS GEKAUFT", "Fahr zu einer Tankstelle "
                             "oder Werkstatt. Dort kannst du sie kaufen.",
                             "Tankstelle")
        elif not liste:
            self.leere_seite(t, "NOCH KEINE GESCHÄFTE", "Tankstellen und "
                             "Werkstätten erscheinen hier, sobald sie in der "
                             "Karte gesetzt sind.", "Tankstelle")
        b, h = 713, (UNTEN - OBEN - 3 * 14) / 4
        for i, (art, ort) in enumerate(liste):
            x, y = LINKS + i % 2 * (b + 14), OBEN + i // 2 * (h + 14)
            da, preis = s.besitzt(ort), laden.GESCHAEFTE[art]
            hier = bool(s.pos) and math.dist(ort, s.pos) < 60
            kaufen = hier and not da
            with self.kachel(t, x, y, b, h, (
                    lambda a=art, o=ort: s.geschaeft_kaufen(a, o)) if kaufen else
                    (lambda a=art, o=ort: s.navi_starten(a, o)), name=f"laden{i}",
                    tut="Kaufen" if kaufen else "Route starten",
                    aktiv=not kaufen or s.konto >= preis,
                    hilfe="Gratis tanken und jede Stunde Einnahmen."
                    if art == "Tankstelle" else "Warten zum halben Preis und jede "
                    "Stunde Einnahmen.") as nah:
                self.aufkleber(t, art, x + 82, y + h / 2, 132, 0, nah)
                t.text(x + 166, y + 46, art, 28, art="fett")
                t.text(x + 166, y + 82, s.lage(ort), 21, "grau", platz=b - 360)
                if s.pos:
                    t.text(x + 166, y + 114, "Du bist hier" if hier else
                           s.einheit.strecke(math.dist(ort, s.pos)), 20,
                           "akzent" if hier else "grau", art="fett")
                if da:
                    t.symbol("haken_kreis", x + b - 154, y + h / 2, 34, "gruen")
                t.text(x + b - 28, y + h / 2, "Gehört dir" if da else euro(preis),
                       22 if da else 28, "gruen" if da else "tinte", "r",
                       "fett" if da else "zahl")

    def leere_seite(self, t, titel, text, bild):
        b, h = RECHTS - LINKS, 340
        with self.kachel(t, LINKS, OBEN, b, h, farbe=None):
            self.bunt(t, LINKS, OBEN, b, h, "akzent")
            self.aufkleber(t, bild, RECHTS - 210, OBEN + h / 2, 290)
            t.text(LINKS + 48, OBEN + 118, titel, 54, "auf_akzent", art="titel",
                   platz=940)
            t.absatz(LINKS + 50, OBEN + 182, text, 26, 860, "auf_akzent")

    # ---------- Extras ----------
    def extras(self, t):
        s, b, h = self.spiel, 713, 307
        for i, (name, (titel, text, preis, menge, hoechstens)) in enumerate(
                laden.EXTRAS.items()):
            x, y = LINKS + i % 2 * (b + 14), OBEN + i // 2 * (h + 14)
            da, voll = s.extras[name], s.extras[name] + menge > hoechstens
            with self.kachel(t, x, y, b, h, lambda n=name: s.extra_kaufen(n),
                             name=f"extra{i}", tut="Kaufen",
                             aktiv=not voll and s.konto >= preis,
                             hilfe=f"Höchstens {hoechstens} auf Vorrat.") as nah:
                farbe = ("#ffd200", "#35d6ff", "#ff5fa6", "#9a7bff")[i]
                t.rect(x, y, 260, h, farbe, r=6)
                t.muster("punkte", x, y, 260, h, 16, SCHWARZ, 0.08, 6)
                self.aufkleber(t, name, x + 130, y + h / 2, 206, 0, nah)
                t.text(x + 290, y + 52, gross(titel), 31, art="titel", platz=400)
                t.absatz(x + 290, y + 100, text, 22, 390)
                t.text(x + 290, y + 196, f"Vorrat: {da}", 22,
                       "tinte" if da else "matt", art="fett")
                t.text(x + 290, y + h - 48, "Mehr geht nicht" if voll else
                       euro(preis), 34 if not voll else 25,
                       "tinte" if s.konto >= preis and not voll else "matt",
                       art="zahl")

    # ---------- Upgrades ----------
    def upgrades(self, t):
        s, b, h = self.spiel, 470, UNTEN - OBEN
        farben = ("#ffd200", "akzent", "#35d6ff")
        for i, (name, (wirkung, grundpreis)) in enumerate(grind.UPGRADES.items()):
            x, stufe = LINKS + i * (b + 15), s.upgrades.get(name, 0)
            voll, preis = stufe >= grind.MAX_STUFE, grundpreis * (stufe + 1)

            def kaufen(i=i):
                s.kauf = i
                s.upgrade_kaufen()

            with self.kachel(t, x, OBEN, b, h, kaufen, name=f"upgrade{i}",
                             tut="Kaufen", aktiv=not voll and s.konto >= preis,
                             hilfe="Upgrades gelten für immer und in jedem Auto."
                             ) as nah:
                farbe = t.farbe(farben[i])[0]
                t.rect(x, OBEN, b, 300, farbe, r=6)
                t.rect(x, OBEN + 288, b, 12, farbe)
                t.muster("paket", x, OBEN, b, 300, 140, stil.auf(farbe), 0.08, 6)
                self.aufkleber(t, name, x + b / 2, OBEN + 152, 240, 0, nah)
                t.text(x + 32, OBEN + 350, gross(name), 38, art="titel")
                t.text(x + 32, OBEN + 394, f"{wirkung} je Stufe", 24, "grau")
                self.stufen(t, x + 32, OBEN + 430, b - 64, grind.MAX_STUFE, stufe,
                            h=18)
                t.text(x + 32, OBEN + 476, f"Stufe {stufe} von {grind.MAX_STUFE}",
                       21, "grau")
                if voll:
                    self.geschafft(t, x + 32, OBEN + h - 88, b - 64, 56,
                                   "Voll ausgebaut")
                    continue
                kann = s.konto >= preis
                t.rect(x + 32, OBEN + h - 92, b - 64, 62, "knopf" if kann
                       else "feld", r=4)
                t.text(x + b / 2, OBEN + h - 61, euro(preis), 30,
                       "knopftext" if kann else "matt", "m", "zahl")

    # ---------- Schwarzmarkt ----------
    def schwarzmarkt(self, t):
        s, orte, hier = self.spiel, self.spiel.haendler(), self.spiel.haendler_hier()
        ausbau = s.koffer + 1 < len(handel.KOFFERRAUM)
        plaetze, preis = handel.KOFFERRAUM[min(s.koffer + 1,
                                               len(handel.KOFFERRAUM) - 1)]
        h = UNTEN - OBEN
        with self.kachel(t, LINKS, OBEN, 330, h, s.koffer_ausbauen, None,
                         aktiv=ausbau and s.konto >= preis, tut="Ausbauen",
                         hilfe=f"Ausbau auf {plaetze} Plätze kostet {euro(preis)}."
                         if ausbau else "Größer geht der Kofferraum nicht."
                         ) as nah:
            self.szene(t, LINKS, OBEN, 330, h, "ort_nacht", schatten=2)
            self.held(t, "Unbekannt", LINKS + 336, UNTEN, 330)
            t.text(LINKS + 26, OBEN + 46, "KOFFERRAUM", 27, WEISS, art="titel")
            t.text(LINKS + 24, OBEN + 108, f"{s.geladen()} / {s.platz()}", 56,
                   WEISS, art="zahl")
            t.text(LINKS + 26, OBEN + 158, f"Wert ca. {euro(s.warenwert())}", 21,
                   WEISS)
            t.absatz(LINKS + 26, OBEN + 202, "Ab 1.500 € Ware kann dich die "
                     "Polizei anhalten.", 19, 270, "#c9ced8")
            if ausbau:
                t.text(LINKS + 26, OBEN + 282, f"Ausbau {euro(preis)}", 21,
                       "akzent", art="fett")
        if not orte:
            x = LINKS + 344
            with self.kachel(t, x, OBEN, RECHTS - x, 150):
                t.text(x + 32, OBEN + 54, "Kein Händler da", 30, art="fett")
                t.text(x + 32, OBEN + 98, "Händler stehen an Lieferzielen. Es "
                       "sind noch keine gesetzt.", 22, "grau")
            return
        for i, ware in enumerate(handel.WAREN):
            self.ware_zeile(t, LINKS + 344, OBEN + i * 92, 1096, 82, ware, orte,
                            hier)
        y = OBEN + len(handel.WAREN) * 92 + 6
        with self.kachel(t, LINKS + 344, y, 1096, UNTEN - y):
            t.text(LINKS + 372, y + (UNTEN - y) / 2, f"Du stehst beim Händler in "
                   f"{hier}." if hier else "Fahr zu einem Händler. Er wechselt "
                   f"jeden Tag den Platz, neue Preise alle {handel.PREIS_STUNDEN} "
                   "Stunden.", 21, "grau", platz=1040)

    def ware_zeile(self, t, x, y, b, h, ware, orte, hier):
        s, menge = self.spiel, self.spiel.ware.get(ware, 0)
        preise = sorted((s.warenpreis(g, ware), g) for g in orte)
        with self.kachel(t, x, y, b, h):
            self.aufkleber(t, ware, x + 52, y + h / 2, 80)
            t.text(x + 106, y + 29, ware, 24, art="fett", platz=230)
            t.text(x + 106, y + 58, f"{menge} dabei, bezahlt "
                   f"{euro(s.einkauf[ware])}" if menge else "Nichts dabei", 17,
                   "grau", platz=260)
        if hier:
            kauf, geld = s.warenpreis(hier, ware), s.warenpreis(hier, ware, True)
            self.knopf(t, x + 380, y + 15, 220, f"Kaufen {euro(kauf)}",
                       lambda: s.handeln(ware, 1),
                       s.konto >= kauf and s.geladen() < s.platz(), 52,
                       "akzent", tut="Kaufen")
            self.knopf(t, x + 612, y + 15, 240, f"Verkaufen {euro(geld)}",
                       lambda: s.handeln(ware, -1), menge > 0, 52,
                       tut="Verkaufen")
            t.text(x + b - 24, y + 27, f"Am teuersten in {preise[-1][1]}", 16,
                   "grau", "r", platz=210)
            t.text(x + b - 24, y + 56, euro(preise[-1][0]), 23, anker="r",
                   art="zahl")
            return
        for links, wort, (preis, g), farbe in (
                (x + 380, "Billig", preise[0], "gruen"),
                (x + 734, "Teuer", preise[-1], "akzent")):
            with self.kachel(t, links, y + 9, 346, h - 18, lambda g=g:
                             s.navi_starten(f"Händler {g}", orte[g]), "feld", 4,
                             tut="Route starten", hilfe=f"Route zum Händler in "
                             f"{g}."):
                t.symbol("ort", links + 28, y + h / 2, 28, farbe)
                t.text(links + 52, y + 29, f"{wort} in {g}", 17, "grau",
                       platz=280)
                t.text(links + 52, y + 55, euro(preis), 23, art="zahl")

    # ---------- Kredit ----------
    def kredit(self, t):
        s, b = self.spiel, RECHTS - LINKS
        with self.kachel(t, LINKS, OBEN, b, 290, (lambda: s.tilgen(s.schulden))
                         if s.schulden else schauen, None,
                         tut="Alles abzahlen",
                         aktiv=s.konto >= s.schulden,
                         hilfe="Zahlt den ganzen Rest auf einmal." if s.schulden
                         else "Du hast keine Schulden."):
            self.szene(t, LINKS, OBEN, b, 290, "ort_tag", 0.8, 0.7)
            self.held(t, "Bank", RECHTS - 40, OBEN + 290, 306)
            if s.schulden:
                t.text(LINKS + 38, OBEN + 52, "NOCH ZU ZAHLEN", 26, WEISS,
                       art="titel")
                t.text(LINKS + 36, OBEN + 122, euro(s.schulden), 72, WEISS,
                       art="zahl")
                self.balken(t, LINKS + 38, OBEN + 178, 860,
                            1 - s.schulden / max(1, s.kredit), "akzent", 16,
                            WEISS, 0.30)
                t.text(LINKS + 38, OBEN + 232, "Von jeder Lieferung gehen "
                       f"{handel.TILGUNG * 100:.0f} % in die Rückzahlung.", 24,
                       WEISS)
            else:
                t.text(LINKS + 36, OBEN + 92, "SCHULDENFREI", 64, WEISS,
                       art="titel")
                t.absatz(LINKS + 38, OBEN + 152, "Du bekommst das Geld sofort und "
                         "zahlst mit jeder Lieferung zurück. Keine Frist, keine "
                         "weiteren Zinsen.", 25, 760, WEISS)
        y, h, breit = OBEN + 304, UNTEN - OBEN - 304, 470
        for i, (summe, zins, level) in enumerate(handel.KREDITE):
            x, frei = LINKS + i * (breit + 15), s.level() >= level
            with self.kachel(t, x, y, breit, h, lambda i=i: s.kredit_nehmen(i),
                             name=f"kredit{i}", tut="Aufnehmen",
                             aktiv=frei and not s.schulden,
                             hilfe="Erst den alten Kredit abzahlen."
                             if s.schulden else f"Du bekommst {euro(summe)} "
                             "sofort." if frei else f"Ab Level {level}."
                             ) as nah:
                self.aufkleber(t, "sparschwein", x + breit - 104, y + h - 104,
                               150 + 18 * i, 0, nah, 1.0 if frei else 0.35)
                t.text(x + 32, y + 70, euro(summe), 48, "tinte" if frei else
                       "matt", art="zahl")
                t.text(x + 32, y + 128, f"Zurück: {euro(round(summe * (1 + zins)))}",
                       23, "grau")
                t.text(x + 32, y + 162, f"{zins * 100:.0f} % Zinsen, einmalig", 21,
                       "grau")
                if not frei:
                    t.symbol("schloss", x + 46, y + h - 46, 28, "matt")
                    t.text(x + 72, y + h - 46, f"Ab Level {level}", 22, "matt",
                           art="fett")
                elif not s.schulden:
                    self.marke(t, x + 32, y + h - 48, "Verfügbar", "gruen", 19)
