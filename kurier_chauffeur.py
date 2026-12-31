"""AutoDrive erkennen: Fährt Forza für dich, geht ein Teil an den Chauffeur.

Forza meldet AutoDrive nicht. Die Mod vergleicht deshalb Tastatur und Xbox-
Controller mit dem, was das Auto tut. Nur wer nachweislich so ein Gerät
benutzt, kann als "AutoDrive" gelten. Lenkräder kosten also nie Lohn.
"""
import time

import kurier_schaden

ANTEIL = 0.5  # so viel vom Lohn bekommt der Chauffeur
RUHE = 3.0  # Sekunden ohne eigene Eingabe, dann fährt AutoDrive
TEMPO_AB = 6.0  # m/s
LERNZEIT, SICHER = 15.0, 0.7  # so lange und so oft muss dein Gerät passen


class Chauffeur(kurier_schaden.Schaden):
    def __init__(self):
        super().__init__()
        self.gas_zeit = self.gas_hand = 0.0  # Gas gegeben / davon von Hand
        self.hand_letzte = time.time()
        self.schnellstes = 0.0  # Tempo beim letzten Handgriff
        self.auto_an = False

    def hand(self, jetzt, benutzt):
        """Die Hauptschleife meldet, ob du gerade etwas drückst."""
        if benutzt:
            self.hand_letzte = self.hand_zeit = jetzt
            self.schnellstes = self.tempo

    def geraet_bekannt(self):
        return (self.gas_zeit >= LERNZEIT
                and self.gas_hand / self.gas_zeit >= SICHER)

    def paket(self, daten):
        uhr = self.fahrt_uhr
        super().paket(daten)
        if uhr is None or self.fahrt_uhr is None:
            return
        dt = (self.fahrt_uhr - uhr) / 1000
        if not 0 < dt <= 0.5:
            return
        ohne = time.time() - self.hand_letzte
        gas = self.gas / 255 > 0.5
        if gas and not self.auto_an:  # lernen, womit du fährst
            self.gas_zeit += dt
            self.gas_hand += dt * (ohne < 0.3)
            if self.gas_zeit > 120:  # Altes zählt immer weniger
                self.gas_zeit, self.gas_hand = self.gas_zeit / 2, self.gas_hand / 2
        # Ausrollen ist kein AutoDrive: dabei wird das Auto nur langsamer
        faehrt = self.tempo > TEMPO_AB and (
            gas or self.tempo > self.schnellstes + 3)
        vorher, a = self.auto_an, self.auftrag
        self.auto_an = self.geraet_bekannt() and ohne > RUHE and (
            faehrt or (vorher and self.tempo > 1))
        if self.auto_an and a and a["typ"] != "Rennen":
            a["chauffeur"] = a.get("chauffeur", 0.0) + dt
            if not vorher and not a.get("chauffeur_info"):
                a["chauffeur_info"] = True
                self.funke("Chauffeur", "Ich übernehme. Mein Anteil ist die Hälfte "
                           "für jede Minute, die ich fahre.", "#8fb8ff")

    def chauffeur_anteil(self, a):
        """Anteil am Lohn, der weggeht: 0 bis ANTEIL."""
        return ANTEIL * min(1.0, a.get("chauffeur", 0) / max(1, a.get("zeit", 1)))

    def faktor(self, auftrag, ziel):
        return super().faktor(auftrag, ziel) * (1 - self.chauffeur_anteil(auftrag))

    def nach_lieferung(self, a, sterne):
        if a.get("chauffeur", 0) > 0.5 * a["zeit"]:
            a["stil"] = None  # Fahrstil gibt es nur fürs Selbstfahren
        super().nach_lieferung(a, sterne)

    def hinweise(self):
        liste = super().hinweise()
        if self.auto_an and self.auftrag:
            liste.insert(0, ("AutoDrive fährt  ·  halber Lohn", "#8fb8ff"))
        return liste
