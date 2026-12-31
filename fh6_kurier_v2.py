"""Karriere: Startauto und Lizenzen."""
import json
import struct

import fh6_kurier as basis
import kurier_pfade

STARTER = {
    "Stadtflitzer": "Crashs kosten nur die Hälfte",
    "Oldtimer": "+40 % bei sanfter Fahrt ohne Crash",
    "Pickup": "+20 % Lohn",
}
# Lizenzen: bis zu diesem PI darfst du fahren, los geht es bei 100
PI_LIMIT = [100, 200, 300, 400, 500, 600, 700, 800, 900, 999]
PREIS = [800, 3000, 8000, 18000, 35000, 60000, 100000, 160000, 250000]
AB_LEVEL = [2, 3, 4, 6, 8, 9, 11, 13, 15]
FASSUNG = 2  # Spielstände davor kannten nur 6 Lizenzen ab PI 500
START_AUTOS = "VW Beetle 1963, BMW Isetta oder Wuling Mini EV"
KARRIERE = basis.SPEICHER.with_name("kurier_karriere.json")
ZIELE = kurier_pfade.karte("kurier_ziele.json")  # wird mit der Mod ausgeliefert
ENTWICKLER = kurier_pfade.ENTWICKLER


class Karriere(basis.Kurier):
    def __init__(self):
        super().__init__()
        k = basis.lade(KARRIERE, {})
        self.starter, self.starter_id = k.get("starter"), k.get("id")
        self.stufe = k.get("stufe", 0) if type(k.get("stufe")) is int else 0
        self.umgestellt = bool(self.starter) and k.get("fassung") != FASSUNG
        if self.umgestellt:  # alte Stufe 0 reichte schon bis PI 500
            self.stufe += PI_LIMIT.index(500)
        self.stufe = max(0, min(len(PREIS), self.stufe))
        self.auto, self.pi = 0, 0
        self.route = []  # Punkte bis zum Ziel, siehe kurier_strassen.py
        if ZIELE.exists():
            self.ziele = basis.lade(ZIELE, [])
        elif ENTWICKLER:
            self.ziele_sichern()  # übernimmt bisher gespeicherte Ziele
        else:
            self.ziele = []
        self.meldung = ("Entwicklermodus: F6 speichert ein Ziel" if ENTWICKLER
                        else "F7 für einen Auftrag")

    def ziele_sichern(self):
        ZIELE.write_text(json.dumps(self.ziele), "utf-8")

    def ziel_speichern(self):
        if not ENTWICKLER:
            self.meldung = "Die Ziele stehen schon fest"
            return
        super().ziel_speichern()
        self.ziele_sichern()

    def alles_sichern(self):
        self.sichern()
        KARRIERE.write_text(json.dumps(
            {"starter": self.starter, "id": self.starter_id, "stufe": self.stufe,
             "fassung": FASSUNG}), "utf-8")

    def waehle(self, name):
        if not self.auto:
            self.meldung = "Setz dich ins Auto und fahr los"
        elif self.pi > PI_LIMIT[0]:
            self.meldung = (f"Zu stark! Zum Start höchstens PI {PI_LIMIT[0]}, "
                            f"zum Beispiel {START_AUTOS}")
        else:
            self.starter, self.starter_id = name, self.auto
            self.meldung = f"{name} gewählt. Viel Erfolg!"
            self.alles_sichern()

    def erlaubt(self):
        if not self.starter:
            return "Wähle zuerst dein Startauto"
        if self.stufe == 0 and self.auto != self.starter_id:
            return "Du hast nur dein Startauto"
        if self.pi > PI_LIMIT[self.stufe]:
            return f"Lizenz reicht nur bis PI {PI_LIMIT[self.stufe]}"

    def annehmen(self):
        fehler = self.erlaubt()
        if fehler:
            self.meldung = fehler
        else:
            super().annehmen()

    def kaufen(self):
        if self.auftrag or self.stufe >= len(PREIS):
            return
        preis, ab = PREIS[self.stufe], AB_LEVEL[self.stufe]
        if self.level() < ab:
            self.meldung = f"Die nächste Lizenz gibt es ab Level {ab}"
            return
        if self.konto < preis:
            self.meldung = f"Dir fehlen {preis - self.konto} € für die Lizenz"
            return
        self.konto -= preis
        self.stufe += 1
        self.meldung = f"Neue Lizenz: bis PI {PI_LIMIT[self.stufe]}"
        self.alles_sichern()

    def lohn(self):
        a = self.auftrag
        geld = super().lohn()
        if self.starter == "Stadtflitzer":
            geld += a["crashs"] * 50
        elif self.starter == "Oldtimer" and not a["crashs"] and a["hart"] < 4:
            geld *= 1.4
        elif self.starter == "Pickup":
            geld *= 1.2
        return round(geld * self.lizenz_lohn())

    def lizenz_lohn(self):
        """Mit jeder Lizenz mehr Lohn, am Ende das 3,5-Fache."""
        return 1 + 2.5 * self.stufe / len(PREIS)

    def level(self):
        """Richtiges Level siehe kurier_grind.py."""
        return 99

    def paket(self, daten):
        p = basis.lies_paket(daten)
        if not p:
            return
        if p["an"]:
            self.auto = struct.unpack_from("<i", daten, 212)[0]
            self.pi = struct.unpack_from("<i", daten, 220)[0]
            if self.auftrag and self.erlaubt():
                self.abbrechen("Autowechsel, Paket verloren")
        self.update(p)
