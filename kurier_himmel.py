"""Ist es im Spiel gerade Nacht?

Forza schickt keine Uhrzeit mit. Kurier schaut deshalb beim Fahren alle paar
Sekunden auf zwei kleine Stellen oben im Bild, wo meistens Himmel ist, und
merkt sich nur, wie hell sie sind. Es wird kein Bild gespeichert.
"""
import math
from collections import deque

import kurier_pro as pro

DATEI = pro.KALIB.with_name("kurier_himmel.json")
# Zwei Stellen neben der Fahrtafel, Anteile vom Bild: links, oben, breit, hoch
FELDER = [(0.255, 0.03, 0.055, 0.14), (0.70, 0.03, 0.11, 0.14)]
PAUSE = 4  # Sekunden zwischen zwei Blicken
ABSTAND = 80  # Meter: im Stand oder in der Garage zählt nichts
GRENZE = 60  # Startwert (0 schwarz, 255 weiß), wird mit der Zeit genauer
BLICKE, DUNKLE = 16, 14  # so viele dunkle Blicke, kein Tunnel ist so lang
HELLE, VON = 4, 6  # hell wird schneller erkannt
BLIND = 12  # so oft ein schwarzes Bild: dann geht es auf diesem PC nicht


class Himmel:
    def __init__(self):
        s = pro.lies(DATEI, {})
        werte = s.get("werte", []) if isinstance(s, dict) else []
        self.werte = ([max(0.0, float(w)) for w in werte]
                      if len(werte) == 32 else [0.0] * 32)
        self.stand = None  # "tag", "nacht" oder None = noch unbekannt
        self.blicke = deque(maxlen=BLICKE)
        self.ort, self.schwarz, self.wert = None, 0, None
        self.grenze = self.trennen()

    def sichern(self):
        pro.schreibe(DATEI, {"werte": [round(w, 1) for w in self.werte]})

    @property
    def blind(self):
        return self.schwarz >= BLIND

    def trennen(self):
        """Grenze zwischen Tag und Nacht aus allen bisherigen Blicken.

        Gesucht ist die Stelle, die helle und dunkle Werte am besten trennt.
        """
        menge = sum(self.werte)
        if menge < 250:
            return GRENZE
        beste, grenze = 0, GRENZE
        for i in range(1, 32):
            a, b = sum(self.werte[:i]), sum(self.werte[i:])
            if min(a, b) < 0.1 * menge:
                continue
            links = sum(w * (j * 8 + 4) for j, w in enumerate(self.werte[:i])) / a
            rechts = sum(w * ((i + j) * 8 + 4)
                         for j, w in enumerate(self.werte[i:])) / b
            if rechts - links > 45 and a * b * (rechts - links) ** 2 > beste:
                beste = a * b * (rechts - links) ** 2
                grenze = (links * 1.2 + rechts * 0.8) / 2
        return max(35, min(110, grenze))

    def sehen(self, ort, felder):
        """felder: je Stelle eine Liste mit Helligkeiten von 0 bis 255.

        Gibt "tag" oder "nacht" zurück, wenn sich etwas geändert hat.
        """
        if self.ort and math.dist(ort, self.ort) < ABSTAND:
            return None
        self.ort = tuple(ort)
        if max(map(max, felder)) < 5:  # ganz schwarz: Aufnahme geht nicht
            self.schwarz += 1
            return None
        self.schwarz = 0
        # je Stelle zählt der hellere Teil, einzelne Lampen fallen so heraus
        self.wert = max(sorted(f)[int(len(f) * 0.7)] for f in felder)
        self.werte[min(31, int(self.wert // 8))] += 1
        if sum(self.werte) > 6000:  # Altes zählt immer weniger
            self.werte = [w / 2 for w in self.werte]
        self.grenze = self.trennen()
        self.blicke.append(self.wert)
        letzte = list(self.blicke)[-VON:]
        neu = self.stand
        if sum(w > self.grenze * 1.35 for w in letzte) >= HELLE:
            neu = "tag"
        elif (len(self.blicke) == BLICKE
              and sum(w < self.grenze for w in self.blicke) >= DUNKLE):
            neu = "nacht"
        if neu == self.stand:
            return None
        self.stand = neu
        return neu
