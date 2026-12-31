"""Figuren, Kulissen, Aufkleber, PI-Plakette und Lizenzleiter.

Die Bilder liegen im Ordner "bilder", wer wie aussieht steht in kurier_bilder.py.
"""
import kurier_bilder
import kurier_fahrt as fahrt
import kurier_klasse
import kurier_pro as pro
import kurier_stil as stil
from horizon_basis import Bausteine
from kurier_stil import SCHWARZ, WEISS, euro

# Hintergrundfarben der kleinen Bilder, jede Figur behält ihre
BUNT = ["#d0f531", "#ff5fa6", "#ffd200", "#35d6ff", "#9a7bff", "#ff8a3d"]
IM_DUNKELN = {"Unbekannt", "Der Schatten", "Räuber"}


class Figuren(Bausteine):
    """Zweite Schicht der Klasse Design."""

    # ---------- Figuren ----------
    def portraet(self, t, name, x, y, b, h, raus=0.0, r=4, alpha=1.0):
        """Figur in einem farbigen Feld. raus = Kopf ragt oben heraus (0.1)."""
        bilder = kurier_bilder.figur(name)
        wer = kurier_bilder.GLEICH.get(name, name)
        farbe = ("#23262f" if wer in IM_DUNKELN else "#2f6bff"
                 if wer == "Polizei" else BUNT[sum(map(ord, wer)) % len(BUNT)])
        t.rect(x, y, b, h, farbe if bilder else "akzent", alpha, r=r)
        t.muster("punkte", x, y, b, h, 15, "#000000", 0.10 * alpha, r)
        if name in kurier_bilder.SPRECHER:
            t.symbol(kurier_bilder.SPRECHER[name], x + b / 2, y + h / 2,
                     min(b, h) * 0.62, "auf_akzent", alpha)
            return
        if not bilder:  # z. B. ein Freund: Anfangsbuchstabe
            t.text(x + b / 2, y + h / 2, name[:1].upper(), min(b, h) * 0.56,
                   "auf_akzent", "m", "titel", alpha)
            return
        mehr = h * raus
        # hohe Felder zeigen auch die Schultern, kleine nur das Gesicht
        zeigen = min(0.80, max(0.62, 0.62 + 0.42 * (h / b - 1.2)))
        hoch = max((h + mehr) / zeigen, b * 1.04 * kurier_bilder.FIGUR_HOCH)
        breit = hoch / kurier_bilder.FIGUR_HOCH
        t.bild(bilder[0], x + b / 2 - breit / 2, y - mehr - hoch * 0.05, breit,
               alpha=alpha, fenster=(x, y - mehr, b, h + mehr, r))

    def ort_jetzt(self, ort):
        """Hintergrund passend zur Tageszeit im Spiel."""
        dunkel = self.spiel.dunkel()
        if dunkel and ort in ("ort_tag", "ort_abend", "ort_kirsche"):
            return "ort_nacht"
        return "ort_tag" if dunkel is False and ort == "ort_nacht" else ort

    def held(self, t, name, rechts, unten, hoch, fenster=None):
        """Große Figur, die auf der Unterkante einer Kachel steht."""
        bilder = kurier_bilder.figur(name)
        if bilder:
            breit = hoch / kurier_bilder.FIGUR_HOCH
            t.bild(bilder[0], rechts - breit, unten - hoch, breit,
                   fenster=fenster)

    def szene(self, t, x, y, b, h, ort, lage=0.6, schatten=0.85, r=6, zoom=1.0):
        """Gemalter Hintergrund, links dunkler, damit man die Schrift liest."""
        breit = max(b, h * 16 / 9) * zoom
        t.bild(ort, x - (breit - b) / 2, y - (breit * 9 / 16 - h) * lage, breit,
               fenster=(x, y, b, h, r))
        if schatten:  # über 1 reicht das Dunkle bis zum rechten Rand
            ende = 0.80 * max(0.0, 1 - 1 / schatten)
            t.verlauf(x, y, b * min(1, schatten), h, "#000000", "#000000", r,
                      0.80, ende, "rechts")

    # ---------- Gegenstände ----------
    @staticmethod
    def aufkleber(t, name, x, y, g, dreh=0.0, nah=0.0, alpha=1.0):
        """Aufkleber, (x, y) ist die Mitte. Wackelt, wenn er gewählt ist."""
        bild = kurier_bilder.ding(name)
        g *= 1 + 0.07 * nah
        dreh += 5 * nah
        t.bild(bild, x - g / 2, y - g / 2, g, alpha=alpha, dreh=dreh)

    @staticmethod
    def stempel(t, gebiet, x, y, g, farbe=None, alpha=1.0, dreh=0.0):
        name, eigen = kurier_bilder.STEMPEL[gebiet]
        if not farbe and stil.auf(t.farbe("tinte")[0]) == SCHWARZ:
            t.kreis(x, y, g * 0.485, WEISS, alpha)  # dunkles Design
        t.symbol(name, x, y, g, farbe or eigen, alpha, dreh)

    @staticmethod
    def job_feld(t, typ, x, y, g, r=5, alpha=1.0):
        """Quadrat in der Farbe vom Job mit seinem Symbol, (x, y) = Ecke."""
        farbe = pro.JOBS[typ][0]
        t.rect(x, y, g, g, farbe, alpha, r)
        t.symbol(kurier_bilder.JOBS[typ], x + g / 2, y + g / 2, g * 0.66,
                 stil.auf(farbe), alpha)

    # ---------- Dein Auto ----------
    @staticmethod
    def plakette(t, x, y, h, pi):
        """Klasse und PI: farbiges Feld mit Buchstabe, daneben die Zahl.

        y ist die Oberkante. Gibt das rechte Ende zurück.
        """
        name, _, farbe, tinte = kurier_klasse.klasse(pi)
        links, rechts, rand = h * 1.10, h * 1.66, h * 0.08
        t.rect(x, y, links + rechts, h, farbe, r=h * 0.12)
        t.rect(x + links, y + rand, rechts - rand, h - 2 * rand, WEISS,
               r=h * 0.06)
        t.text(x + links / 2, y + h / 2, name, h * 0.78, tinte, "m", "titel")
        t.text(x + links + (rechts - rand) / 2, y + h / 2, str(pi), h * 0.74,
               SCHWARZ, "m", "zahl")
        return x + links + rechts

    def leiter(self, t, x, y, b, pi, tinte="tinte", leise="grau", dunkel=False,
               h=16):
        """Alle Lizenzen von PI 100 bis 999, der Pfeil zeigt auf dein Auto."""
        s, teile = self.spiel, pro.v2.PI_LIMIT
        breit = (b - 4 * (len(teile) - 1)) / len(teile)
        for i, grenze in enumerate(teile):
            name, _, farbe, _ = kurier_klasse.klasse(min(grenze, 998))
            links, da = x + i * (breit + 4), i <= s.stufe
            if da:
                t.rect(links, y, breit, h, farbe, r=2)
            else:
                t.rect(links, y, breit, h, WEISS if dunkel else "leise",
                       0.28 if dunkel else 1.0, r=2)
            if i == 0 or name != kurier_klasse.klasse(teile[i - 1])[0]:
                t.text(links + 1, y + h + 19, name, 21, tinte if da else leise,
                       art="titel" if da else "fett")
        if pi:
            nr = min(len(teile) - 1, max(0, (pi - 1) // 100))
            spitze = x + nr * (breit + 4) + breit * min(1, (pi - nr * 100) / 100)
            t.poly([(spitze - 10, y - 18), (spitze + 10, y - 18),
                    (spitze, y - 4)], tinte)

    def mein_wagen(self):
        """(Nummer als Text, Daten) vom Auto, in dem du sitzt oder zuletzt saßt."""
        s = self.spiel
        nummer = s.auto or s.zuletzt
        return str(nummer), s.auto_daten(nummer)

    def wagen_name(self, nummer):
        s = self.spiel
        eigen = (s.auto_daten(nummer) or {}).get("name")
        return eigen or s.auto_original(nummer)[1] or f"Auto {nummer}"

    def wagen_text(self, t, x, y, b, g, nummer, farbe):
        """Autoname groß, notfalls in zwei Zeilen. Gibt die Unterkante zurück."""
        name = stil.gross(self.wagen_name(nummer))
        zeilen, worte = [name], name.split()
        if t.breite(name, g, "titel") > b and len(worte) > 1:
            zeilen = min(([" ".join(worte[:i]), " ".join(worte[i:])]
                          for i in range(1, len(worte))),
                         key=lambda z: max(t.breite(teil, g, "titel")
                                           for teil in z))
        g *= min(1, b / max(t.breite(zeile, g, "titel") for zeile in zeilen))
        for i, zeile in enumerate(zeilen):
            t.text(x, y + g * (0.5 + i * 0.98), zeile, g, farbe, art="titel")
        return y + g * (1 + 0.98 * (len(zeilen) - 1))

    def wagen_art(self, nummer):
        """Baujahr, Antrieb und Motor in einer Zeile."""
        s = self.spiel
        a, (jahr, name) = s.auto_daten(nummer), s.auto_original(nummer)
        teile = [f"{jahr} {name}" if a["name"] else str(jahr)] * bool(jahr)
        teile.append(fahrt.ANTRIEB[max(0, min(2, a["antrieb"]))])
        teile.append(f"{a['zylinder']} Zylinder" if a["zylinder"] else "Elektro")
        return ", ".join(teile)

    def lizenz_text(self):
        """Was du für die nächste Lizenz brauchst."""
        s, v2 = self.spiel, pro.v2
        if s.stufe >= len(v2.PREIS):
            return "Du darfst jedes Auto fahren."
        ab = v2.AB_LEVEL[s.stufe]
        return (f"Nächste Lizenz: PI {v2.PI_LIMIT[s.stufe + 1]} für "
                f"{euro(v2.PREIS[s.stufe])}"
                + (f", ab Level {ab}" if s.level() < ab else ""))
