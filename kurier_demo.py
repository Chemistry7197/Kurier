"""Vorschau ohne Forza: ein Auto fährt von selbst Aufträge (--demo).

Es wird nichts gespeichert, dein Spielstand bleibt unberührt.
"""
import math
import struct
import time

import kurier_pro as pro

WAGEN = 1435  # VW Beetle von 1963, PI 100
ZIELE = [[-700, -5000], [-150, -4300], [-1300, -4500], [100, -5400],
         [-900, -5900], [500, -4700]]
NAMEN = ["Große Allee", "Hauptbahnhof", "Shibuya-Kreuzung", "365 Südbucht",
         "Bezahlparkplatz", "Soko 78"]


def ohne_speichern():
    """Vor dem Anlegen des Spiels aufrufen."""
    pro.schreibe = lambda pfad, daten: None
    pro.lies = lambda pfad, ersatz: ersatz
    pro.basis.lade = lambda pfad, ersatz: ersatz


class Demo:
    def __init__(self, spiel):
        self.spiel = spiel
        spiel.ziele = [list(z) for z in ZIELE]
        spiel.ortsnamen = [[*z, name] for z, name in zip(ZIELE, NAMEN)]
        spiel.stationen, spiel.werkstaetten = [[-420, -4650]], [[-380, -4600]]
        spiel.blitzer = [[-450, -4680, 60]]
        spiel.starter, spiel.starter_id, spiel.konto = "Pickup", WAGEN, 2500
        self.x, self.z, self.v = -700.0, -5000.0, 0.0
        self.start = self.uhr = time.time()
        self.pause = 3.0
        self.nacht = None

    def paket(self):
        """Ein Telemetrie-Paket wie von Forza."""
        jetzt = time.time()
        dt, self.uhr = min(0.1, jetzt - self.uhr), jetzt
        s, ziel = self.spiel, self.spiel.fahrziel()
        if ziel:
            weg = math.dist(ziel, (self.x, self.z))
            if s.navi_karte.route and weg > 40:
                ziel = s.navi_karte.punkt_voraus(12)  # den Straßen folgen
            soll = min(18.0, weg / 2) if weg > 3 else 0.0
            self.v += max(-7 * dt, min(4 * dt, soll - self.v))
            stueck = math.dist(ziel, (self.x, self.z))
            if stueck > 0.1:
                schritt = min(stueck, self.v * dt)
                self.x += (ziel[0] - self.x) / stueck * schritt
                self.z += (ziel[1] - self.z) / stueck * schritt
        else:
            self.v = max(0.0, self.v - 6 * dt)
            self.pause -= dt
            if self.pause < 0:
                self.pause = 4.0
                (s.annehmen if s.angebote else s.boerse)()
        nacht = (jetzt - self.start) % 180 > 90  # alle 90 Sekunden Tag und Nacht
        if nacht != self.nacht:
            self.nacht, s.himmel.stand = nacht, "nacht" if nacht else "tag"
            s.himmel_neu(s.himmel.stand)
        b = bytearray(324)
        struct.pack_into("<iI", b, 0, 1, int((jetzt - self.start) * 1000))
        struct.pack_into("<i", b, 212, WAGEN)
        struct.pack_into("<3i", b, 220, 100, 1, 4)  # PI, Heckantrieb, Zylinder
        struct.pack_into("<f", b, 244, self.x)
        struct.pack_into("<f", b, 252, self.z)
        struct.pack_into("<3f", b, 256, self.v if self.v > 0.8 else 0.0,
                         29400 * self.v / 18, 88)  # Tempo, Leistung, Drehmoment
        b[315] = 120 if self.v < 17 else 60
        return bytes(b)
