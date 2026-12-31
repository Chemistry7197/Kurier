"""Gemeinsam fahren: Konvoi und Räuberjagd, jeweils auch für Solo-Spieler.

Solo fährt beim Konvoi ein LKW mit; Räuber gibt es dort beim Geldtransport.
"""
import math
import random
import time

import kurier_handel as handel

fahrt, leben, pro = handel.fahrt, handel.leben, handel.pro

pro.JOBS.update({
    "Konvoi": ("#5fb4ff", 1.6, 1.4, 1, "Bleibt zusammen, dann lohnt es sich."),
    "Räuberjagd": ("#ff8a3d", 1.8, 1.6, 1, "Alle sind hinter dir her!")})
leben.LADEN["Konvoi"] = ("Übergabe", "Der Konvoi wird entladen")
KONVOI_PLUS = 0.6  # Lohnbonus, wenn ihr immer zusammenbleibt
LKW_TEMPO, LKW_NAH, LKW_WARTET = 75 / 3.6, 150, 250  # m/s, Meter, Meter
LKW_FAHRER = ["Trucker Bo", "Trucker Aiko", "Trucker Gin"]
JAGD_VORSPRUNG, JAGD_DAUER = 15, 900  # Sekunden
JAGD_NAH, JAGD_ZEIT = 30, 2.5  # so nah und so lange zählt als gefangen
JAGD_PREIS = 2500
TREFF_ZEIT, TREFF_AB = 240, 1500  # Sekunden Fahrt, Meter mindestens


class Team(handel.Handel):
    def __init__(self):
        super().__init__()
        self.lkw = None  # Begleiter im Solo-Konvoi
        self.jagd = None  # laufende Räuberjagd, siehe jagd_starten()

    def jobtypen(self):
        return [t for t in super().jobtypen() if t not in ("Konvoi", "Räuberjagd")]

    def annehmen(self):
        if self.jagd and self.jagd["rolle"] == "raeuber":
            self.meldung = "Erst die Jagd beenden"
            return
        super().annehmen()

    def faktor(self, auftrag, ziel):
        f = super().faktor(auftrag, ziel)
        if auftrag["typ"] == "Konvoi" and "mit" in auftrag:
            f *= 1 + KONVOI_PLUS * self.konvoi_anteil(auftrag)
        return f

    # ---------- Gemeinsames ----------
    def treff_ziel(self, mindestens):
        """Zielort für ein Teamspiel oder None mit passender Meldung."""
        if not self.pos or not self.starter:
            self.meldung = "Fahr erst kurz los"
        elif self.auftrag or self.schlepp or self.jagd:
            self.meldung = "Erst den Auftrag beenden"
        elif self.erlaubt():
            self.meldung = self.erlaubt()
        else:
            weit = self.ziele_ab(self.pos, TREFF_ZEIT, mindestens)
            if weit:
                return random.choice(weit)
            self.meldung = self.kein_ziel()
        return None

    def freunde_nah(self):
        return bool(self.mp and self.pos) and any(
            math.dist((s["x"], s["z"]), self.pos) < 300
            for s in self.mp.andere.values())

    # ---------- Konvoi ----------
    @staticmethod
    def konvoi_anteil(a):
        zeit = a["mit"] + a["allein"]
        return a["mit"] / zeit if zeit else 1.0

    def konvoi_geht(self):
        return bool(self.pos and self.ziele_ab(self.pos, TREFF_ZEIT, TREFF_AB))

    def konvoi_starten(self):
        if self.mp and not self.freunde_nah():
            self.meldung = "Dafür muss ein Freund in der Nähe sein"
            return
        ziel = self.treff_ziel(TREFF_AB)
        if not ziel:
            return
        self.rennen_nr += 1
        self.ins_konvoi(ziel)
        if self.auftrag and self.mp:
            self.sende("konvoi", self.rennen_nr, ort=ziel)
        elif self.auftrag:
            self.plane()
            weg = [self.pos, *self.route, tuple(ziel)]
            self.lkw = {"name": random.choice(LKW_FAHRER), "weg": weg, "fort": 0.0,
                        "pos": self.pos, "auftrag": id(self.auftrag),
                        "laenge": sum(map(math.dist, weg, weg[1:]))}
            self.funke(self.lkw["name"], "Ich fahre mit. Lass mich nicht zurück!",
                       "#5fb4ff")

    def ins_konvoi(self, ziel):
        self.ins_rennen("", ziel, "Konvoi")
        if self.auftrag and self.auftrag["typ"] == "Konvoi":
            a = self.auftrag  # Zeit so, dass auch der LKW sie schafft
            a["soll"] = max(a["soll"], a["strecke"] * pro.UMWEG / LKW_TEMPO + 60)

    def lkw_fahren(self, dt):
        lkw, a = self.lkw, self.auftrag
        if not a or lkw["auftrag"] != id(a):
            self.lkw = None
            return
        weg = math.dist(lkw["pos"], self.pos)
        a["mit" if weg < LKW_NAH else "allein"] += dt
        if weg > LKW_WARTET:  # er wartet auf dich
            if not lkw.get("ruft"):
                lkw["ruft"] = True
                self.funke(lkw["name"], "Wo bist du? Ich warte hier.", "#5fb4ff")
            return
        lkw["ruft"] = False
        lkw["fort"] = min(lkw["laenge"], lkw["fort"] + LKW_TEMPO * dt)
        rest = lkw["fort"]
        for von, bis in zip(lkw["weg"], lkw["weg"][1:]):
            stueck = math.dist(von, bis)
            if rest <= stueck:
                t = rest / stueck if stueck else 0
                lkw["pos"] = (von[0] + (bis[0] - von[0]) * t,
                              von[1] + (bis[1] - von[1]) * t)
                return
            rest -= stueck
        lkw["pos"] = lkw["weg"][-1]

    def begleiter(self):
        """(Name, Ort) des nächsten Mitfahrers im Konvoi oder None."""
        if self.lkw:
            return self.lkw["name"], self.lkw["pos"]
        if not self.mp or not self.mp.andere or not self.pos:
            return None
        s = min(self.mp.andere.values(),
                key=lambda s: math.dist((s["x"], s["z"]), self.pos))
        return s["name"], (s["x"], s["z"])

    # ---------- Räuberjagd ----------
    def jagd_starten(self):
        """Du bist der Kurier, alle Freunde in der Nähe jagen dich."""
        if not self.freunde_nah():
            self.meldung = "Dafür muss ein Freund in der Nähe sein"
            return
        ziel = self.treff_ziel(TREFF_AB)
        if not ziel:
            return
        self.rennen_nr += 1
        nummer = f"{self.mp.ich}{self.rennen_nr}"
        self.ins_rennen("", ziel, "Räuberjagd")
        if not self.auftrag:
            return
        jetzt = time.time()
        self.jagd = {"rolle": "kurier", "nr": nummer, "raeuber": {}, "nah": 0.0,
                     "start": jetzt + JAGD_VORSPRUNG, "bis": jetzt + JAGD_DAUER}
        self.sende("jagd", nummer, ort=ziel)
        self.funke("Zentrale", f"{JAGD_VORSPRUNG} Sekunden Vorsprung. Lauf!",
                   fahrt.ROT)

    def jagd_ende(self, sieger=""):
        """Der Kurier entscheidet und sagt es allen."""
        j, self.jagd = self.jagd, None
        if j and j["rolle"] == "kurier":
            self.sende("jagd_ende", f"{j['nr']}:{sieger}")

    def jagd_aufgeben(self):
        if self.jagd and self.jagd["rolle"] == "raeuber":
            self.jagd = None
            self.navi_beenden()
            self.meldung = "Jagd aufgegeben"

    def abbrechen(self, grund="Auftrag abgebrochen"):
        war = self.auftrag
        super().abbrechen(grund)
        self.lkw = None if war else self.lkw
        if war and war["typ"] == "Räuberjagd":
            self.jagd_ende("-")

    def nach_lieferung(self, a, sterne):
        self.lkw = None
        if a["typ"] == "Räuberjagd" and self.jagd:
            if self.jagd["raeuber"]:
                self.konto += JAGD_PREIS
                self.neues.append(f"Allen entkommen!  +{JAGD_PREIS} €")
            self.jagd_ende()
        elif a["typ"] == "Konvoi" and self.konvoi_anteil(a) > 0.8:
            self.neues.append("Perfekter Konvoi!")
            self.zahlen["konvoi"] = self.zahlen.get("konvoi", 0) + 1
        super().nach_lieferung(a, sterne)

    def jagd_tick(self, jetzt, dt):
        j, andere = self.jagd, self.mp.andere if self.mp else {}
        if j["rolle"] == "raeuber":
            if j["kurier"] not in andere or jetzt > j["bis"]:
                self.jagd = None
                self.navi_beenden()
                self.meldung = "Jagd vorbei"
            elif not self.navi:  # dicht dran: Ziel nicht verlieren
                s = andere[j["kurier"]]
                if math.dist((s["x"], s["z"]), self.pos) > 40:
                    self.navi_starten(f"Fang {j['name']}", (s["x"], s["z"]),
                                      j["kurier"])
            return
        if not self.auftrag or self.auftrag["typ"] != "Räuberjagd":
            self.jagd_ende("-")
            return
        if jetzt > j["start"] and not any(i in andere for i in j["raeuber"]):
            serie = self.serie
            self.abbrechen("Die Räuber sind weg" if j["raeuber"] else
                           "Niemand macht bei der Jagd mit")
            self.serie = serie
            return
        if jetzt < j["start"]:
            return
        nah = [i for i in j["raeuber"] if i in andere and math.dist(
            (andere[i]["x"], andere[i]["z"]), self.pos) < JAGD_NAH]
        j["nah"] = max(0.0, j["nah"] + (dt if nah else -dt))
        if j["nah"] >= JAGD_ZEIT:
            name, serie = j["raeuber"][nah[0]], self.serie
            self.jagd_ende(nah[0])
            self.abbrechen(f"{name} hat dich gefangen")
            self.serie = serie  # Spiel unter Freunden kostet keine Serie

    def post(self, spieler, e):
        art, wert, ort = e["art"], str(e["wert"]), e["ort"]
        nr, name = spieler["id"], spieler["name"]
        nah = self.pos and math.dist((spieler["x"], spieler["z"]), self.pos) < 300
        frei = nah and not (self.auftrag or self.schlepp or self.jagd)
        if art == "konvoi" and frei and self.starter:
            self.funke(name, "Konvoi! Bleib in meiner Nähe.", "#5fb4ff")
            self.ins_konvoi(ort)
        elif art == "jagd" and frei and self.starter:
            self.angebote = []
            self.jagd = {"rolle": "raeuber", "nr": wert, "kurier": nr, "name": name,
                         "start": time.time() + JAGD_VORSPRUNG,
                         "bis": time.time() + JAGD_DAUER}
            self.navi_starten(f"Fang {name}", (spieler["x"], spieler["z"]), nr)
            self.funke(name, "Fangt mich, wenn ihr könnt!", fahrt.ROT)
            self.sende("jagd_ja", wert, nr)
        elif art == "jagd_ja":
            j = self.jagd
            if j and j["rolle"] == "kurier" and j["nr"] == wert:
                j["raeuber"][nr] = name
                self.funke(name, "Ich krieg dich!", fahrt.ROT)
        elif art == "jagd_ende":
            nummer, _, sieger = wert.partition(":")
            j = self.jagd
            if (not j or j["rolle"] != "raeuber" or j["nr"] != nummer
                    or j["kurier"] != nr):
                return
            self.jagd = None
            self.navi_beenden()
            if sieger == self.mp.ich:
                self.konto += JAGD_PREIS
                self.verdient += JAGD_PREIS
                self.xp += 250
                self.neues.append(f"{name} gefangen!  +{JAGD_PREIS} €")
            else:
                self.meldung = ("Jagd abgebrochen" if sieger == "-" else
                                f"{name} ist entkommen" if not sieger else
                                "Ein anderer war schneller")
        else:
            super().post(spieler, e)

    def puls(self, jetzt):
        dt = min(1.0, max(0.0, jetzt - self.puls_zeit))
        super().puls(jetzt)
        if self.jagd and self.pos:
            self.jagd_tick(jetzt, dt)

    def paket(self, daten):
        uhr = self.fahrt_uhr
        super().paket(daten)
        if self.lkw and uhr is not None and self.fahrt_uhr is not None:
            dt = (self.fahrt_uhr - uhr) / 1000
            if 0 < dt <= 0.5:
                self.lkw_fahren(dt)
