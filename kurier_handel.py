"""Geld: Mitarbeiter, Schwarzmarkt und Kredit.

Preise und Chancen stehen oben und lassen sich hier ändern.
"""
import datetime
import math
import random
import time

import kurier_fahrt as fahrt

laden, leben, km, pro = fahrt.laden, fahrt.leben, fahrt.km, fahrt.pro
DATEI = pro.KALIB.with_name("kurier_handel.json")

# ---------- Mitarbeiter ----------
AUSHILFE_LEVEL = 6  # ab hier ein Fahrer ohne eigene Firma
MAX_KOENNEN = 5
TOUR_MINUTEN = (4, 10)
LEHRE = 15  # Touren je Können bis zur nächsten Stufe
BEWERBER_STUNDEN = 2  # so oft gibt es neue Bewerber
# Fahrweise: (Name, Lohn, Unfallrisiko)
FAHRWEISEN = [("Vorsichtig", 0.8, 0.3), ("Normal", 1.0, 1.0), ("Riskant", 1.3, 2.2)]
NAMEN = leben.FAHRER + ["Mei", "Kenta", "Lina", "Tom", "Daiki", "Nora", "Shun",
                        "Ella", "Ryo", "Finn", "Kana", "Ben"]

# ---------- Schwarzmarkt: Ware -> Grundpreis ----------
WAREN = {"Sammelkarten": 40, "Retro-Konsolen": 120, "Tuningteile": 300,
         "Sneaker": 550, "Kameras": 1100, "Designer-Uhren": 2400}
PREIS_VON, PREIS_BIS = 0.72, 1.32  # Schwankung zwischen den Gebieten
DRUCK = 0.02  # so viel ändert jedes gehandelte Stück den Preis
VERKAUF = 0.95  # Händler zahlt etwas weniger, als er verlangt
PREIS_STUNDEN = 6  # danach gibt es neue Preise
KOFFERRAUM = [(8, 0), (14, 25000), (20, 90000)]  # (Plätze, Preis)
RAZZIA_AB = 1500  # Warenwert, ab dem die Polizei sich interessiert
RAZZIA_KM = 0.05  # Chance je gefahrenem Kilometer
HAENDLER_NAH = 60  # Meter

# ---------- Kredit: (Summe, Zinsen, ab Level) ----------
KREDITE = [(5000, 0.10, 2), (25000, 0.12, 6), (100000, 0.15, 12)]
TILGUNG = 0.25  # Anteil jeder Lieferung


class Handel(fahrt.Fahrt):
    def __init__(self):
        super().__init__()
        s = pro.lies(DATEI, {})
        self.leute = s.get("leute", [])
        self.kasse_ohne = s.get("kasse", 0.0)  # Kasse, solange es keine Firma gibt
        self.ware = {w: n for w, n in s.get("ware", {}).items() if w in WAREN}
        self.einkauf = s.get("einkauf", {})  # Ware -> bezahlter Schnitt
        self.koffer = s.get("koffer", 0)
        self.druck = s.get("druck", {})
        self.schulden = s.get("schulden", 0)
        self.kredit = s.get("kredit", 0)  # ursprüngliche Rückzahlsumme
        self.eingestellt = s.get("eingestellt", [])  # heutige Bewerber, schon da
        self.razzia_weg, self.letzte_rate = 0.0, 0
        self.haendler_stand = None, {}
        if self.firma:  # Fahrer aus älteren Spielständen übernehmen
            da = {p["name"] for p in self.leute}
            for name in self.firma["fahrer"]:
                if name not in da and len(self.leute) < leben.MAX_FAHRER:
                    self.leute.append(self.neuer(name, 2))
            self.firma["fahrer"] = [p["name"] for p in self.leute]

    def alles_sichern(self):
        super().alles_sichern()
        pro.schreibe(DATEI, {
            "leute": self.leute, "kasse": self.kasse_ohne, "ware": self.ware,
            "einkauf": self.einkauf, "koffer": self.koffer, "druck": self.druck,
            "schulden": self.schulden, "kredit": self.kredit,
            "eingestellt": self.eingestellt})

    # ---------- Mitarbeiter ----------
    @property
    def kasse(self):
        return self.firma["kasse"] if self.firma else self.kasse_ohne

    @kasse.setter
    def kasse(self, wert):
        if self.firma:
            self.firma["kasse"] = wert
        else:
            self.kasse_ohne = wert

    def plaetze(self):
        if self.firma:
            return leben.MAX_FAHRER
        return int(self.level() >= AUSHILFE_LEVEL)

    def neuer(self, name, koennen):
        p = {"name": name, "koennen": koennen, "touren": 0, "unfaelle": 0,
             "weise": 1, "verdient": 0}
        self.neue_tour(p, time.time())
        return p

    @staticmethod
    def leistung(koennen):
        return 0.8 + 0.1 * koennen

    @staticmethod
    def unfall_chance(p):
        return (0.15 - 0.025 * p["koennen"]) * FAHRWEISEN[p["weise"]][2]

    def park(self):
        return 1 + 0.5 * (self.firma["fuhrpark"] if self.firma else 0)

    def neue_tour(self, p, ab):
        ziele = [leben.gebiet(z) for z in self.ziele] or list(leben.GEBIETE)
        p.update(ab=ab, bis=ab + random.uniform(*TOUR_MINUTEN) * 60,
                 ort=random.choice(ziele), panne=False)

    def rate(self, p):
        """Erwartete Einnahmen je Minute."""
        _, lohn, _ = FAHRWEISEN[p["weise"]]
        return (leben.FAHRER_LOHN * self.leistung(p["koennen"]) * lohn
                * self.park() * (1 - self.unfall_chance(p)))

    def firma_rate(self):
        return sum(map(self.rate, self.leute))

    def firma_tick(self):
        """Fertige Touren abrechnen, auch die aus der Zeit ohne Spiel."""
        jetzt = time.time()
        if self.firma:
            self.firma["zeit"] = jetzt
        grenze = jetzt - leben.KASSE_MINUTEN * 60
        voll = self.firma_rate() * leben.KASSE_MINUTEN
        for p in self.leute:
            if p["ab"] > jetzt + 60:  # Uhr wurde zurückgestellt
                self.neue_tour(p, jetzt)
            if p["bis"] < grenze:  # mehr als eine volle Kasse zählt nicht
                self.neue_tour(p, grenze)
            while p["bis"] <= jetzt:
                self.tour_ende(p, voll, p["bis"] > jetzt - 30)

    def tour_ende(self, p, voll, melden):
        if p["panne"]:  # war in der Werkstatt, fährt jetzt wieder los
            self.neue_tour(p, p["bis"])
            return
        minuten = (p["bis"] - p["ab"]) / 60
        geld = (minuten * leben.FAHRER_LOHN * self.leistung(p["koennen"])
                * FAHRWEISEN[p["weise"]][1] * self.park())
        if random.random() < self.unfall_chance(p):
            p["unfaelle"] += 1
            self.kasse = max(0.0, self.kasse - geld / 2)
            p.update(ab=p["bis"], bis=p["bis"] + 300, panne=True)
            if melden:
                self.funke(p["name"], "Chef, nicht böse sein. Das Auto muss in "
                           "die Werkstatt.", fahrt.ROT)
            return
        self.kasse = max(self.kasse, min(voll, self.kasse + geld))
        p["touren"] += 1
        p["verdient"] += round(geld)
        if (p["koennen"] < MAX_KOENNEN
                and p["touren"] >= LEHRE * p["koennen"] * (p["koennen"] + 1) / 2):
            p["koennen"] += 1
            self.neues.append(f"{p['name']} hat jetzt Können {p['koennen']}")
        elif melden and random.random() < 0.3:
            self.funke(p["name"], random.choice([
                f"Lieferung in {p['ort']} erledigt, Chef!",
                "Kunde war super zufrieden.", "Stau, aber geschafft.",
                f"In {p['ort']} ist heute viel los."]))
        self.neue_tour(p, p["bis"])

    def bewerber(self):
        """Drei Bewerber, alle paar Stunden neue: [(Name, Können, Preis)]."""
        nummer = int(time.time() // (BEWERBER_STUNDEN * 3600))
        wuerfel = random.Random(f"bewerber{nummer}")
        namen = wuerfel.sample(NAMEN, 6)
        da = {p["name"] for p in self.leute}
        liste = []
        for i, name in enumerate(namen):
            koennen = (1, 2, 4)[i % 3] - (wuerfel.random() < 0.4 and i % 3 > 0)
            if name not in da and f"{nummer}{name}" not in self.eingestellt:
                liste.append((name, koennen, self.preis_bewerber(koennen)))
        return liste[:3]

    def preis_bewerber(self, koennen):
        if not self.firma:
            return 8000 * koennen
        return 20000 * koennen * (len(self.leute) + 1)

    def preis_fahrer(self):
        return min((b[2] for b in self.bewerber()), default=0)

    def einstellen(self, name=None):
        liste = self.bewerber()
        wahl = next((b for b in liste if b[0] == name),
                    None if name or not liste else min(liste, key=lambda b: b[2]))
        if not wahl:
            self.meldung = "Gerade sucht niemand Arbeit"
        elif len(self.leute) >= self.plaetze():
            self.meldung = ("Dein Team ist voll" if self.firma or self.leute
                            else f"Eine Aushilfe gibt es ab Level {AUSHILFE_LEVEL}")
        elif self.bezahle(wahl[2], wahl[0]):
            self.firma_tick()
            self.leute.append(self.neuer(wahl[0], wahl[1]))
            nummer = int(time.time() // (BEWERBER_STUNDEN * 3600))
            self.eingestellt = [e for e in self.eingestellt
                                if e.startswith(str(nummer))] + [f"{nummer}{wahl[0]}"]
            self.team_abgleich()
            self.funke(wahl[0], "Danke für den Job, Chef!", "#c6ff00")

    def entlassen(self, name):
        self.firma_tick()
        self.leute = [p for p in self.leute if p["name"] != name]
        self.meldung = f"{name} arbeitet nicht mehr für dich"
        self.team_abgleich()

    def team_abgleich(self):
        if self.firma:
            self.firma["fahrer"] = [p["name"] for p in self.leute]
        self.story()
        self.alles_sichern()

    def fahrweise(self, name):
        for p in self.leute:
            if p["name"] == name:
                p["weise"] = (p["weise"] + 1) % len(FAHRWEISEN)
                self.meldung = f"{name} fährt jetzt: {FAHRWEISEN[p['weise']][0]}"

    def firma_gruenden(self):
        hatte = self.firma
        super().firma_gruenden()
        if self.firma and not hatte:  # die Aushilfe kommt mit
            self.firma["kasse"], self.kasse_ohne = self.kasse_ohne, 0.0
            self.team_abgleich()

    def kasse_leeren(self):
        geld = int(self.kasse)
        if geld:
            self.kasse -= geld
            self.konto += geld
            self.meldung = f"{geld} € aus der Kasse geholt"
            self.alles_sichern()

    # ---------- Schwarzmarkt ----------
    @staticmethod
    def preis_nummer():
        return int(time.time() // (PREIS_STUNDEN * 3600))

    def haendler(self):
        """{Gebiet: Ort}. Jeden Tag steht der Händler an einem anderen Ziel."""
        stand = (datetime.date.today().isoformat(), len(self.ziele),
                 tuple(self.ziele[-1]) if self.ziele else None)
        if stand == self.haendler_stand[0]:
            return self.haendler_stand[1]
        nach = {}
        for z in self.ziele:
            nach.setdefault(leben.gebiet(z), []).append(z)
        orte = {g: tuple(random.Random(stand[0] + g).choice(sorted(orte)))
                for g, orte in nach.items()}
        self.haendler_stand = stand, orte
        return orte

    def haendler_hier(self):
        """Gebiet des Händlers, neben dem du stehst."""
        if not self.pos or self.tempo >= 1.5:
            return None
        return next((g for g, ort in self.haendler().items()
                     if math.dist(ort, self.pos) < HAENDLER_NAH), None)

    def druck_von(self, gebiet, ware):
        nummer = str(self.preis_nummer())
        if self.druck.get("nummer") != nummer:
            self.druck = {"nummer": nummer}
        return self.druck.get(f"{gebiet}|{ware}", 0)

    def warenpreis(self, gebiet, ware, verkaufen=False):
        wuerfel = random.Random(f"{self.preis_nummer()}{gebiet}{ware}")
        menge = self.druck_von(gebiet, ware) - verkaufen
        preis = (WAREN[ware] * wuerfel.uniform(PREIS_VON, PREIS_BIS)
                 * (1 + DRUCK) ** menge)
        return max(1, int(preis * VERKAUF) if verkaufen else math.ceil(preis))

    def geladen(self):
        return sum(self.ware.values())

    def platz(self):
        return KOFFERRAUM[self.koffer][0]

    def warenwert(self):
        return sum(WAREN[w] * n for w, n in self.ware.items())

    def handeln(self, ware, menge):
        """menge > 0 kauft, menge < 0 verkauft. Geht nur beim Händler."""
        gebiet = self.haendler_hier()
        if not gebiet:
            self.meldung = "Dafür musst du beim Händler stehen"
            return
        if self.fahndung:
            self.meldung = "Nicht, solange die Polizei hinter dir her ist!"
            return
        kaufen, geld, stueck = menge > 0, 0, 0
        for _ in range(abs(menge)):
            preis = self.warenpreis(gebiet, ware, not kaufen)
            alt = self.ware.get(ware, 0)
            if kaufen and (self.geladen() >= self.platz() or self.konto < preis):
                break
            if not kaufen and not alt:
                break
            if kaufen:
                self.einkauf[ware] = (self.einkauf.get(ware, 0) * alt + preis) / (
                    alt + 1)
            self.konto += -preis if kaufen else preis
            self.ware[ware] = alt + (1 if kaufen else -1)
            self.druck[f"{gebiet}|{ware}"] = self.druck_von(gebiet, ware) + (
                1 if kaufen else -1)
            geld, stueck = geld + preis, stueck + 1
        if stueck:
            self.meldung = (f"{stueck}x {ware} "
                            f"{'gekauft' if kaufen else 'verkauft'}: {geld} €")
            self.alles_sichern()
        else:
            self.meldung = ("Nichts zum Verkaufen" if not kaufen else
                            "Der Kofferraum ist voll"
                            if self.geladen() >= self.platz() else
                            "Dein Geld reicht nicht")

    def koffer_ausbauen(self):
        if self.koffer + 1 < len(KOFFERRAUM) and self.bezahle(
                KOFFERRAUM[self.koffer + 1][1], "den Kofferraum"):
            self.koffer += 1
            self.meldung = f"Jetzt passen {self.platz()} Teile rein"
            self.alles_sichern()

    def beschlagnahmen(self, grund):
        if self.geladen():
            self.neues.append(f"{grund}: {self.geladen()} Teile vom Schwarzmarkt")
            self.ware = {}

    def paket(self, daten):
        alt = self.pos
        super().paket(daten)
        if (not alt or not self.geladen() or self.fahndung
                or self.warenwert() < RAZZIA_AB):
            return
        weg = math.dist(alt, self.pos)
        if weg < 200:
            self.razzia_weg += weg
        if self.razzia_weg >= 1000:  # jeden Kilometer einmal würfeln
            self.razzia_weg = 0.0
            if random.random() < RAZZIA_KM:
                self.verfolgen(1 + (self.warenwert() > 10000)
                               + (self.warenwert() > 25000),
                               "Verdächtiger Kofferraum gemeldet. Anhalten!")

    def navi_ziele(self):
        ziele, orte = super().navi_ziele(), self.haendler()
        if orte and self.pos:
            nah = min(orte, key=lambda g: math.dist(orte[g], self.pos))
            stelle = next((i for i, z in enumerate(ziele)
                           if z[0] in leben.GEBIETE), len(ziele))
            ziele.insert(stelle, ("Schwarzmarkt", f"in {nah}", orte[nah], None))
        return ziele

    # ---------- Kredit ----------
    def kredit_nehmen(self, nr):
        summe, zins, level = KREDITE[nr]
        if self.schulden:
            self.meldung = "Erst den alten Kredit abzahlen"
        elif self.level() < level:
            self.meldung = f"Diesen Kredit gibt es ab Level {level}"
        else:
            self.konto += summe
            self.schulden = self.kredit = round(summe * (1 + zins))
            self.meldung = f"{summe} € Kredit bekommen"
            self.alles_sichern()

    def tilgen(self, geld):
        rate = max(0, min(self.schulden, self.konto, round(geld)))
        if not rate:
            return 0
        self.konto -= rate
        self.schulden -= rate
        if not self.schulden:
            self.kredit = 0
            self.neues.append("Kredit abbezahlt!")
        self.alles_sichern()
        return rate

    def update(self, p):
        fahrten, konto, self.letzte_rate = self.fahrten, self.konto, 0
        super().update(p)
        if self.schulden and self.fahrten > fahrten:
            self.letzte_rate = self.tilgen((self.konto - konto) * TILGUNG)

    def hinweise(self):
        liste = super().hinweise()
        if self.pos and self.haendler_hier() and not self.auftrag:
            liste.append((f"Schwarzmarkt  ·  {self.tasten.kappe('schnell')}",
                          "#c39bff"))
        return liste
