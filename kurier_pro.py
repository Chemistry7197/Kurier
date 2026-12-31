"""Jobtypen, Jobbörse, Sterne und sicheres Speichern."""
import json
import math
import random
from collections import deque

import fh6_kurier as basis
import fh6_kurier_v2 as v2
import kurier_klasse

KALIB = basis.SPEICHER.with_name("kurier_kalibrierung.json")
STATISTIK = basis.SPEICHER.with_name("kurier_statistik.json")

# Name: (Farbe, Lohnfaktor, Zeitfaktor, Stationen, Nachricht)
JOBS = {
    "Kurier": ("#35d6ff", 1.0, 1.0, 1, "Ein Paket, eine Adresse. Los gehts."),
    "Express": ("#ff2d87", 1.8, 0.85, 1, "Medikamente! Zu spät heißt verloren."),
    "Torte": ("#ffd200", 1.6, 1.3, 1, "Hochzeitstorte. Bitte GANZ sanft."),
    "Taxi": ("#3ddc84", 1.3, 1.1, 2, "Fahrgast abholen und hinbringen."),
    "Tour": ("#b48cff", 1.25, 1.1, 3, "Drei Stopps, eine Runde."),
    "Überführung": ("#ff9446", 1.5, 1.6, 1, "Kundenauto: maximal 130 km/h."),
}
LIMIT = 130 / 3.6  # m/s
# Erwartetes Schnitt-Tempo (m/s) für ein Auto mit PI 100, 200, ... 999
TEMPO = [13, 16, 18, 20, 22, 27, 32, 36, 40, 45]
UMWEG = 1.35  # Straßen sind länger als die Luftlinie
RESTZEIT = 0.25  # so viel von der Zeit bleibt bei guter Fahrt übrig
MAX_STERNE = 3  # für eine perfekte Lieferung
LAENGEN = (120, 200, 320)  # Sekunden Fahrt: ein kurzer, mittlerer, langer Job
GENAU = 8  # Meter, näher dran gilt ein Ort als genau gesetzt


def schreibe(pfad, daten):
    """Erst in Zweitdatei schreiben, damit ein Absturz nichts zerstört."""
    neu = pfad.with_name(pfad.name + ".neu")
    neu.write_text(json.dumps(daten), "utf-8")
    neu.replace(pfad)


def lies(pfad, ersatz):
    return basis.lade(pfad, ersatz)


class Spiel(v2.Karriere):
    def __init__(self):
        super().__init__()
        s = lies(STATISTIK, {})
        self.fahrten, self.sterne = s.get("fahrten", 0), s.get("sterne", 0)
        if s.get("skala") != MAX_STERNE:  # früher gab es bis zu 5 Sterne
            self.sterne = round(self.sterne * MAX_STERNE / 5)
        self.angebote, self.wahl = [], 0
        self.letzte_ziele = deque(maxlen=4)  # letzte Ziele, damit es abwechselt

    # ---------- Speichern und Ziele ----------
    def sichern(self):
        schreibe(self.speicher, {"konto": self.konto, "ziele": self.ziele})

    def ziele_sichern(self):
        schreibe(v2.ZIELE, self.ziele)

    def alles_sichern(self):
        self.sichern()
        schreibe(v2.KARRIERE, {"starter": self.starter, "id": self.starter_id,
                               "stufe": self.stufe, "fassung": v2.FASSUNG})

    def jobtypen(self):
        return list(JOBS)

    def ziel_speichern(self):
        alt = (min(self.ziele, key=lambda z: math.dist(z, self.pos))
               if v2.ENTWICKLER and self.pos and self.ziele else None)
        if not alt or math.dist(alt, self.pos) >= 100:
            super().ziel_speichern()
        elif self.hierher(alt):
            self.meldung = "Lieferziel genau hierher verschoben"
            self.ziele_sichern()
        else:
            self.meldung = "Hier ist schon ein Ziel"

    def hierher(self, ort):
        """Entwickler: einen ungenauen Ort genau auf deine Position schieben.

        False heißt: Du stehst schon genau dort.
        """
        if math.dist(ort[:2], self.pos) <= GENAU:
            return False
        ort[:2] = [round(v, 1) for v in self.pos]
        return True

    def ziel_loeschen(self):
        if not v2.ENTWICKLER or not self.pos or not self.ziele or self.auftrag:
            return
        ziel = min(self.ziele, key=lambda z: math.dist(z, self.pos))
        if math.dist(ziel, self.pos) > 100:
            self.meldung = "Kein Ziel im Umkreis von 100 m"
            return
        self.ziele.remove(ziel)
        self.angebote = []
        self.ziele_sichern()
        self.sichern()
        self.meldung = f"Ziel gelöscht, noch {len(self.ziele)}"

    def abbrechen(self, grund="Auftrag abgebrochen"):
        if self.angebote and not self.auftrag:
            self.angebote, self.meldung = [], "Jobbörse geschlossen"
        super().abbrechen(grund)

    # ---------- Jobbörse ----------
    def fahrweite(self, sekunden):
        """So weit (Luftlinie) kommst du mit deinem Auto in dieser Zeit."""
        return self.soll_tempo() * sekunden / UMWEG

    def ziele_ab(self, ort, sekunden, mindestens=basis.MIN_STRECKE):
        """Ziele in passender Entfernung, sonst die drei nächsten."""
        weit = [z for z in self.ziele if math.dist(z, ort) >= mindestens]
        neu = [z for z in weit if z not in self.letzte_ziele]
        if len(neu) >= 3:
            weit = neu
        grenze = self.fahrweite(sekunden)
        nah = [z for z in weit if math.dist(z, ort) <= grenze]
        if len(nah) >= 3:
            return nah
        return sorted(weit, key=lambda z: math.dist(z, ort))[:3]

    def kette(self, anzahl, sekunden=LAENGEN[1]):
        """Stationen für einen Auftrag, Zwischenstopps liegen näher zusammen.

        None heißt: Von hier aus geht so ein Auftrag nicht.
        """
        stationen, ort = [], self.pos
        for i in range(anzahl):
            if i == anzahl - 1:
                wahl = self.ziele_ab(ort, sekunden)
            else:  # von dort muss es noch weitergehen
                wahl = [z for z in self.ziele_ab(ort, sekunden / 2) if any(
                    math.dist(z, y) >= basis.MIN_STRECKE for y in self.ziele)]
            wahl = [z for z in wahl if z not in stationen] or wahl
            if not wahl:
                return None
            ort = random.choice(wahl)
            stationen.append(ort)
        return stationen

    def angebot(self, typ, stationen):
        strecke, ort = 0, self.pos
        for z in stationen:
            strecke += math.dist(ort, z)
            ort = z
        return {"typ": typ, "stationen": stationen, "strecke": strecke}

    def boerse(self):
        if self.auftrag:
            return
        if not self.starter:
            self.wahl = (self.wahl + 1) % len(v2.STARTER)
        elif self.angebote:
            self.wahl = (self.wahl + 1) % len(self.angebote)
        elif self.erlaubt():
            self.meldung = self.erlaubt()
        elif self.pos is None:
            self.meldung = "Fahr erst kurz los"
        else:
            laengen = random.sample(LAENGEN, 3)
            for typ in random.sample(self.jobtypen(), len(self.jobtypen())):
                if len(self.angebote) == 3:
                    break
                stationen = self.kette(JOBS[typ][3], laengen[len(self.angebote)])
                if stationen:
                    self.angebote.append(self.angebot(typ, stationen))
            self.wahl = 0
            if not self.angebote:
                self.meldung = self.kein_ziel()

    def soll_tempo(self):
        """So schnell sollte dein Auto im Schnitt sein (m/s)."""
        grenze = v2.PI_LIMIT[self.stufe]
        return kurier_klasse.zwischen(TEMPO, v2.PI_LIMIT,
                                      min(self.pi or grenze, grenze))

    def sollzeit(self, typ, strecke):
        return (strecke * UMWEG / self.soll_tempo() + 15) * JOBS[typ][2]

    def schaetzung(self, o):
        """Lohn, wenn du sauber fährst und etwas vor der Zeit ankommst."""
        lohn = basis.GRUND_LOHN + o["strecke"] / 1000 * basis.LOHN_PRO_KM
        lohn += (RESTZEIT * self.sollzeit(o["typ"], o["strecke"])
                 * basis.ZEIT_BONUS)
        lohn *= {"Oldtimer": 1.4, "Pickup": 1.2}.get(self.starter, 1)
        return round(lohn * JOBS[o["typ"]][1] * self.lizenz_lohn())

    def annehmen(self):
        if not self.starter:
            self.waehle(list(v2.STARTER)[self.wahl])
            return
        if self.auftrag or not self.angebote:
            return
        angebot = self.angebote[self.wahl]
        self.angebote = []
        if self.erlaubt():
            self.meldung = self.erlaubt()
            return
        stationen = angebot["stationen"]
        if math.dist(self.pos, stationen[0]) < basis.MIN_STRECKE:
            self.meldung = "Du bist schon fast da. Hol dir neue Aufträge"
            return
        strecke = self.angebot(angebot["typ"], stationen)["strecke"]
        self.auftrag = {
            "typ": angebot["typ"], "ziel": stationen[0], "rest": stationen[1:],
            "strecke": strecke, "zeit": 0.0, "hart": 0.0, "crashs": 0,
            "zuviel": 0.0,
            "soll": self.sollzeit(angebot["typ"], strecke)}
        self.letzte_ziele.extend(stationen)
        self.verlauf, self.wahl = [], 0

    # ---------- Regeln ----------
    def zustand(self):
        a = self.auftrag
        return max(0, round(100 - a["crashs"] * 35 - a["hart"] * 5))

    @staticmethod
    def sterne_jetzt(a):
        """So viele Sterne gäbe es, wenn du jetzt ankommst: 1 bis 3."""
        fehler = min(2, a["crashs"]) + (a["hart"] > 3) + (a["zeit"] > a["soll"])
        return max(1, MAX_STERNE - fehler)

    def lohn(self):
        a = self.auftrag
        geld = super().lohn() * JOBS[a["typ"]][1]
        if a["typ"] == "Torte":
            geld *= self.zustand() / 100
        elif (a["typ"] == "Taxi" and not a.get("gast") and not a["crashs"]
              and a["hart"] < 2):
            geld *= 1.25  # Trinkgeld
        elif a["typ"] == "Überführung":
            geld -= a["zuviel"] * 20
        return max(0, round(geld))

    def update(self, p):
        a = self.auftrag
        if not a or not p["an"]:
            super().update(p)
            return
        ort = (p["x"], p["z"])
        if (a["rest"] and p["tempo"] < 1.5
                and math.dist(ort, a["ziel"]) <= basis.ZIEL_RADIUS):
            a["ziel"] = a["rest"].pop(0)
        vorher = a["zeit"]
        # solange Stationen offen sind, darf die Basis nicht abrechnen
        super().update(p)
        if self.auftrag is a:
            if a["typ"] == "Überführung" and p["tempo"] > LIMIT:
                a["zuviel"] += a["zeit"] - vorher
            if a["typ"] == "Express" and a["zeit"] > a["soll"]:
                self.abbrechen("Zu spät! Auftrag verloren")
            elif a["typ"] == "Torte" and self.zustand() == 0:
                self.abbrechen("Die Torte ist Matsch …")
        elif self.meldung.startswith("Geliefert"):
            sterne = self.sterne_jetzt(a)
            self.fahrten += 1
            self.sterne += sterne
            self.meldung += f"   {sterne} Stern{'e' * (sterne > 1)}"
            schreibe(STATISTIK, {"fahrten": self.fahrten, "sterne": self.sterne,
                                 "skala": MAX_STERNE})
