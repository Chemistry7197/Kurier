"""Alles, was du beim Fahren siehst: Auftragskarte, Funk, Meldungen, Tankuhr.

Gerechnet wird in Bildpunkten bei 1080p, t (Flaeche) macht daraus jede Größe.
Unten links gehört der Minimap von Forza, unten rechts dem Tacho.
"""
import math

import kurier_bilder
import kurier_fahrt as fahrt
import kurier_grind as grind
import kurier_leben as leben
import kurier_pro as pro
import kurier_schnell
import kurier_stil as stil
import kurier_team
import kurier_thema
from horizon_basis import Flaeche
from kurier_stil import (BLAU, GELB, GRUEN, LIMETTE, NEBEL, RAND, ROT, SCHWARZ,
                         WEISS, euro, gross, uhr)

OBEN = 56  # Abstand vom oberen Bildrand
BERICHT_DAUER = 7.5  # Sekunden
TOAST_DAUER = 3.6
TITEL_DAUER = 3.8  # großer Name vom Auftrag beim Start
SIRENE = 7  # Sekunden: so lange spielt sie nicht noch einmal
MATT, HELLROT, HELLGRUEN = "#5a5f6c", "#ff8585", "#7df0a6"
# Karte auf dem Weg zum Abholen
ABHOLEN = {"Taxi": "Hol {} ab", "Krankentransport": "Patient abholen",
           "Abschleppdienst": "Fahr zum Pannenauto", "VIP-Shuttle":
           "Hol den Star ab", "Nachtlieferung": "Essen abholen"}
NOTENFARBE = {"S": "#ff5fa6", "A": LIMETTE, "B": BLAU, "C": WEISS}
# Anfang vom Text -> (Symbol, Überschrift, Farbe). Der Rest wird der Titel
TOASTS = [
    ("Erfolg: ", "erfolge", "Erfolg", GELB),
    ("Tagesaufgabe geschafft", "aufgaben", "Tagesaufgabe", GRUEN),
    ("Tagesziel erreicht!", "kalender", "Tagesziel", GRUEN),
    ("Teamziel erreicht!", "team", "Teamziel", GRUEN),
    ("Kapitel geschafft: ", "story", "Kapitel geschafft", None),
    ("Neuer Titel: ", "titel", "Neuer Titel", GELB),
    ("Geschenk von ", "geschenk", "Geschenk", None),
    ("Stil-Rekord: ", "drift", "Stil-Rekord", "#ff5fa6"),
    ("Taxischicht: ", "taxi", "Taxischicht", GELB),
    ("Dein Haus in ", "haus", "Neues Haus", BLAU),
    ("Tankstelle gekauft!", "tank", "Neues Geschäft", BLAU),
    ("Werkstatt gekauft!", "werkstatt", "Neues Geschäft", BLAU),
    ("Paket gefunden!", "kurier", "Fundstück", LIMETTE),
    ("Abgeschleppt und repariert: ", "werkzeug", "Werkstatt", GELB),
    ("Rennen gewonnen!", "pokal", "Rennen", GELB),
    ("Kredit abbezahlt!", "kredit", "Bank", GRUEN),
    ("Deine Firma", "firma", "Firma", LIMETTE),
    ("Entkommen!", "jagd", "Verfolgung", LIMETTE),
    ("Allen entkommen!", "jagd", "Räuberjagd", LIMETTE),
    ("Perfekter Konvoi!", "konvoi", "Konvoi", LIMETTE),
    ("Neu: ", "neu", "Neu", None)]
TITEL_ERSATZ = {"Tagesaufgabe geschafft": "Geschafft",
                "Tagesziel erreicht!": "Erreicht", "Teamziel erreicht!": "Erreicht",
                "Entkommen!": "Abgehängt", "Allen entkommen!": "Allen entkommen",
                "Rennen gewonnen!": "Gewonnen", "Paket gefunden!": "Paket gefunden",
                "Tankstelle gekauft!": "Tankstelle", "Werkstatt gekauft!":
                "Werkstatt", "Kredit abbezahlt!": "Schuldenfrei",
                "Perfekter Konvoi!": "Perfekt"}


def toast_teile(text):
    """Meldung zerlegen: (Bild, Überschrift, Titel, rechts, Farbe).

    Bild ist der Name eines Symbols oder ("figur"/"stempel", Name).
    """
    links, _, rechts = text.partition("  ")
    links, rechts = links.strip(), rechts.strip()
    if links.startswith("LEVEL"):
        return ("flamme_level", "Aufgestiegen", links.strip("!").capitalize(),
                "+2 % Lohn", LIMETTE)
    name, _, rest = links.partition(": ")
    if "Ruf-Stufe" in rest:
        return ("stempel", name), "Neuer Ruf", name, rest[4:], WEISS
    if "Herzen" in rest:
        return ("figur", name), "Stammkunde", name, rest, None
    if "Auto-Stufe" in rest:
        return "auto", "Auto-Stufe", name, rest[5:], BLAU
    if " hat jetzt Können " in links:
        name, _, zahl = links.partition(" hat jetzt Können ")
        return ("figur", name), "Mitarbeiter", name, f"Können {zahl}", None
    for anfang, bild, kopf, farbe in TOASTS:
        if links.startswith(anfang):
            titel = TITEL_ERSATZ.get(anfang) or links[len(anfang):]
            if anfang in ("Dein Haus in ", "Geschenk von "):
                titel = titel.strip("!")
            elif anfang == "Deine Firma":
                titel = links
            return bild, kopf, titel, rechts, farbe
    return "info", "Kurier", links, rechts, None


class Hud:
    """Oberste Schicht der Klasse Design."""

    def __init__(self):
        super().__init__()
        self.toast, self.toast_seit = "", 0.0
        self.gespielt = set()  # Töne, die zu etwas schon zu hören waren
        self.gewarnt = {}  # Blitzer: wann sein Schild zuletzt zu sehen war
        self.verfolger, self.sirene_seit = None, 0.0
        self.winkel = 0.0  # Richtungspfeil, dreht sich weich mit
        self.karte_von, self.karte_seit = None, 0.0
        self.karte_ende = 0  # rechter Rand der Auftragskarte
        self.geld_ziel, self.geld_seit = self.spiel.konto, 0.0
        self.geld_plus = 0
        self.rechts_y = float(OBEN)
        self.schild_y = OBEN + 58.0

    def eng(self, b):
        """Kein Platz mehr neben der Auftragskarte? Dann rutscht alles darunter."""
        return b / 2 - 300 < self.karte_ende

    def berichtet(self):
        """Ist gerade die Zusammenfassung einer Lieferung zu sehen?"""
        r = self.spiel.bericht
        return bool(r) and self.jetzt - r["seit"] < BERICHT_DAUER

    def einmal(self, schluessel, ton):
        """Ton genau einmal abspielen, z. B. je Stern im Bericht."""
        if schluessel not in self.gespielt:
            if len(self.gespielt) > 300:
                self.gespielt.clear()
            self.gespielt.add(schluessel)
            self.ton(ton)

    def hud(self, st, W, H):
        s = self.spiel
        self.neues_bild()
        gr = s.opt["groesse"]
        k = H / 1080 * gr
        t = Flaeche(st, k, 0, 0, {**kurier_thema.DUNKEL, "akzent": self.akzent,
                                  "auf_akzent": stil.auf(self.akzent)})
        b, h = W / k, H / k
        self.unten = lambda px: h - px / gr  # Höhe über Forzas eigenem HUD
        self.rand = lambda px: b - px / gr
        if s.fahndung:
            self.blaulicht(t, b, h)
        self.gebiet_titel(t, b)
        self.auftrag_titel(t, b, h)
        links = self.fuehrung(t, b)
        self.konto(t, b)
        self.rechte_spalte(t, b)
        self.trickanzeige(t, b, h)
        self.cockpit(t, b, h)
        self.funk(t, b)
        self.blitzerschild(t, b)
        self.meldungen(t, b, h)
        if self.schnell.offen:
            self.schnellmenue(t, links)
        blitz = 1 - (self.jetzt - s.geblitzt) / 0.35
        if 0 < blitz <= 1:  # ein kurzer, weicher Blitz
            self.einmal(("blitz", s.geblitzt), "blitz")
            t.rect(0, 0, b, h, WEISS, 0.5 * blitz)

    # ---------- Bausteine ----------
    @staticmethod
    def tafel(t, x, y, b, h, farbe=SCHWARZ, alpha=0.88, r=4):
        t.rect(x, y, b, h, farbe, alpha, r=r)

    def richtungspfeil(self, t, x, y, g, farbe):
        """Pfeil zum nächsten Wegpunkt, dreht sich weich mit."""
        ziel = self.spiel.zielwinkel()
        if ziel is None:
            t.symbol("navi", x, y, g * 1.5, farbe)
            return
        weg = (ziel - self.winkel + math.pi) % (2 * math.pi) - math.pi
        self.winkel += weg * min(1.0, self.dt * 12)
        t.poly(stil.dreh([(0, -g), (0.74 * g, 0.84 * g), (0, 0.44 * g),
                          (-0.74 * g, 0.84 * g)], x, y, self.winkel), farbe)

    @staticmethod
    def abbiegepfeil(t, x, y, g, grad, farbe):
        """Straßenpfeil: erst geradeaus, dann um grad nach rechts/links."""
        w = math.radians(max(-160, min(160, grad)))
        knick = complex(x, y - 0.05 * g)
        ende = knick + complex(math.sin(w), -math.cos(w)) * 0.55 * g
        t.linie([(x, y + g * 0.85), (knick.real, knick.imag),
                 (ende.real, ende.imag)], farbe, 0.3 * g, rund=False)
        vor = complex(math.sin(w), -math.cos(w)) * g
        quer = vor * 1j
        t.poly([(p.real, p.imag) for p in (
            ende + vor * 0.52, ende + quer * 0.48, ende - quer * 0.48)], farbe)

    # ---------- Auftrag und Navigation ----------
    def fuehrung(self, t, b):
        """Karte zum Auftrag oder zur Route. Gibt zurück, wo sie links endet."""
        s = self.spiel
        von = s.auftrag or s.navi and s.navi[0]
        if von != self.karte_von:
            self.karte_von, self.karte_seit = von, self.jetzt
        self.karte_ende = 0
        if not s.auftrag and not s.navi:
            return OBEN
        daten = self.navi_daten() if s.navi else self.auftrag_daten()
        rein = stil.sanft((self.jetzt - self.karte_seit) / 0.35)
        mitte = s.opt["tafel"] == "mitte"
        x = b / 2 - 238 if mitte else RAND
        self.karte_ende = x + (588 if daten.get("wer") else 476)
        with t.ebene(dx=0 if mitte else -90 * (1 - rein),
                     dy=-60 * (1 - rein) if mitte else 0, alpha=rein):
            unten = self.karte(t, x, OBEN, 476, **daten)
        return OBEN if mitte else unten + 24

    def karte(self, t, x, y, b, farbe, weg, bild, text, ton=NEBEL, zeit=None,
              anteil=None, sterne=None, lohn="", wer=None):
        """Links Pfeil, daneben Entfernung und Zeit, darunter Sterne und Lohn."""
        s, h = self.spiel, 96
        voll = h + (42 if sterne is not None or lohn else 0)
        if wer:
            self.portraet(t, wer, x + b + 8, y, 104, voll, 0.10, 4)
        self.tafel(t, x, y, b, h)
        t.rect(x, y, h, h, farbe, r=4)
        ansage = s.ansage() if s.opt["ansagen"] else None
        art, tinte = ansage[2] if ansage else "", stil.auf(t.farbe(farbe)[0])
        if art == "wenden":
            t.symbol("wenden", x + h / 2, y + h / 2, 66, tinte)
        elif art in ("ab", "halten"):
            grad = ansage[1]
            if abs(grad) < 35:  # sonst sieht der Pfeil gerade aus
                grad = math.copysign(35, grad)
            self.abbiegepfeil(t, x + h / 2, y + h / 2, 34, grad, tinte)
        else:
            self.richtungspfeil(t, x + h / 2, y + h / 2, 30, tinte)
        t.text(x + h + 20, y + 35, weg, 42, WEISS, art="zahl")
        if zeit is not None:
            knapp = zeit < 15
            puls = 1 + 0.08 * knapp * math.sin(self.jetzt * 9)
            t.text(x + b - 18, y + 35, uhr(zeit), 34 * puls,
                   HELLROT if knapp else WEISS, "r", "zahl")
            if knapp:
                self.einmal(("knapp", self.karte_seit), "warnung")
        if bild:
            t.symbol(bild, x + h + 32, y + 72, 25, ton)
        t.text(x + h + (52 if bild else 20), y + 72, text, 20, ton, art="fett",
               platz=b - h - (70 if bild else 38))
        if anteil is not None:
            t.rect(x + h, y + h - 5, b - h, 5, WEISS, 0.18)
            t.rect(x + h, y + h - 5, (b - h) * stil.begrenzt(anteil), 5, farbe)
        unten = y + h
        if voll > h:
            self.tafel(t, x, unten + 4, b, 38, WEISS, 0.97)
            if sterne is not None:
                self.sterne(t, x + 26, unten + 23, 13, sterne, 3, "#ffb800",
                            "#cfd3db")
            t.text(x + b - 18, unten + 23, lohn, 21, SCHWARZ, "r", "zahl")
            unten += 42
        if s.opt["ansagen"]:
            unten = self.ansage(t, x, unten + 4, b, ansage)
        return unten

    def ansage(self, t, x, y, b, ansage):
        """Streifen unter der Karte, z. B. „In 120 m rechts abbiegen“."""
        weg, _, art, _ = ansage or (1e9, 0, "", None)
        text = self.ansage_text(ansage)
        jetzt = art == "wenden" or (art in ("ab", "halten") and weg < 35)
        self.tafel(t, x, y, b, 38, "akzent" if jetzt else SCHWARZ,
                   1.0 if jetzt else 0.88)
        balken = not jetzt and art in ("ab", "halten") and weg < 400
        if balken:  # läuft voll, je näher die Kreuzung kommt
            t.rect(x, y + 33, b, 5, WEISS, 0.18)
            t.rect(x, y + 33, b * (1 - weg / 400), 5, "akzent")
        t.text(x + 18, y + (17 if balken else 19), text, 20,
               "auf_akzent" if jetzt else WEISS, art="fett", platz=b - 36)
        return y + 38

    def ansage_text(self, ansage):
        if not ansage:
            return "Folge dem Pfeil, hier ist keine Straße"
        weg, grad, art, danach = ansage
        seite = "rechts" if grad > 0 else "links"
        meter = self.spiel.einheit.strecke(round(weg, -1))
        if art == "wenden":
            return "Bitte wenden"
        if art == "strasse":
            return f"Fahr zur Straße, {meter}"
        if art == "quer":
            return f"Runter von der Straße, noch {meter}"
        if art == "ziel":
            if weg > 150:
                return f"Der Straße {meter} folgen"
            return ("Das Ziel liegt vor dir" if abs(grad) < 40
                    else f"Das Ziel liegt {seite}")
        was = (f"{seite} halten" if art == "halten"
               else f"scharf {seite} abbiegen" if abs(grad) > 115
               else f"halb {seite} abbiegen" if abs(grad) < 55
               else f"{seite} abbiegen")
        if danach:
            was += ", dann " + ("wenden" if abs(danach) > 170 else
                                "rechts" if danach > 0 else "links")
        return f"Jetzt {was}" if weg < 35 else f"In {meter} {was}"

    # ---------- Was auf der Karte steht ----------
    def auftrag_daten(self):
        """Was auf der Karte zum Auftrag steht."""
        s, a = self.spiel, self.spiel.auftrag
        rest, e = max(0, a["soll"] - a["zeit"]), s.einheit
        ton, anteil, bild = NEBEL, rest / a["soll"], kurier_bilder.JOBS[a["typ"]]
        text = s.adresse(a["ziel"])
        if a["typ"] in ("Torte", "Krankentransport") and not a["rest"]:
            text = (f"{'Torte' if a['typ'] == 'Torte' else 'Patient'} zu "
                    f"{s.zustand()} % heil")
        elif a.get("gast") and not a["rest"]:
            gast = a["gast"]
            text = (f"{gast['name']} {fahrt.WUENSCHE[gast['wunsch']][0]}, "
                    f"{gast['froh']:.0f} %")
            ton = (HELLGRUEN if gast["froh"] >= 70 else HELLROT
                   if gast["froh"] < 40 else ton)
        elif a["typ"] == "Konvoi" and s.begleiter():
            name, ort = s.begleiter()
            abstand = math.dist(ort, s.pos)
            text = f"{name} ist {e.strecke(round(abstand, -1))} entfernt"
            ton = HELLGRUEN if abstand < kurier_team.LKW_NAH else HELLROT
        elif a["typ"] == "Räuberjagd" and s.jagd:
            warten = s.jagd["start"] - self.jetzt
            text = (f"Vorsprung noch {warten:.0f} s" if warten > 0 else
                    f"Keiner darf näher als {e.strecke(kurier_team.JAGD_NAH)} ran")
            ton = HELLROT if s.jagd["nah"] else ton
        elif a["rest"] and a["typ"] in ABHOLEN:
            wer = a["gast"]["name"] if a.get("gast") else ""
            text = ABHOLEN[a["typ"]].format(wer)
        elif a["rest"]:
            text += f", noch {len(a['rest']) + 1} Stopps"
        if s.rivale and a["typ"] == "Rennen":
            vorn = s.liegt_vorn()
            text = f"{'Vor' if vorn else 'Hinter'} {s.rivale['name']}"
            ton = HELLGRUEN if vorn else HELLROT
        if a["typ"] == "Abschleppdienst" and not a["rest"]:
            text = f"Am Seil, höchstens {e.tempo(leben.SCHLEPP_TEMPO)}"
            if s.tempo * 3.6 > leben.SCHLEPP_TEMPO:
                ton = HELLROT
        if math.dist(s.pos, a["ziel"]) <= pro.basis.ZIEL_RADIUS:
            text, ton = "Jetzt anhalten", WEISS
            if a.get("lade"):
                text, anteil = s.ladetext(a), a["lade"][1]
        elif a["typ"] == "Überführung" and s.tempo > pro.LIMIT:
            text, ton = f"Zu schnell! Höchstens {e.tempo(130)}", HELLROT
        return dict(farbe=pro.JOBS[a["typ"]][0], weg=e.strecke(s.reststrecke()),
                    bild=bild, text=text, ton=ton, zeit=rest, anteil=anteil,
                    sterne=s.sterne_jetzt(a), lohn=euro(s.lohn()),
                    wer=self.mitfahrer(a))

    def mitfahrer(self, a):
        """Wessen Bild neben der Karte steht."""
        if a.get("gast") and not a["rest"]:
            return a["gast"]["name"]
        if self.spiel.rivale and a["typ"] == "Rennen":
            return self.spiel.rivale["name"]
        if a["typ"] == "Konvoi" and self.spiel.begleiter():
            return self.spiel.begleiter()[0]
        return a.get("kunde")

    def navi_daten(self):
        """Was auf der Karte steht, wenn du eine Route gewählt hast."""
        s, zug, ton = self.spiel, self.spiel.schlepp, NEBEL
        name, zeit, lohn, sterne = self.navi_name(), None, "", None
        bild = kurier_schnell.navi_bild(name, "")
        if s.auftrag:  # Zwischenstopp, der Auftrag läuft weiter
            zeit = max(0, s.auftrag["soll"] - s.auftrag["zeit"])
            lohn, sterne = euro(s.lohn()), s.sterne_jetzt(s.auftrag)
            name += f", danach {s.auftrag['typ']}"
        if zug and zug["phase"] == "zug" and "weg" in zug:
            schlimm = (zug["weg"] > leben.SEIL_WARNUNG
                       or s.tempo * 3.6 > leben.SCHLEPP_TEMPO)
            name = (f"Seil {s.einheit.strecke(zug['weg'])}, höchstens "
                    f"{s.einheit.tempo(leben.SCHLEPP_TEMPO)}")
            ton = HELLROT if schlimm else ton
        return dict(farbe="akzent", weg=s.einheit.strecke(s.reststrecke()),
                    bild=bild, text=name, ton=ton, zeit=zeit, sterne=sterne,
                    lohn=lohn)

    def auftrag_titel(self, t, b, h):
        """Zum Start vom Auftrag: der Name groß auf einem Pinselstrich."""
        s, a = self.spiel, self.spiel.auftrag
        seit = self.jetzt - self.karte_seit
        if not a or s.navi or seit > TITEL_DAUER or self.schnell.offen:
            return
        farbe, _, _, _, spruch = pro.JOBS[a["typ"]]
        self.einmal(("titel", self.karte_seit), "auftrag")
        alpha = stil.rein_raus(seit, 0, TITEL_DAUER, 0.3)
        y, rein = max(h * 0.36, 420), stil.sanft(seit / 0.45)
        g = stil.passend(t, gross(a["typ"]), 84, b * 0.48, "titel")
        breit = max(560, t.breite(gross(a["typ"]), g, "titel") + 250)
        x, tinte = b / 2 - breit / 2, stil.auf(farbe)
        with t.ebene(b / 2, y, alpha=alpha):
            t.symbol("pinsel", b / 2 - (1 - rein) * 160, y,
                     breit * (0.7 + 0.3 * rein), farbe, h=136)
            t.symbol(kurier_bilder.JOBS[a["typ"]], x + 92, y, 74, tinte, rein)
            t.text(x + 140 + 30 * (1 - rein), y, gross(a["typ"]), g, tinte,
                   art="titel", alpha=rein)
            breit = max(420, t.breite(spruch, 26, "fett") + 72)
            x, auf = b / 2 - breit / 2, stil.sanft((seit - 0.25) / 0.35)
            with t.ebene(dy=-20 * (1 - auf), alpha=auf):
                self.tafel(t, x, y + 72, breit, 50)
                t.text(b / 2, y + 97, spruch, 26, WEISS, "m", "fett")
                self.tafel(t, x, y + 126, breit, 38, WEISS, 0.97)
                stopps = len(a["rest"]) + 1
                t.text(b / 2, y + 145, (f"{stopps} Stopps" if stopps > 1 else
                                        s.adresse(a["ziel"]))
                       + f" in {uhr(a['soll'])}", 21, SCHWARZ, "m", "zahl",
                       platz=breit - 32)

    # ---------- Geld und Level ----------
    def konto(self, t, b):
        s = self.spiel
        if s.konto != self.geld_ziel:
            self.geld_plus = s.konto - self.geld_ziel
            self.geld_ziel, self.geld_seit = s.konto, self.jetzt
        self.geld_zaehlen()
        immer = s.opt["kontostand"] == "immer" or self.schnell.offen
        da = (1.0 if immer else
              stil.rein_raus(self.jetzt, self.geld_seit, self.geld_seit + 5))
        ziel = OBEN + (104 if da > 0.05 else 0)
        self.rechts_y += (ziel - self.rechts_y) * min(1.0, self.dt * 10)
        if da < 0.02:
            return
        level = s.level()
        von, bis = 250 * (level - 1) ** 2, 250 * level ** 2
        text = euro(round(self.geld))
        breit = max(200, t.breite(text, 34, "zahl") + 44)
        x, y = b - RAND, OBEN
        with t.ebene(dx=50 * (1 - da), alpha=da):
            self.tafel(t, x - breit, y, breit, 58)
            t.text(x - 20, y + 27, text, 34, WEISS, "r", "zahl")
            t.rect(x - breit, y + 53, breit, 5, WEISS, 0.18)
            t.rect(x - breit, y + 53, breit * stil.begrenzt(
                (s.xp - von) / (bis - von)), 5, LIMETTE)
            t.symbol("flamme_level", x - breit - 38, y + 29, 66, LIMETTE)
            t.text(x - breit - 38, y + 29, level, 27, SCHWARZ, "m", "titel",
                   platz=44)
            if s.serie > 1:
                self.marke(t, x, y + 80, f"Serie {s.serie}: +"
                           f"{min(s.serie, 10) * 5} %", WEISS, 16, "r")
            seit = self.jetzt - self.geld_seit
            if 0 <= seit < 3 and self.geld_plus:
                plus = self.geld_plus > 0
                text = f"{'+' * plus}{euro(self.geld_plus)}"
                lang, rechts = t.breite(text, 26, "zahl") + 32, x - breit - 84
                with t.ebene(dx=40 * (1 - stil.sanft(seit / 0.3)),
                             alpha=stil.rein_raus(seit, 0, 3)):
                    self.tafel(t, rechts - lang, y + 8, lang, 42)
                    t.text(rechts - 16, y + 29, text, 26,
                           LIMETTE if plus else HELLROT, "r", "zahl")

    # ---------- Rechte Spalte ----------
    def rechte_spalte(self, t, b):
        s, y = self.spiel, self.rechts_y
        if self.netz:
            y = self.rangliste(t, b, y) + 16
        if s.fahndung:
            self.verfolgung(t, b, y)
        elif s.opt["aufgaben"] and not s.auftrag and not s.navi:
            self.tagesliste(t, b, y)

    def tagesliste(self, t, b, y):
        s, breit = self.spiel, 330
        s.neuer_tag()
        x = b - RAND - breit
        self.tafel(t, x, y, breit, 36, WEISS, 0.97)
        t.symbol("aufgaben", x + 22, y + 18, 22, SCHWARZ)
        t.text(x + 42, y + 18, "HEUTE", 18, SCHWARZ, art="titel")
        for i, (nr, stand) in enumerate(s.tag["stand"].items()):
            text, name, ziel, _ = grind.AUFGABEN[int(nr)]
            oben, fertig = y + 40 + i * 50, stand >= ziel
            self.tafel(t, x, oben, breit, 46, alpha=0.74)
            t.text(x + 16, oben + 20, s.einheit.aufgabe(text, name, ziel), 18,
                   MATT if fertig else WEISS, art="fett", platz=breit - 90)
            if fertig:
                t.symbol("haken_kreis", x + breit - 26, oben + 21, 24, LIMETTE)
            else:
                t.text(x + breit - 14, oben + 20, s.einheit.zaehler(
                    name, stand, ziel), 18, WEISS, "r", "zahl")
            t.rect(x, oben + 42, breit, 4, WEISS, 0.16)
            t.rect(x, oben + 42, breit * stil.begrenzt(stand / ziel), 4,
                   LIMETTE if fertig else "akzent")

    def rangliste(self, t, b, y):
        s, breit = self.spiel, 330
        liste = self.netz.rangliste(s)
        zeilen = list(enumerate(liste, 1))[:4]
        if not any(e[4] for _, e in zeilen):  # dich selbst immer zeigen
            zeilen[-1] = next((i, e) for i, e in enumerate(liste, 1) if e[4])
        x = b - RAND - breit
        for n, (platz, (name, geld, _, farbe, ich, nr)) in enumerate(zeilen):
            oben = y + n * 42
            self.tafel(t, x, oben, breit, 38, WEISS if ich else SCHWARZ,
                       0.97 if ich else 0.78)
            tinte = SCHWARZ if ich else WEISS
            t.text(x + 20, oben + 19, platz, 20, tinte, "m", "zahl")
            t.rect(x + 38, oben + 9, 5, 20, "akzent" if ich else farbe, r=2)
            t.text(x + 54, oben + 19, name, 19, tinte, art="fett", platz=128)
            t.text(x + breit - 14, oben + 19, euro(geld), 19, tinte, "r", "zahl",
                   platz=130)
            freund = self.netz.andere.get(nr)
            if freund:  # Richtung und Entfernung, statt auf einer Karte
                weg, w = s.richtung((freund["x"], freund["z"]))
                text = s.einheit.strecke(weg)
                lang = t.breite(text, 17, "fett") + 52
                self.tafel(t, x - 4 - lang, oben, lang, 38, alpha=0.78)
                if w is not None:
                    t.poly(stil.dreh([(0, -10), (7, 8), (0, 4), (-7, 8)],
                                     x - 21, oben + 19, w), farbe)
                t.text(x - 38, oben + 19, text, 17, WEISS, "r", "fett")
        return y + len(zeilen) * 42

    # ---------- Polizei und Räuber ----------
    def blaulicht(self, t, b, h):
        """Bei einer Verfolgung flackert der Bildrand rot und blau."""
        f = self.spiel.fahndung
        if f["phase"] != "flucht" or f["art"] == "raeuber":
            self.verfolger = None
            return
        if f is not self.verfolger and self.jetzt - self.sirene_seit > SIRENE:
            self.verfolger, self.sirene_seit = f, self.jetzt
            self.ton("sirene")
        puls = 0.5 + 0.5 * math.sin(self.jetzt * 7)
        for farbe, staerke in (("#ff1f3a", puls), ("#2f6bff", 1 - puls)):
            rechts = farbe != "#ff1f3a"
            t.verlauf(b - 150 if rechts else 0, 0, 150, h, farbe, farbe, 0,
                      0.0 if rechts else 0.42 * staerke,
                      0.42 * staerke if rechts else 0.0, "rechts")

    def verfolgung(self, t, b, y):
        """Fahndung: Stufe, Abstand und was zu tun ist."""
        s, f, breit, h = self.spiel, self.spiel.fahndung, 420, 138
        x = b - RAND - breit
        flucht, raeuber = f["phase"] == "flucht", f["art"] == "raeuber"
        ton = ROT if flucht else "#5b8cff"
        if flucht and not raeuber and int(self.jetzt * 3) % 2:
            ton = "#2f6bff"
        self.tafel(t, x, y, breit, h)
        self.portraet(t, "Räuber" if raeuber else "Polizei", x, y, 112, h, 0.08)
        t.rect(x + 112, y, 6, h, ton)
        links = x + 136
        t.text(links, y + 28, gross("Räuber hinter dir" if raeuber else
               "Verfolgung" if flucht else "Fahndung"), 23, WEISS, art="titel",
               platz=breit - 156)
        if not raeuber:
            for n in range(fahrt.MAX_STUFE):
                t.symbol("stern", links + 11 + n * 27, y + 59, 24,
                         GELB if n < f["stufe"] else MATT)
        anteil = (f["abstand"] / fahrt.ABSTAND_FREI if flucht
                  else f["ruhig"] / s.such_dauer())
        self.balken(t, links, y + 80, breit - 156, max(0.02, anteil),
                    LIMETTE, 10, WEISS, 0.20)
        text = (f"Vorsprung {s.einheit.strecke(max(0, round(f['abstand'], -1)))}"
                if flucht else
                f"Unter {s.einheit.tempo(fahrt.RUHIG)} bleiben, noch "
                f"{max(0, math.ceil(s.such_dauer() - f['ruhig']))} s")
        t.text(links, y + 112, text, 18, NEBEL, art="fett", platz=breit - 156)

    # ---------- Fahrstil ----------
    def trickanzeige(self, t, b, h):
        """Punkte für Drift und Sprung, rechts neben dem Auto."""
        s, a = self.spiel, self.spiel.auftrag
        if not a or a.get("stil") is None or a["typ"] in fahrt.SANFT:
            return
        if s.drift and s.drift["punkte"] >= 15:
            text, punkte, alpha, seit = "Drift", s.drift["punkte"], 1.0, 9
        elif s.trick and self.jetzt - s.trick[2] < 2:
            text, punkte, seit = s.trick
            seit = self.jetzt - seit
            alpha = stil.begrenzt((2 - seit) / 0.4)
        else:
            return
        x, y, note = b - RAND, h * 0.42, s.note(a)[0]
        farbe = NOTENFARBE[note]
        with t.ebene(x, y, 1 + 0.25 * (1 - stil.sanft(seit / 0.25)),
                     alpha=alpha):
            t.text(x - 88, y, f"+{punkte:.0f}", 64, WEISS, "r", "titel",
                   schatten=True)
            t.rect(x - 70, y - 32, 70, 70, farbe, r=5)
            t.text(x - 35, y + 3, note, 52, stil.auf(farbe), "m", "titel")
            t.text(x - 88, y + 48, gross(text), 24, farbe, "r", "titel",
                   schatten=True)

    # ---------- Blitzer ----------
    def blitzerschild(self, t, b):
        """Tempolimit wie in Japan: roter Ring, blaue Zahl."""
        s = self.spiel
        warnung = s.blitzer_voraus() if s.opt["blitzer"] else None
        if not warnung:
            return
        x = b / 2 - (330 if s.opt["tafel"] == "mitte" and self.karte_von else 0)
        zu_schnell = s.tempo * 3.6 > warnung[2]
        wer = tuple(warnung)
        if self.jetzt - self.gewarnt.get(wer, 0.0) > 10:  # bei jeder Anfahrt
            self.ton("warnung")
        self.gewarnt[wer] = self.jetzt
        gr = 1 + 0.06 * zu_schnell * math.sin(self.jetzt * 12)
        ziel = OBEN + 58  # Platz machen, wenn oben eine Karte hängt
        if x == b / 2 and not self.eng(b):
            ziel += 112 * bool(self.toast) + 230 * self.berichtet()
        self.schild_y += (ziel - self.schild_y) * min(1.0, self.dt * 9)
        y, r = self.schild_y, 56 * gr
        t.kreis(x, y + 4, r + 3, "#000000", 0.30)
        t.kreis(x, y, r, WEISS)
        t.kreis(x, y, r * 0.86, None, rand="#d9141e", breite=r * 0.20)
        t.text(x, y, s.einheit.tempo(warnung[2], False), 46 * gr, "#0b3fa8", "m",
               "titel", platz=72)
        text = s.einheit.strecke(round(math.dist(warnung[:2], s.pos), -1))
        breit = t.breite(text, 19, "zahl") + 54
        self.tafel(t, x - breit / 2, y + 66, breit, 32,
                   ROT if zu_schnell else SCHWARZ, 0.92)
        t.symbol("blitzer", x - breit / 2 + 20, y + 82, 21, WEISS)
        t.text(x - breit / 2 + 36, y + 82, text, 19, WEISS, art="zahl")

    # ---------- Funk, Hinweise, Gebiet ----------
    def funk(self, t, b):
        """Funkspruch über der Minimap von Forza, darüber die Hinweise."""
        s, y = self.spiel, self.unten(500)
        x = RAND + (540 if self.schnell.offen else 0)
        if s.funk_jetzt:
            von, text, farbe, seit = s.funk_jetzt
            alt = self.jetzt - seit
            self.einmal(("funk", seit), "funk")
            rein = stil.rein_raus(alt, 0, 5, 0.22)
            zeilen = stil.umbruch(t, text, 22, 400)
            breit = max(max(t.breite(z, 22) for z in zeilen),
                        t.breite(von, 19, "fett") + 60) + 44
            h, gesicht = 58 + 29 * len(zeilen), 96
            y -= h - 86
            with t.ebene(dx=-80 * (1 - rein), alpha=rein):
                self.tafel(t, x + gesicht, y, breit, h)
                self.portraet(t, von, x, y, gesicht, h, 0.10)
                t.text(x + gesicht + 20, y + 26, von, 19, farbe, art="fett")
                for i in range(5):  # Stimme als kleine Balken
                    laut = (abs(math.sin(alt * 11 + i * 1.9)) if alt < 3
                            else 0.15)
                    t.rect(x + gesicht + 34 + t.breite(von, 19, "fett") + i * 6,
                           y + 26 - 8 * laut, 3, 16 * laut + 2, farbe)
                for i, zeile in enumerate(zeilen):
                    t.text(x + gesicht + 20, y + 58 + i * 29, zeile, 22, WEISS)
        for i, (bild, text, farbe) in enumerate(self.zeichen()[:5]):
            oben = y - 54 - i * 44
            breit = t.breite(text, 19, "fett") + 66
            self.tafel(t, x, oben, breit, 38, alpha=0.84)
            t.rect(x, oben, 38, 38, farbe, r=4)
            t.symbol(bild, x + 19, oben + 19, 24, stil.auf(farbe))
            t.text(x + 50, oben + 19, text, 19, WEISS, art="fett")

    def zeichen(self):
        """Hinweise über dem Funk: [(Symbol, Text, Farbe)]."""
        s, liste, taste = self.spiel, [], self.spiel.tasten.kappe("schnell")
        if s.helfer:
            rest = max(0, math.ceil(s.helfer["rest"]))
            liste.append(("abschleppdienst", f"Goro kommt in {rest} s"
                          if s.tempo < 1.5 else "Halt an, damit Goro helfen kann",
                          GELB))
        elif s.ruf_ende:
            liste.append(("team", "Warte auf Freunde", GELB))
        if s.nacht():
            rest = max(0, int(s.nacht_ende - self.jetzt))
            liste.append(("nacht", f"Nachtschicht noch {uhr(rest)}"
                          if s.opt["himmel"] == "hand" else
                          "Nachtschicht, bis es hell wird", "#8f7bff"))
        kaputt, tankt = s.defekte(), s.stationen and s.opt["sprit"]
        if tankt and s.tank <= 0:
            if not kaputt and not s.haken:
                liste.append(("tank", f"Tank leer, {taste} für Hilfe", ROT))
        elif tankt and s.tank < 0.25 and not s.navi and not kaputt:
            liste.append(("tank", f"Sprit knapp, {taste} zur Tankstelle", ROT))
        if s.abzug_auto() and not kaputt and not s.haken:
            liste.append(("werkstatt", f"Wartung nötig, {taste} zum Mechaniker",
                          ROT))
        for text, farbe in s.hinweise():
            liste.append(("warnung" if farbe == fahrt.ROT else "info",
                          text.replace("  ·  ⟦", "  ⟦").replace("  ·  ", ", "),
                          farbe))
        return liste

    def gebiet_titel(self, t, b):
        """Neues Gebiet: Stempel und Name groß im oberen Drittel."""
        s, seit = self.spiel, self.jetzt - self.spiel.zone_neu
        if (not s.opt["gebiete"] or not s.zone or not 0 <= seit < 4.2
                or self.berichtet() or self.jetzt - self.karte_seit < TITEL_DAUER):
            return
        self.einmal(("gebiet", s.zone_neu), "gebiet")
        name, stufe = gross(s.zone), s.ruf_stufe(s.zone)
        breit = t.breite(name, 76, "titel")
        x, y = b / 2 - (breit + 330) / 2, 440 if self.eng(b) else 330
        rein, auf = stil.sanft(seit / 0.4), stil.sanft((seit - 0.25) / 0.35)
        with t.ebene(alpha=stil.rein_raus(seit, 0, 4.2, 0.35)):
            frei = b - RAND - 350 - x - 70  # bis zur Spalte rechts
            lang = max(breit + 190, min((breit + 100) * 1.6, frei))
            lang *= 0.7 + 0.3 * rein
            t.symbol("pinsel", x + 70 + lang / 2, y - 8, lang, SCHWARZ, 0.88, h=128)
            t.text(x + 168 + 40 * (1 - rein), y - 8, name, 76, WEISS, art="titel",
                   schatten=True)
            with t.ebene(dy=-20 * (1 - auf), alpha=auf):
                self.tafel(t, x + 100, y + 62, 480, 42)
                self.stufen(t, x + 168, y + 78, 250, 5, stufe, LIMETTE, 10,
                            WEISS, 0.25)
                t.text(x + 562, y + 83, f"Ruf-Stufe {stufe}", 20, WEISS, "r",
                       "fett")
            knall = 1 + 0.9 * (1 - stil.sanft(seit / 0.3))
            t.kreis(x + 72, y, 70 * knall, WEISS, 0.97)
            self.stempel(t, s.zone, x + 72, y, 138 * knall, None,
                         stil.begrenzt(seit / 0.15), -9)

    # ---------- Tankuhr und Warnlampen neben Forzas Tacho ----------
    def cockpit(self, t, b, h):
        """Rechts unten sitzt der Tacho von Forza, hier kommt unser Teil dazu."""
        s, wo = self.spiel, self.spiel.opt["tankuhr"]
        x, y = ((self.rand(440), self.unten(124)) if wo != "oben"
                else (self.rand(196), self.unten(424)))
        if wo != "aus" and s.stationen and s.opt["sprit"]:
            self.tankuhr(t, x, y, 78)
            y -= 116
        self.lampen(t, x, y)

    def tankuhr(self, t, x, y, r):
        """Runde Anzeige: Felder von E (leer) bis F (voll) mit Zeiger."""
        s, von, weit, felder = self.spiel, -118, 236, 16
        knapp = s.tank < 0.2
        t.kreis(x, y, r, SCHWARZ, 0.66)
        t.kreis(x, y, r, None, 0.22, WEISS, 1.5)
        for i in range(felder):
            a = von + weit * i / felder
            da = i < math.ceil(s.tank * felder)
            rot = i < 3
            farbe = ROT if rot else WEISS
            t.poly(stil.ringstueck(x, y, r * 0.78, r * 0.91, a + 1.6,
                                   a + weit / felder - 1.6), farbe,
                   1.0 if da else 0.22)
        w = math.radians(von + weit * stil.begrenzt(s.tank))
        spitze = x + math.sin(w) * r * 0.70, y - math.cos(w) * r * 0.70
        zeiger = ROT if knapp else self.akzent
        t.schein(*spitze, r * 0.34, zeiger, 0.8)
        t.linie([(x, y), spitze], zeiger, r * 0.17, 0.25)
        t.linie([(x, y), spitze], WEISS, r * 0.055)
        t.kreis(x, y, r * 0.13, WEISS)
        for wort, a, farbe in (("E", von - 14, HELLROT), ("F", von + weit + 14,
                                                          WEISS)):
            w = math.radians(a)
            t.text(x + math.sin(w) * r * 0.66, y - math.cos(w) * r * 0.66, wort,
                   r * 0.24, farbe, "m", "titel")
        an = knapp and (s.tank >= 0.05 or int(self.jetzt * 2) % 2 == 0)
        t.symbol("tank", x, y + r * 0.42, r * 0.34, GELB if an else WEISS,
                 1.0 if an else 0.75)
        t.text(x, y + r * 0.72, f"{s.einheit.km(s.reichweite()):.0f} "
               f"{s.einheit.weit}", r * 0.21, WEISS, "m", "zahl")

    def lampen(self, t, x, y):
        """Nur Lampen, die gerade leuchten: gelb = bald, rot = kaputt."""
        s = self.spiel
        if (not s.auto or not s.werkstaetten or not s.opt["verschleiss"]
                or not s.opt["schaden"]):
            return
        teile = s.zustand_auto()
        an = [(teil, teile[teil]) for teil in leben.TEILE if teile[teil] < 0.2]
        for i, (teil, wert) in enumerate(an):
            px = x + (i - (len(an) - 1) / 2) * 62
            farbe, kaputt = (ROT if wert <= 0 else GELB), wert <= 0
            t.kreis(px, y, 27, SCHWARZ, 0.78)
            if not kaputt or int(self.jetzt * 2) % 2 == 0:
                t.schein(px, y, 40, farbe, 0.35)
                t.symbol(kurier_bilder.LAMPEN[teil], px, y, 34, farbe)
            else:
                t.symbol(kurier_bilder.LAMPEN[teil], px, y, 34, farbe, 0.3)

    # ---------- Meldungen ----------
    def meldungen(self, t, b, h):
        s = self.spiel
        self.merke_meldung(self.jetzt)
        y = OBEN + (200 if self.eng(b) else 0)
        bericht = self.berichtet()
        if self.jetzt - self.toast_seit > TOAST_DAUER:
            self.toast = s.neues.pop(0) if s.neues else ""
            self.toast_seit = self.jetzt
        if self.toast:
            self.hinweis_karte(t, b, y, *toast_teile(self.toast),
                               self.jetzt - self.toast_seit)
            y += 112
        if bericht:
            self.lieferbericht(t, b, y)
        seit = self.jetzt - self.meldung_seit
        blitz = self.meldung.startswith("GEBLITZT")
        if not self.meldung or seit > 4 or (bericht and not blitz):
            return
        text = self.meldung.replace("   ", "  ").replace("  ·  ", ", ")
        breit = t.breite(text, 23, "fett") + 70
        x, alpha = b / 2 - breit / 2, stil.rein_raus(seit, 0, 4, 0.2)
        farbe = ROT if blitz or text.startswith("Erwischt") else "akzent"
        with t.ebene(dy=24 * (1 - stil.sanft(seit / 0.2)), alpha=alpha):
            oben = self.unten(196)
            self.tafel(t, x, oben, breit, 50)
            t.rect(x, oben, 8, 50, farbe)
            t.text(x + 36, oben + 25, text, 23, WEISS, art="fett")

    def hinweis_karte(self, t, b, y, bild, kopf, titel, rechts, farbe, seit):
        """Karte für Erfolge, Level und Geschenke, kommt von oben."""
        farbe = farbe or self.akzent
        self.einmal(("toast", self.toast_seit),
                    "level" if kopf == "Aufgestiegen" else "erfolg")
        breit = (max(t.breite(titel, 30, "fett"), t.breite(gross(kopf), 16,
                                                           "titel"))
                 + (t.breite(rechts, 25, "zahl") + 40 if rechts else 0) + 150)
        breit = max(400, breit)
        rein = stil.sanft(seit / 0.3) * stil.sanft((TOAST_DAUER - seit) / 0.25)
        x, h = b / 2 - breit / 2, 92
        with t.ebene(b / 2, y, 1, 0, -90 * (1 - rein), rein):
            self.tafel(t, x, y, breit, h, WEISS, 0.98)
            t.rect(x, y, h, h, farbe, r=4)
            if isinstance(bild, tuple) and bild[0] == "figur":
                self.portraet(t, bild[1], x, y, h, h, 0.10)
            elif isinstance(bild, tuple):
                self.stempel(t, bild[1], x + h / 2, y + h / 2, 88, dreh=-8)
            else:
                knall = stil.federnd((seit - 0.15) / 0.4)
                t.symbol(bild, x + h / 2, y + h / 2, 58 * knall, stil.auf(farbe))
                if bild == "flamme_level":
                    t.text(x + h / 2, y + h / 2, titel.split()[-1], 26 * knall,
                           farbe, "m", "titel")
            t.text(x + h + 24, y + 28, gross(kopf), 16, "#5b606a", art="titel")
            t.text(x + h + 24, y + 59, titel, 30, SCHWARZ, art="fett")
            if rechts:
                t.text(x + breit - 24, y + 59, rechts, 25, SCHWARZ, "r", "zahl")
            glanz = (seit - 0.45) / 0.5  # heller Streifen läuft einmal drüber
            if 0 < glanz < 1:
                gx = x + h + (breit - h - 60) * glanz
                t.poly([(gx + 24, y), (gx + 60, y), (gx + 36, y + h),
                        (gx, y + h)], farbe, 0.25)

    def lieferbericht(self, t, b, y):
        """Zusammenfassung: Sterne, Geld, XP und der Stempel."""
        s, r = self.spiel, self.spiel.bericht
        seit = self.jetzt - r["seit"]
        rein = stil.sanft(seit / 0.3) * stil.sanft((BERICHT_DAUER - seit) / 0.3)
        wer = r["gast"]["name"] if r.get("gast") else r.get("kunde") or "Zentrale"
        breit, h, gesicht = 760, 240, 196
        x = b / 2 - breit / 2
        with t.ebene(b / 2, y, 1, 0, -120 * (1 - rein), rein):
            self.tafel(t, x, y, breit, h, WEISS, 0.98)
            self.portraet(t, wer, x, y, gesicht, h, 0.08)
            links, voll = x + gesicht + 28, breit - gesicht - 56
            self.job_feld(t, r["typ"], links, y + 22, 36, 4)
            t.text(links + 48, y + 40, gross(r["typ"]), 25, SCHWARZ, art="titel",
                   platz=250)
            for n in range(3):  # die Sterne ploppen nacheinander auf
                wann = seit - 0.35 - n * 0.24
                sx, sy = links + 24 + n * 56, y + 96
                t.poly(stil.stern(sx, sy, 25), "#dfe2e8")
                if n < r["sterne"] and wann > 0:
                    self.einmal(("stern", r["seit"], n), f"stern{n + 1}")
                    t.poly(stil.stern(sx, sy, 25 * stil.federnd(wann / 0.3)),
                           "#ffb800")
            geld = r["geld"] * stil.sanft((seit - 1.05) / 0.7)
            if seit > 1.05:
                self.einmal(("geld", r["seit"]), "geld")
                t.text(links - 2, y + 152, f"+{euro(geld)}", 48, SCHWARZ,
                       art="zahl", platz=voll - 100)
            t.text(links, y + 198, ", ".join(self.bericht_teile(r)), 19,
                   "#5b606a", art="fett", platz=voll - 120)
            t.text(links + voll, y + 198, f"+{r['xp']} XP", 24, SCHWARZ, "r",
                   "zahl")
            self.xp_balken(t, x + gesicht, y + h - 12, breit - gesicht, r["xp"],
                           stil.sanft((seit - 1.1) / 0.9))
            drauf = seit - 1.95  # der Stempel knallt schräg auf die Karte
            if drauf > 0:
                self.einmal(("stempel", r["seit"]), "stempel")
                gr = 1 + 0.9 * (1 - stil.sanft(drauf / 0.16))
                t.symbol("geliefert", x + breit - 122, y + 78, 226 * gr,
                         "#e8232f", stil.begrenzt(drauf / 0.1) * 0.94, -9)

    def xp_balken(self, t, x, y, b, neu, anteil):
        """Wie weit es bis zum nächsten Level ist, die neuen XP laufen ein."""
        s, level = self.spiel, self.spiel.level()
        von, bis = 250 * (level - 1) ** 2, 250 * level ** 2
        jetzt = stil.begrenzt((s.xp - von) / (bis - von))
        vorher = stil.begrenzt((s.xp - neu - von) / (bis - von))
        t.rect(x, y, b, 12, "#dfe2e8")
        t.rect(x, y, b * jetzt * anteil + b * vorher * (1 - anteil), 12, "#9ccb00")

    @staticmethod
    def bericht_teile(r):
        """Kurze Fakten zur Lieferung."""
        teile = [f"{uhr(r['zeit'])} min", "ohne Crash" if not r["crashs"]
                 else f"{r['crashs']}x Crash"]
        if r.get("note"):
            teile.append(f"Stil {r['note']}")
        if r.get("chauffeur", 0) >= 0.02:
            teile.append(f"AutoDrive -{r['chauffeur'] * 100:.0f} %")
        if r.get("rate"):
            teile.append(f"Kredit -{euro(r['rate'])}")
        return teile

    # ---------- Schnellmenü ----------
    def schnellmenue(self, t, y):
        s, m, b = self.spiel, self.schnell, 500
        titel, eintraege = m.inhalt()
        m.wahl = max(0, min(m.wahl, len(eintraege) - 1))
        x, zeilen = RAND, kurier_schnell.SICHTBAR
        self.tafel(t, x, y, b, 54, WEISS, 0.98)
        t.rect(x, y, 54, 54, "akzent", r=4)
        t.symbol("kurier", x + 27, y + 27, 34, "auf_akzent")
        t.text(x + 70, y + 27, gross(titel), 25, SCHWARZ, art="titel",
               platz=b - 90)
        y += 58
        if not s.starter:
            y = self.startauto(t, x, y, b) + 4
        ab = max(0, min(m.wahl - zeilen // 2, len(eintraege) - zeilen))
        for n, e in enumerate(eintraege[ab:ab + zeilen]):
            aktiv, oben = ab + n == m.wahl, y + n * 62
            breit = b + (14 if aktiv else 0)
            self.tafel(t, x, oben, breit, 58, WEISS if aktiv else SCHWARZ,
                       0.98 if aktiv else 0.80)
            farbe = e.farbe or ("akzent" if aktiv else "#2b2e38")
            t.rect(x + 8, oben + 8, 42, 42, farbe, r=4)
            t.symbol(e.symbol, x + 29, oben + 29, 28, stil.auf(t.farbe(farbe)[0]))
            tinte = SCHWARZ if aktiv else WEISS
            rechts = t.breite(e.rechts, 21, "zahl")
            platz = breit - 84 - (rechts + 20 if e.rechts else 0)
            t.text(x + 64, oben + (20 if e.unter else 29), e.text, 21, tinte,
                   art="fett", platz=platz)
            t.text(x + 64, oben + 42, e.unter, 16, "#5b606a" if aktiv else NEBEL,
                   platz=platz)
            t.text(x + breit - 18, oben + 29, e.rechts, 21, tinte, "r", "zahl")
        unten = y + min(zeilen, len(eintraege)) * 62
        if len(eintraege) > zeilen:  # Rollbalken
            h = unten - y - 4
            t.rect(x - 14, y, 6, h, SCHWARZ, 0.6, r=3)
            t.rect(x - 14, y + h * ab / len(eintraege), 6,
                   h * zeilen / len(eintraege), WEISS, r=3)
        taste = s.tasten.kappe
        hilfe = [f"{taste('hoch')} {taste('runter')}  Wählen",
                 f"{taste('ok')}  OK"]
        if s.starter:
            hilfe.append(f"{taste('schnell')}  "
                         + ("Zurück" if len(m.stapel) > 1 else "Schließen"))
        breiten = [t.breite(wort, 18, "fett") + 26 for wort in hilfe]
        self.tafel(t, x, unten, max(b, sum(breiten) + 8), 42, alpha=0.80)
        px = x + 16
        for wort, breit in zip(hilfe, breiten):
            t.text(px, unten + 21, wort, 18, WEISS, art="fett")
            px += breit

    def startauto(self, t, x, y, b):
        """Dein jetziges Auto und ob es für den Anfang schwach genug ist."""
        s, grenze = self.spiel, pro.v2.PI_LIMIT[0]
        passt = bool(s.auto) and s.pi <= grenze
        text = ("Setz dich in Forza in dein Auto." if not s.auto else
                "Dieses Auto passt." if passt else
                f"Zu stark. Du startest bei PI {grenze}, zum Beispiel mit "
                f"{pro.v2.START_AUTOS}.")
        zeilen = stil.umbruch(t, text, 20, b - 44)
        h = 30 + 28 * len(zeilen) + 54 * bool(s.auto)
        self.tafel(t, x, y, b, h)
        oben = y + 28
        if s.auto:
            self.plakette(t, x + b - 134, y + 16, 40, s.pi)
            t.text(x + 22, y + 36, self.wagen_name(str(s.auto)), 25, WEISS,
                   art="fett", platz=b - 180)
            oben += 54
        for i, zeile in enumerate(zeilen):
            t.text(x + 22, oben + i * 28, zeile, 20,
                   HELLGRUEN if passt else WEISS)
        return y + h

    def warten(self, st, W, H, seit):
        """Ganz am Anfang, solange noch keine Telemetrie da ist."""
        self.neues_bild()
        k = H / 1080
        t = Flaeche(st, k, 0, 0, {**kurier_thema.DUNKEL, "akzent": self.akzent,
                                  "auf_akzent": stil.auf(self.akzent)})
        b, lang = W / k, seit > 25
        breit, h = 620 if lang else 430, 150 if lang else 84
        x = b / 2 - breit / 2
        self.tafel(t, x, OBEN, breit, h)
        t.rect(x, OBEN, 84, h, "akzent", r=4)
        puls = 1 + 0.06 * math.sin(self.jetzt * 4)
        t.symbol("kurier", x + 42, OBEN + h / 2, 52 * puls, "auf_akzent")
        t.text(x + 108, OBEN + (36 if lang else h / 2), "KURIER IST BEREIT", 24,
               WEISS, art="titel")
        if lang:
            t.text(x + 108, OBEN + 76, "Keine Daten? In Forza: Einstellungen, HUD "
                   "und Gameplay.", 19, NEBEL)
            t.text(x + 108, OBEN + 108, "Data Out: An, IP 127.0.0.1, Port "
                   f"{pro.basis.PORT}", 19, WEISS, art="fett")
