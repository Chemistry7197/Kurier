"""Discord-Status: „Discovering Hokubu“ und darunter dein Auto.

Spricht über die Pipe mit dem Discord-Programm auf demselben PC, ohne Anmeldung.
Läuft in einem eigenen Faden, damit das HUD nie auf Discord wartet. Die Texte
sind immer Englisch, weil andere sie lesen.
"""
import json
import os
import struct
import threading
import time
import uuid

import kurier_klasse
import kurier_menu as km
import kurier_orte

# Application ID aus dem Discord Developer Portal, sie ist nicht geheim.
# Leer = kein Discord-Status.
APP_ID = "1588270285675823199"

SEITE = "https://github.com/Chemistry7197/Kurier"
LOGO = "https://raw.githubusercontent.com/Chemistry7197/Kurier/main/docs/img/discord.png"
PAUSE = 15.0  # Sekunden zwischen zwei Meldungen, öfter erlaubt Discord nicht
NEU_SUCHEN = 30.0  # so oft nachsehen, ob Discord inzwischen läuft
RUHE = 20.0  # so lange ohne Fahrdaten: Spiel steht im Menü
WEG = 600.0  # so lange ohne Fahrdaten: Status ausblenden
HALLO, BILD, ENDE, PING, PONG = range(5)

km.STANDARD.update(discord=True)

# {} ist das Gebiet vom Ziel. Alles andere heißt „Delivering to ...“
JOBS = {
    "Express": "Rushing an express parcel to {}", "Torte": "Delivering a cake to {}",
    "Taxi": "Driving a taxi to {}", "Tour": "On a delivery round to {}",
    "Überführung": "Transferring a car to {}", "Heiße Ware": "Moving hot goods to {}",
    "Nachtlieferung": "On a night delivery to {}",
    "Krankentransport": "Taking a patient to {}", "Fernfahrt": "On a long haul to {}",
    "Abschleppdienst": "Towing a car to {}", "Rennen": "Racing to {}",
    "Geldtransport": "Moving cash to {}", "Bergpost": "Taking mountain post to {}",
    "Driftshow": "Drifting to {}", "Klassikfahrt": "Cruising a classic to {}",
    "VIP-Shuttle": "Driving a VIP to {}", "Konvoi": "In a convoy to {}",
    "Räuberjagd": "Hunting a robber near {}"}


def beschreibung(spiel, still, seit, mitspieler=0, gruppe=""):
    """Was Discord anzeigen soll. None = nichts. still: Sekunden ohne Fahrdaten."""
    if still is None or still > WEG or not spiel.pos:
        return None
    hier = kurier_orte.gebiet(spiel.pos)
    auftrag, fahndung = spiel.auftrag, spiel.fahndung
    if still > RUHE:
        oben = f"Taking a break in {hier}"
    elif fahndung:
        wer = "the police" if fahndung["art"] == "polizei" else "robbers"
        oben = f"Escaping {wer} in {hier}"
    elif auftrag:
        oben = JOBS.get(auftrag["typ"], "Delivering to {}").format(
            kurier_orte.gebiet(auftrag["ziel"]))
    else:
        oben = f"Discovering {hier}"
    status = {
        "type": 0, "details": oben,
        "status_display_type": 2,  # in der Mitgliederliste steht die obere Zeile
        "timestamps": {"start": int(seit * 1000)},
        "assets": {"large_image": LOGO, "large_text": "Kurier for Forza Horizon 6"},
        "buttons": [{"label": "Get the mod", "url": SEITE}]}
    jahr, name = spiel.auto_original(spiel.auto) if spiel.auto else (0, "")
    if spiel.auto:
        klasse = f"{kurier_klasse.klasse(spiel.pi)[0]} {spiel.pi}"
        wagen = f"{jahr} {name}" if jahr else name
        status["state"] = f"{wagen[:110]} ({klasse})" if wagen else f"Class {klasse}"
    if mitspieler:
        status["party"] = {"id": gruppe, "size": [mitspieler + 1,
                                                  max(8, mitspieler + 1)]}
    return status


class Leitung:
    """Eine offene Verbindung zum Discord-Programm."""

    def __init__(self, pipe):
        self.pipe = pipe
        self.senden(HALLO, {"v": 1, "client_id": APP_ID})
        self.antwort()

    @staticmethod
    def suchen():
        """Pipe von Discord öffnen, None wenn es nicht läuft."""
        for nummer in range(10):
            try:
                return open(rf"\\.\pipe\discord-ipc-{nummer}", "r+b", buffering=0)
            except OSError:
                pass
        return None

    def senden(self, art, inhalt):
        daten = json.dumps(inhalt).encode()
        self.pipe.write(struct.pack("<II", art, len(daten)) + daten)

    def lesen(self, menge):
        daten = b""
        while len(daten) < menge:
            stueck = self.pipe.read(menge - len(daten))
            if not stueck:
                raise OSError("Discord wurde beendet")
            daten += stueck
        return daten

    def antwort(self):
        """Auf die Antwort warten, unterwegs jeden Ping beantworten."""
        while True:
            art, laenge = struct.unpack("<II", self.lesen(8))
            inhalt = json.loads(self.lesen(laenge) or b"{}")
            if art == PING:
                self.senden(PONG, inhalt)
            elif art == ENDE:
                raise ValueError(inhalt.get("message", "Discord lehnt ab"))
            else:
                return inhalt

    def zeigen(self, status):
        self.senden(BILD, {"cmd": "SET_ACTIVITY", "nonce": str(uuid.uuid4()),
                           "args": {"pid": os.getpid(), "activity": status}})
        inhalt = self.antwort()
        if inhalt.get("evt") == "ERROR":
            raise ValueError(inhalt.get("data", {}).get("message", "Fehler"))

    def schliessen(self):
        try:
            self.pipe.close()
        except OSError:
            pass


class Discord:
    def __init__(self, suchen=Leitung.suchen):
        self.suchen, self.seit = suchen, time.time()
        self.status, self.gezeigt = None, None
        self.geprueft, self.faden = 0.0, None
        self.gruppe = uuid.uuid4().hex  # zufällig, nie der Raumcode
        self.wach = threading.Event()

    def takt(self, jetzt, spiel, zuletzt, netz=None):
        """Aus der Hauptschleife: einmal je Sekunde den Status bestimmen."""
        if not APP_ID or jetzt - self.geprueft < 1:
            return
        self.geprueft = jetzt
        self.status = beschreibung(
            spiel, jetzt - zuletzt if zuletzt else None, self.seit,
            len(netz.andere) if netz else 0,
            self.gruppe) if spiel.opt["discord"] else None
        if self.status and not self.faden:
            self.faden = threading.Thread(target=self.laufen, daemon=True)
            self.faden.start()
        self.wach.set()

    def laufen(self):
        """Eigener Faden: verbinden, melden, bei Abbruch neu suchen."""
        leitung = None
        while True:
            self.wach.wait()
            self.wach.clear()
            status = self.status
            if status == self.gezeigt or (not leitung and not status):
                continue
            try:
                if not leitung:
                    pipe = self.suchen()
                    if not pipe:
                        time.sleep(NEU_SUCHEN)
                        continue
                    leitung = Leitung(pipe)
                leitung.zeigen(status)
                self.gezeigt = status
                time.sleep(PAUSE)
            except ValueError as fehler:  # Discord mag die Meldung nicht
                print("Discord-Status:", fehler)
                return
            except OSError:  # Discord wurde beendet
                if leitung:
                    leitung.schliessen()
                leitung, self.gezeigt = None, None
                time.sleep(NEU_SUCHEN)
