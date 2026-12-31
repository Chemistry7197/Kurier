"""Level, Serien, Tagesaufgaben, Erfolge und Upgrades."""
import datetime
import random

import kurier_glas as glas

pro = glas.pro
DATEI = pro.KALIB.with_name("kurier_fortschritt.json")

# Name: (Wirkung je Stufe, Grundpreis)
UPGRADES = {"Trinkgeld": ("+5 % Lohn", 2000),
            "Spartank": ("-12 % Verbrauch", 1500),
            "Zeitpuffer": ("+7 % Zeit", 2500)}
MAX_STUFE = 5

# Erfolge: Zähler -> (Titel, Ziele)
ERFOLGE = {"fahrten": ("Lieferungen", [1, 10, 50, 100, 500]),
           "km": ("Kilometer", [10, 50, 250, 1000]),
           "sauber": ("Ohne Crash", [5, 25, 100, 300]),
           "beste_serie": ("Serie", [5, 10, 25, 50]),
           "note_s": ("Stil-Note S", [1, 10, 50]),
           "flucht": ("Entkommen", [1, 10, 50])}

# Tagesaufgaben: (Text, Zähler, Ziel, Geld)
AUFGABEN = [("Liefere {} Aufträge", "fahrten", 5, 2000),
            ("Fahr {} km mit Auftrag", "km", 8, 2000),
            ("{} Aufträge ohne Crash", "sauber", 3, 2500),
            ("{}x drei Sterne", "perfekt", 3, 3000),
            ("{}x Express", "Express", 2, 2500),
            ("{}x Torte", "Torte", 2, 2500),
            ("{}x Taxi", "Taxi", 2, 2500)]


class Spiel(glas.Spiel):
    def __init__(self):
        super().__init__()
        s = pro.lies(DATEI, {})
        self.xp = s.get("xp", 0)
        self.serie = s.get("serie", 0)
        self.zahlen = s.get("zahlen", {})
        if "fuenf" in self.zahlen:  # hieß so, als es noch 5 Sterne gab
            self.zahlen["perfekt"] = self.zahlen.pop("fuenf")
        self.upgrades = s.get("upgrades", {})
        self.erreicht = s.get("erreicht", {})
        self.tag = s.get("tag", {})
        self.neues = []  # Meldungen für Level, Erfolge, Aufgaben
        self.panel, self.kauf = False, 0
        self.verdient = 0  # Einnahmen seit dem Start
        self.neuer_tag()

    def alles_sichern(self):
        super().alles_sichern()
        pro.schreibe(DATEI, {
            "xp": self.xp, "serie": self.serie, "zahlen": self.zahlen,
            "upgrades": self.upgrades, "erreicht": self.erreicht,
            "tag": self.tag})

    def neuer_tag(self):
        heute = datetime.date.today().isoformat()
        if self.tag.get("datum") == heute:
            return
        wahl = random.Random(heute).sample(range(len(AUFGABEN)), 3)
        self.tag = {"datum": heute, "stand": {str(i): 0 for i in wahl}}

    # ---------- Werte ----------
    def level(self):
        return int((self.xp / 250) ** 0.5) + 1

    def bonus(self):
        """Lohnaufschlag aus Serie, Level und Trinkgeld-Upgrade."""
        return (min(self.serie, 10) * 0.05 + min(self.level() - 1, 50) * 0.02
                + self.upgrades.get("Trinkgeld", 0) * 0.05)

    def lohn(self):
        return round(super().lohn() * (1 + self.bonus()))

    # ---------- Ereignisse ----------
    def annehmen(self):
        if self.panel and not self.auftrag:
            self.upgrade_kaufen()
            return
        vorher = self.auftrag
        super().annehmen()
        if self.auftrag and self.auftrag is not vorher:
            self.auftrag["soll"] *= 1 + 0.07 * self.upgrades.get("Zeitpuffer", 0)

    def boerse(self):
        if self.panel and not self.auftrag:
            self.kauf = (self.kauf + 1) % len(UPGRADES)
        else:
            super().boerse()

    def upgrade_kaufen(self):
        name = list(UPGRADES)[self.kauf]
        stufe = self.upgrades.get(name, 0)
        preis = UPGRADES[name][1] * (stufe + 1)
        if stufe >= MAX_STUFE:
            self.meldung = f"{name} ist schon voll ausgebaut"
        elif self.konto < preis:
            self.meldung = f"{name} kostet {preis} €"
        else:
            self.konto -= preis
            self.upgrades[name] = stufe + 1
            self.meldung = f"{name} jetzt Stufe {stufe + 1}"
            self.alles_sichern()

    def abbrechen(self, grund="Auftrag abgebrochen"):
        if self.auftrag:
            self.serie = 0
        super().abbrechen(grund)

    def paket(self, daten):
        vorher = self.tank
        super().paket(daten)
        if self.tank < vorher:  # Spartank gibt einen Teil zurück
            spar = 0.12 * self.upgrades.get("Spartank", 0)
            self.tank += (vorher - self.tank) * spar

    def update(self, p):
        a, sterne, konto = self.auftrag, self.sterne, self.konto
        super().update(p)
        if a and not self.auftrag and self.meldung.startswith("Geliefert"):
            self.belohnen(a, self.sterne - sterne)
            self.verdient += max(0, self.konto - konto)

    def belohnen(self, a, sterne):
        self.neuer_tag()
        level = self.level()
        sauber = not a["crashs"]
        self.serie = self.serie + 1 if sauber else 0
        km = a["strecke"] / 1000
        plus = {"fahrten": 1, "km": km, "sauber": int(sauber),
                "perfekt": int(sterne == pro.MAX_STERNE), a["typ"]: 1}
        for name, wert in plus.items():
            self.zahlen[name] = self.zahlen.get(name, 0) + wert
        self.zahlen["beste_serie"] = max(self.serie,
                                         self.zahlen.get("beste_serie", 0))
        xp = round(100 + km * 100 + 100 * sterne / pro.MAX_STERNE)
        self.xp += xp
        self.meldung += f"   +{xp} XP"

        for i, stand in self.tag["stand"].items():
            text, name, ziel, geld = AUFGABEN[int(i)]
            neu = stand + plus.get(name, 0)
            self.tag["stand"][i] = neu
            if stand < ziel <= neu:
                self.konto += geld
                self.xp += 300
                self.neues.append(f"Tagesaufgabe geschafft  +{geld} €")

        for name, (titel, ziele) in ERFOLGE.items():
            n = self.erreicht.get(name, 0)
            while n < len(ziele) and self.zahlen.get(name, 0) >= ziele[n]:
                geld = 500 * (n + 1) ** 2
                self.konto += geld
                self.neues.append(f"Erfolg: {titel} {ziele[n]}  +{geld} €")
                n += 1
            self.erreicht[name] = n

        if self.level() > level:
            self.neues.insert(0, f"LEVEL {self.level()}!  Mehr Lohn für dich")
        self.alles_sichern()
