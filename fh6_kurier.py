"""Grundlage: Telemetrie lesen, sicher laden, ein einfacher Auftrag."""
import json
import math
import random
import struct
import time

import kurier_pfade

PORT = 5607
SPEICHER = kurier_pfade.DATEN / "kurier_stand.json"
PFEIL_SPIEGELN = False  # auf True setzen, falls links und rechts vertauscht sind

ZIEL_RADIUS = 30.0      # m
MIN_STRECKE = 300.0     # m
GRUND_LOHN = 100
LOHN_PRO_KM = 200
ZEIT_BONUS = 1.5        # Euro je gesparte Sekunde
TEMPO_REF = 30.0        # m/s, daraus ergibt sich die Sollzeit
RUTSCHT_AB = 18         # Grad, so quer rutscht das Auto wirklich
RUTSCH_PAUSE = 0.6      # Sekunden, kürzere Rutscher zählen nicht
HART_ABZUG = 0.15       # höchstens so viel vom Lohn kostet wildes Fahren
CRASH_VERLUST = 8.0     # m/s innerhalb von 0,25 s


def lies_paket(daten):
    """Gibt die benötigten Werte zurück oder None bei falscher Größe."""
    if len(daten) != 324:
        return None
    f = lambda offset: struct.unpack_from("<f", daten, offset)[0]
    return {
        "an": struct.unpack_from("<i", daten, 0)[0] == 1,
        "zeit": struct.unpack_from("<I", daten, 4)[0],
        "ax": f(20), "az": f(28),
        "x": f(244), "y": f(248), "z": f(252),
        "tempo": f(256),
        "rutsch": abs(math.degrees(math.atan2(f(32), f(40)))),
    }


def lade(pfad, ersatz):
    """JSON lesen; eine kaputte Datei wird durch die letzte Sicherung ersetzt."""
    def oeffnen(datei):
        daten = json.loads(datei.read_text("utf-8"))
        if ersatz is not None and type(daten) is not type(ersatz):
            raise ValueError("falscher Inhalt")
        return daten

    try:
        return oeffnen(pfad)
    except FileNotFoundError:
        return ersatz
    except PermissionError:  # gerade von einem anderen Programm gesperrt
        time.sleep(0.2)
        try:
            return oeffnen(pfad)
        except (OSError, ValueError):
            pass
    except (OSError, ValueError):
        pass
    try:
        pfad.replace(pfad.with_name(pfad.name + ".defekt"))
    except OSError:
        pass
    kopien = pfad.parent.glob(f"sicherung/*/{pfad.name}")
    for kopie in sorted(kopien, reverse=True):
        try:
            daten = oeffnen(kopie)
        except (OSError, ValueError):
            continue
        print(f"{pfad.name} war beschädigt, Sicherung {kopie.parent.name} geladen.")
        return daten
    print(f"{pfad.name} war beschädigt und wurde beiseitegelegt.")
    return ersatz


class Kurier:
    def __init__(self, speicher=SPEICHER):
        self.speicher = speicher
        stand = lade(speicher, {})
        self.konto = stand.get("konto", 0)
        self.ziele = stand.get("ziele", [])
        self.auftrag = None
        self.pos = None
        self.tempo = 0.0
        self.hoehe = 0.0
        self.kurs = None
        self.letzte_zeit = None
        self.anker = None  # Position für die Fahrtrichtung
        self.verlauf = []  # (zeit, tempo) der letzten 0,25 s
        self.wild = 0.0  # Sekunden am Stück wild gefahren
        self.meldung = "Fahr zu einem Ort und drück F6"

    def sichern(self):
        self.speicher.write_text(
            json.dumps({"konto": self.konto, "ziele": self.ziele}), "utf-8")

    def ziel_speichern(self):
        if self.pos is None:
            self.meldung = "Fahr erst kurz los"
            return
        self.ziele.append(list(self.pos))
        self.sichern()
        self.meldung = f"Ziel {len(self.ziele)} gespeichert"

    def kein_ziel(self):
        return ("Kein Ziel weit genug entfernt, fahr ein Stück weiter"
                if self.ziele else "Es sind noch keine Ziele gesetzt")

    def annehmen(self):
        if self.auftrag:
            return
        if self.pos is None:
            self.meldung = "Fahr erst kurz los"
            return
        weit = [z for z in self.ziele if math.dist(z, self.pos) >= MIN_STRECKE]
        if not weit:
            self.meldung = self.kein_ziel()
            return
        ziel = random.choice(weit)
        strecke = math.dist(ziel, self.pos)
        self.auftrag = {"ziel": ziel, "strecke": strecke, "zeit": 0.0,
                        "soll": strecke / TEMPO_REF + 10, "hart": 0.0, "crashs": 0}
        self.verlauf = []
        self.meldung = "Paket geladen. Los!"

    def abbrechen(self, grund="Auftrag abgebrochen"):
        if self.auftrag:
            self.auftrag = None
            self.meldung = grund

    def lohn(self):
        a = self.auftrag
        basis = GRUND_LOHN + a["strecke"] / 1000 * LOHN_PRO_KM
        zeitbonus = max(0.0, a["soll"] - a["zeit"]) * ZEIT_BONUS
        geld = basis + zeitbonus
        geld -= min(a["hart"] * 15, geld * HART_ABZUG)
        return max(0, round(geld - a["crashs"] * 100))

    def wild_gefahren(self, p):
        """Rutscht das Auto? Normale Kurven zählen nicht, auch schnelle nicht."""
        return p["tempo"] > 8 and RUTSCHT_AB < p["rutsch"] < 100

    def update(self, p):
        if not p["an"]:
            self.letzte_zeit = None
            return
        neu = (p["x"], p["z"])
        dt = 0.0
        if self.letzte_zeit is not None:
            dt = (p["zeit"] - self.letzte_zeit) / 1000
        if not 0 <= dt <= 0.5:  # Pause, Rückspulen, Zählerüberlauf
            dt = 0.0
            self.verlauf = []
        self.letzte_zeit = p["zeit"]

        if self.pos and math.dist(neu, self.pos) > 200:
            self.abbrechen("Schnellreise erkannt, Paket verloren")
            self.anker = None
        self.pos, self.tempo = neu, p["tempo"]
        self.hoehe = p["y"]

        if self.anker is None:
            self.anker = neu
        elif math.dist(neu, self.anker) > 3:
            self.kurs = math.atan2(neu[0] - self.anker[0], neu[1] - self.anker[1])
            self.anker = neu

        a = self.auftrag
        if not a:
            return
        a["zeit"] += dt
        self.wild = self.wild + dt if self.wild_gefahren(p) else 0.0
        if self.wild > RUTSCH_PAUSE:
            a["hart"] += dt
        self.verlauf.append((p["zeit"], p["tempo"]))
        self.verlauf = [(t, v) for t, v in self.verlauf if p["zeit"] - t <= 250]
        if max(v for _, v in self.verlauf) - p["tempo"] > CRASH_VERLUST:
            a["crashs"] += 1
            self.verlauf = [(p["zeit"], p["tempo"])]

        if math.dist(neu, a["ziel"]) <= ZIEL_RADIUS and p["tempo"] < 1.5:
            geld = self.lohn()
            self.konto += geld
            self.auftrag = None
            self.sichern()
            self.meldung = f"Geliefert! +{geld} €"

    def pfeil(self):
        if not self.auftrag or self.kurs is None:
            return "•"
        ziel = self.auftrag["ziel"]
        winkel = math.atan2(ziel[0] - self.pos[0], ziel[1] - self.pos[1]) - self.kurs
        grad = math.degrees(winkel) * (-1 if PFEIL_SPIEGELN else 1)
        return "↑↗→↘↓↙←↖"[round(grad / 45) % 8]

    def anzeige(self):
        zeilen = [f"Konto: {self.konto} €   Ziele: {len(self.ziele)}"]
        a = self.auftrag
        if a:
            zeilen.append(f"{self.pfeil()}  {math.dist(self.pos, a['ziel']):.0f} m")
            zeilen.append(f"Zeit {a['zeit']:.0f}/{a['soll']:.0f} s   "
                          f"Crashs {a['crashs']}")
            zeilen.append(f"Lohn: {self.lohn()} €  (am Ziel anhalten)")
        else:
            zeilen.append(self.meldung)
        return "\n".join(zeilen)
