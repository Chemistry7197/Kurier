"""Tank, Tankstellen und gefahrene Kilometer."""
import math

import kurier_pfade
import kurier_pro as pro

ORDNER = pro.basis.SPEICHER.parent
TANKDATEI = ORDNER / "kurier_tank.json"
STATIONEN = kurier_pfade.karte("kurier_tankstellen.json")  # mit der Mod weitergeben
REICHWEITE = 30000  # Meter mit vollem Tank
PANNE = 200


class Spiel(pro.Spiel):
    def __init__(self):
        super().__init__()
        stand = pro.lies(TANKDATEI, {})
        self.tank = stand.get("tank", 1.0)
        self.meter = stand.get("meter", 0.0)
        self.stationen = pro.lies(STATIONEN, [])
        self.gas, self.gang = 0, 0
        self.uhr = None

    def alles_sichern(self):
        super().alles_sichern()
        pro.schreibe(TANKDATEI, {"tank": self.tank, "meter": self.meter})

    def lohn(self):
        geld = super().lohn()
        if self.stationen and self.tank <= 0:
            geld //= 2
        return max(0, geld)

    def station_nah(self):
        if not self.stationen or not self.pos:
            return None
        return min(self.stationen, key=lambda z: math.dist(z, self.pos))

    def f1(self):
        if pro.v2.ENTWICKLER:
            if self.pos:
                self.stationen.append(list(self.pos))
                pro.schreibe(STATIONEN, self.stationen)
                self.meldung = f"Tankstelle {len(self.stationen)} gespeichert"
        elif self.stationen and self.tank <= 0.05:
            self.konto = max(0, self.konto - PANNE)
            self.tank = 0.3
            self.meldung = f"Pannendienst: 30 % Sprit für {PANNE} €"
            self.alles_sichern()
        else:
            self.meldung = "Pannendienst nur bei leerem Tank"

    def paket(self, daten):
        if len(daten) == 324:
            self.gas, self.gang = daten[315], daten[319]
        alt = self.pos
        super().paket(daten)
        p = pro.basis.lies_paket(daten)
        if not p or not p["an"]:
            self.uhr = None
            return
        dt = 0.0 if self.uhr is None else (p["zeit"] - self.uhr) / 1000
        self.uhr = p["zeit"]
        if not 0 < dt <= 0.5:
            return
        weg = math.dist(alt, self.pos) if alt else 0
        if weg < 60:
            self.meter += weg
            if self.stationen:
                self.tank = max(0.0, self.tank - weg / REICHWEITE * (1 + self.gas / 255))
        self.tanken(dt)

    def tanken(self, dt):
        station = self.station_nah()
        if (station and self.tank < 1 and self.tempo < 1
                and math.dist(station, self.pos) < 30):
            menge = min(0.2 * dt, 1 - self.tank)
            self.tank += menge
            self.bezahlt = getattr(self, "bezahlt", 0.0) + menge * 100
            euro = int(self.bezahlt)  # 1 € je Prozent
            self.bezahlt -= euro
            self.konto = max(0, self.konto - euro)
            self.meldung = f"Tanke {self.tank * 100:.0f} %"
