"""Geld ausgeben und Ziele wählen: Extras, Häuser, Geschäfte, Titel, Navi.

Alle Preise stehen oben und lassen sich hier ändern.
"""
import math
import time

import kurier_leben as leben
import kurier_sprache as sprache

km, glas, pro = leben.km, leben.glas, leben.pro
DATEI = pro.KALIB.with_name("kurier_laden.json")

# Schlüssel: (Name, Wirkung, Preis, Menge je Kauf, höchstens)
EXTRAS = {
    "eil": ("Eilzulage", "Der nächste Auftrag bringt 50 % mehr Lohn.",
            1200, 1, 3),
    "schutz": ("Crashschutz", "Der nächste Crash im Auftrag zählt nicht.",
               900, 1, 5),
    "glueck": ("Glücksbringer", "50 % mehr XP für 5 Lieferungen.", 2500, 5, 15),
    "kasko": ("Vollkasko", "Wartung zum halben Preis für 10 Lieferungen.",
              3500, 10, 20)}
# Gebiet: Preis. Ein Haus bringt dort +5 % Lohn und Miete.
HAEUSER = {"Minamino": 60000, "Ohtani": 80000, "Takashiro": 95000,
           "Nangan": 110000, "Shimanoyama": 130000, "Hokubu": 150000,
           "Ito": 180000, "Sotoyama": 220000, "Legend Island": 400000,
           "Tokyo City": 600000}
GESCHAEFTE = {"Tankstelle": 150000, "Mechaniker": 200000}
MIETE = 0.01  # Anteil vom Kaufpreis je Stunde
MIETE_STUNDEN = 12  # danach ist die Mietkasse voll
TITEL = [("Neuling", 0), ("Straßenprofi", 5000), ("Nachtfalke", 20000),
         ("Kurvenkönig", 50000), ("Goldbote", 150000), ("Ikone", 400000),
         ("Legende", 1000000), ("Unantastbar", 2500000)]
MAX_ORTE = 6
TANK_UMKREIS = 4000  # Meter, weiter weg lohnt billiger Sprit nicht


def schluessel(ort):
    return f"{ort[0]:.0f},{ort[1]:.0f}"


class Laden(leben.Leben):
    def __init__(self):
        super().__init__()
        s = pro.lies(DATEI, {})
        self.extras = {**dict.fromkeys(EXTRAS, 0), **s.get("extras", {})}
        self.haeuser = [h for h in s.get("haeuser", []) if h in HAEUSER]
        self.geschaefte = s.get("geschaefte", {})  # Ort -> Art
        self.titelliste = s.get("titelliste", [0])
        self.titel = s.get("titel", 0)
        self.miete, self.miete_zeit = s.get("miete", 0.0), s.get("zeit", time.time())
        self.orte = s.get("orte", [])  # [[Name, x, z]]
        self.navi_freund = None

    def alles_sichern(self):
        super().alles_sichern()
        pro.schreibe(DATEI, {
            "extras": self.extras, "haeuser": self.haeuser,
            "geschaefte": self.geschaefte, "titelliste": self.titelliste,
            "titel": self.titel, "miete": self.miete, "zeit": self.miete_zeit,
            "orte": self.orte})

    def bezahle(self, preis, wofuer):
        if self.konto < preis:
            fehlt = sprache.tausend(preis - self.konto)
            self.meldung = f"Dir fehlen {fehlt} € für {wofuer}"
            return False
        self.konto -= preis
        return True

    # ---------- Extras ----------
    def extra_kaufen(self, name):
        titel, _, preis, menge, hoechstens = EXTRAS[name]
        if self.extras[name] + menge > hoechstens:
            self.meldung = f"Mehr {titel} geht nicht"
        elif self.bezahle(preis, titel):
            self.extras[name] += menge
            self.meldung = f"{titel} gekauft"
            self.alles_sichern()

    def faktor(self, auftrag, ziel):
        f = super().faktor(auftrag, ziel)
        if leben.gebiet(ziel) in self.haeuser:
            f *= 1.05
        eil = auftrag.get("eil", self.extras["eil"] > 0)
        return f * 1.5 if eil and auftrag["typ"] != "Rennen" else f

    def annehmen(self):
        vorher = self.auftrag
        super().annehmen()
        a = self.auftrag
        if a and a is not vorher:
            a["eil"] = self.extras["eil"] > 0 and a["typ"] != "Rennen"
            self.extras["eil"] -= a["eil"]
            if not self.schlepp:
                self.navi = self.navi_freund = None

    def crash_abfangen(self, a, vorher):
        if self.extras["schutz"] > 0:
            self.extras["schutz"] -= 1
            a["crashs"] = vorher
            self.funke("Versicherung", "Crash übernommen. Fahr weiter!", "#6fe39a")

    def update(self, p):
        xp, fahrten = self.xp, self.fahrten
        super().update(p)
        if self.fahrten > fahrten:
            if self.extras["glueck"]:
                self.extras["glueck"] -= 1
                self.xp += round((self.xp - xp) * 0.5)
            self.extras["kasko"] = max(0, self.extras["kasko"] - 1)

    # ---------- Häuser und Geschäfte ----------
    def haus_kaufen(self, name):
        if name not in self.haeuser and self.bezahle(HAEUSER[name],
                                                     f"das Haus in {name}"):
            self.miete_tick()
            self.haeuser.append(name)
            self.neues.append(f"Dein Haus in {name}!")
            self.alles_sichern()

    def hierher(self, ort):
        alt = schluessel(ort)
        if not super().hierher(ort):
            return False
        if alt in self.geschaefte:  # gehört dir auch am neuen Platz
            self.geschaefte[schluessel(ort)] = self.geschaefte.pop(alt)
        return True

    def besitzt(self, ort):
        return schluessel(ort) in self.geschaefte

    def alle_geschaefte(self):
        """[(Art, Ort)], die nächsten zuerst."""
        liste = ([("Tankstelle", o) for o in self.stationen]
                 + [("Mechaniker", o) for o in self.werkstaetten])
        if self.pos:
            liste.sort(key=lambda g: math.dist(g[1], self.pos))
        return liste

    def geschaeft_hier(self):
        """(Art, Ort) des Geschäfts, an dem du gerade stehst."""
        for art, ort in self.alle_geschaefte()[:2] if self.pos else ():
            if math.dist(ort, self.pos) < 40 and not self.besitzt(ort):
                return art, ort
        return None

    def geschaeft_kaufen(self, art, ort):
        if self.besitzt(ort):
            return
        if not self.pos or math.dist(ort, self.pos) > 60:
            self.meldung = "Zum Kaufen musst du hinfahren"
        elif self.bezahle(GESCHAEFTE[art], "die Tankstelle"
                          if art == "Tankstelle" else "die Werkstatt"):
            self.miete_tick()
            self.geschaefte[schluessel(ort)] = art
            self.neues.append("Tankstelle gekauft!" if art == "Tankstelle"
                              else "Werkstatt gekauft!")
            self.alles_sichern()

    def spritpreis(self, station):
        return 0 if self.besitzt(station) else super().spritpreis(station)

    def kosten_teil(self, teil):
        kosten, nah = super().kosten_teil(teil), self.werkstatt_nah()
        if nah and self.besitzt(nah):
            kosten /= 2
        return math.ceil(kosten / 2 if self.extras["kasko"] else kosten)

    def miete_rate(self):
        """Einnahmen je Stunde."""
        wert = (sum(HAEUSER[h] for h in self.haeuser)
                + sum(GESCHAEFTE.get(a, 0) for a in self.geschaefte.values()))
        return wert * MIETE

    def miete_tick(self):
        jetzt = time.time()
        stunden = max(0.0, min(MIETE_STUNDEN, (jetzt - self.miete_zeit) / 3600))
        self.miete_zeit, rate = jetzt, self.miete_rate()
        self.miete = max(self.miete, min(rate * MIETE_STUNDEN,
                                         self.miete + rate * stunden))

    def miete_abholen(self):
        self.miete_tick()
        geld = int(self.miete)
        if geld:
            self.miete -= geld
            self.konto += geld
            self.meldung = f"{geld} € Einnahmen abgeholt"
            self.alles_sichern()

    # ---------- Titel ----------
    def titel_waehlen(self, nr):
        name, preis = TITEL[nr]
        if nr not in self.titelliste:
            if not self.bezahle(preis, f"„{name}“"):
                return
            self.titelliste.append(nr)
            self.neues.append(f"Neuer Titel: {name}")
        self.titel = nr
        self.alles_sichern()

    # ---------- Navigation ----------
    def navi_ziele(self):
        """[(Name, Zusatz, Ort, Freund-ID)] für Navi-Seite und Schnellmenü."""
        ziele = []
        nah = self.station_nah()
        if nah:
            ziele.append(("Nächste Tankstelle", self.einheit.spritpreis(
                self.spritpreis(nah)), nah, None))
            billig = min((z for z in self.stationen if z == nah or math.dist(
                z, self.pos) < TANK_UMKREIS), key=self.spritpreis)
            if billig != nah and self.spritpreis(billig) < self.spritpreis(nah):
                ziele.append(("Günstigste Tankstelle", self.einheit.spritpreis(
                    self.spritpreis(billig)), billig, None))
        nah = self.werkstatt_nah()
        if nah:
            kosten = sum(map(self.kosten_teil, leben.TEILE)) if self.auto else 0
            ziele.append(("Mechaniker", f"{kosten} €", nah, None))
        if self.treffen:
            ziele.append((f"Treffpunkt von {self.treffen[0]}", "",
                          self.treffen[1], None))
        for i, s in (self.mp.andere.items() if self.mp else ()):
            ziele.append((s["name"], "Freund", (s["x"], s["z"]), i))
        for name, x, z in self.orte:
            ziele.append((name, "Eigener Ort", (x, z), None))
        for name, ort in leben.GEBIETE.items():
            ziele.append((name, "Dein Haus" if name in self.haeuser else
                          self.adresse(ort), ort, None))
        return ziele

    def navi_starten(self, name, ort, freund=None):
        if self.schlepp:
            self.meldung = "Erst das Abschleppen beenden"
            return
        self.navi, self.navi_freund = (name, tuple(ort)), freund
        self.meldung = f"Route: {name}"

    def navi_beenden(self):
        if self.navi and not self.schlepp:
            self.navi = self.navi_freund = None
            self.meldung = "Route beendet"

    def ort_merken(self):
        if not self.pos:
            self.meldung = "Fahr erst kurz los"
        elif len(self.orte) >= MAX_ORTE:
            self.meldung = f"Höchstens {MAX_ORTE} eigene Orte"
        else:
            namen = [o[0] for o in self.orte]
            gebiet, nr = leben.gebiet(self.pos), 1
            while f"{gebiet} {nr}" in namen:
                nr += 1
            self.orte.append([f"{gebiet} {nr}", round(self.pos[0], 1),
                              round(self.pos[1], 1)])
            self.meldung = f"Ort „{gebiet} {nr}“ gemerkt"
            self.alles_sichern()

    def ort_vergessen(self, nr):
        if nr < len(self.orte):
            self.meldung = f"Ort „{self.orte.pop(nr)[0]}“ gelöscht"
            self.alles_sichern()

    def puls(self, jetzt):
        super().puls(jetzt)
        if self.zone_zeit == jetzt:  # alle 2 Sekunden
            self.miete_tick()
        if self.navi and self.navi_freund and self.mp:
            s = self.mp.andere.get(self.navi_freund)
            if not s:
                self.navi_beenden()
            elif math.dist((s["x"], s["z"]), self.navi[1]) > 50:
                self.navi = (self.navi[0], (s["x"], s["z"]))
