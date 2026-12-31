"""Eigene Töne aus dem Ordner "toene", in drei Lautstärken.

Bis zu zwölf Töne klingen gleichzeitig und dürfen ausklingen, Windows mischt sie
(waveOut). Das läuft in einem eigenen Faden, damit die Anzeige nie wartet. Geht
das auf einem PC nicht, spielt winsound immer nur einen Ton.
"""
import array
import atexit
import ctypes
import queue
import random
import tempfile
import threading
import time
import wave
from pathlib import Path

import kurier_pfade

try:
    import winsound
    WINMM = ctypes.WinDLL("winmm")
except (ImportError, AttributeError, OSError):  # kein Windows, z. B. beim Testen
    winsound = WINMM = None

QUELLE = kurier_pfade.PROGRAMM / "toene"
FERTIG = Path(tempfile.gettempdir()) / "kurier_toene"
LAUT = {"laut": 1.0, "normal": 0.5, "leise": 0.2}
# Rang: 0 und 1 Menü, 2 nebenbei, ab 3 wichtig. Sind alle Stimmen belegt, weicht
# der unwichtigste Ton.
RANG = {
    "tick": 0, "wert": 0, "ok": 1, "nein": 1, "zurueck": 1, "seite": 1,
    "reiter": 1, "auf": 1, "zu": 1, "funk": 2, "gebiet": 2, "warnung": 3,
    "blitz": 3, "sirene": 3, "auftrag": 3, "geld": 3, "stern1": 3, "stern2": 3,
    "stern3": 3, "stempel": 3, "erfolg": 4, "level": 5}
VARIANTEN = {"tick": 4, "wert": 3}  # klingt jedes Mal ein bisschen anders
STIMMEN = 12
RUHE = 5.0  # Sekunden ohne Ton, dann gibt Kurier das Audiogerät frei
NEBENBEI = 0.45  # so laut ist Funk, wenn gerade etwas Wichtiges klingt


def dateien():
    """Alle Dateinamen im Ordner toene."""
    return [f"{name}{f'_{i}' if i > 1 else ''}.wav" for name in RANG
            for i in range(1, VARIANTEN.get(name, 1) + 1)]


def fehlende():
    return [name for name in dateien() if not (QUELLE / name).exists()]


def lesen(datei, faktor):
    """(Art, Klangdaten) in der richtigen Lautstärke."""
    with wave.open(str(QUELLE / datei), "rb") as w:
        art, roh = w.getparams(), w.readframes(w.getnframes())
    if faktor == 1:
        return art, roh
    werte, neu = array.array("h", roh), array.array("h")
    for i in range(0, len(werte), 4096):  # in Häppchen, sonst ruckelt das HUD
        neu.extend([int(x * faktor) for x in werte[i:i + 4096]])
        time.sleep(0)
    return art, neu.tobytes()


# ---------- Windows ----------
class Format(ctypes.Structure):  # WAVEFORMATEX
    _fields_ = [("art", ctypes.c_uint16), ("kanaele", ctypes.c_uint16),
                ("rate", ctypes.c_uint32), ("je_sekunde", ctypes.c_uint32),
                ("block", ctypes.c_uint16), ("bits", ctypes.c_uint16),
                ("mehr", ctypes.c_uint16)]


class Kopf(ctypes.Structure):  # WAVEHDR, hält auch die Klangdaten fest
    _fields_ = [("daten", ctypes.c_char_p), ("laenge", ctypes.c_uint32),
                ("aufnahme", ctypes.c_uint32), ("nutzer", ctypes.c_size_t),
                ("zustand", ctypes.c_uint32), ("schleifen", ctypes.c_uint32),
                ("naechster", ctypes.c_void_p), ("frei", ctypes.c_size_t)]


FERTIG_GESPIELT = 1  # WHDR_DONE
STANDARDGERAET = 0xFFFFFFFF  # WAVE_MAPPER


def rufe(name, *werte):
    fehler = getattr(WINMM, name)(*werte)
    if fehler:
        raise OSError(f"{name}: Fehler {fehler}")


class Stimme:
    """Ein eigener Ausgang, spielt einen Ton nach dem anderen."""

    def __init__(self):
        self.griff, self.kopf = ctypes.c_void_p(), None
        self.rang, self.seit = 0, 0.0
        form = Format(1, 2, 48000, 192000, 4, 16, 0)
        rufe("waveOutOpen", ctypes.byref(self.griff),
             ctypes.c_uint32(STANDARDGERAET), ctypes.byref(form),
             ctypes.c_size_t(0), ctypes.c_size_t(0), ctypes.c_uint32(0))

    def ist_frei(self):
        return self.kopf is None or bool(self.kopf.zustand & FERTIG_GESPIELT)

    def leeren(self):
        if self.kopf is not None:
            if not self.ist_frei():
                WINMM.waveOutReset(self.griff)
            WINMM.waveOutUnprepareHeader(self.griff, ctypes.byref(self.kopf),
                                         ctypes.sizeof(Kopf))
            self.kopf = None

    def spielen(self, klang, rang):
        self.leeren()
        kopf = Kopf(daten=klang, laenge=len(klang))
        rufe("waveOutPrepareHeader", self.griff, ctypes.byref(kopf),
             ctypes.sizeof(Kopf))
        self.kopf, self.rang, self.seit = kopf, rang, time.monotonic()
        rufe("waveOutWrite", self.griff, ctypes.byref(kopf), ctypes.sizeof(Kopf))

    def schliessen(self):
        self.leeren()
        WINMM.waveOutClose(self.griff)


# ---------- Abspielen ----------
class Ton:
    """ton = Ton(opt), danach spielt ton("ok") den Ton ab."""

    def __init__(self, opt):
        self.opt = opt  # opt["ton"]: laut, normal, leise oder aus
        self.wartend, self.faden = queue.SimpleQueue(), None
        self.zuletzt, self.menue_ab = {}, 0.0
        self.stimmen, self.klaenge, self.alt = [], {}, WINMM is None
        self.wichtig_ab = -9.0  # wann zuletzt etwas Wichtiges anfing

    def __call__(self, name):
        stufe, jetzt = self.opt["ton"], time.monotonic()
        if (stufe not in LAUT or jetzt - self.zuletzt.get(name, -9) < 0.04
                or (RANG[name] < 2 and jetzt < self.menue_ab)):
            return
        self.zuletzt[name] = jetzt
        if RANG[name] == 1:  # Klick und neue Seite zugleich: der erste zählt
            self.menue_ab = jetzt + 0.05
        self.ausgeben(name, stufe)

    def ausgeben(self, name, stufe):
        if not winsound:
            return
        if not self.faden:
            self.faden = threading.Thread(target=self.arbeiten, daemon=True)
            self.faden.start()
            atexit.register(self.ende)
        self.wartend.put((name, stufe))

    def arbeiten(self):
        while True:
            try:
                auftrag = self.wartend.get(
                    timeout=RUHE if self.stimmen else None)
            except queue.Empty:
                if all(stimme.ist_frei() for stimme in self.stimmen):
                    self.freigeben()  # die Sirene darf erst ausklingen
                continue
            if auftrag is None:
                self.freigeben()
                return
            try:
                self.abspielen(*auftrag)
            except (OSError, EOFError, wave.Error):
                pass  # dann eben ohne Ton

    def ende(self):
        self.wartend.put(None)
        self.faden.join(1)

    def freigeben(self):
        for stimme in self.stimmen:
            stimme.schliessen()
        self.stimmen = []

    def abspielen(self, name, stufe):
        jetzt, rang = time.monotonic(), RANG[name]
        faktor = LAUT[stufe]
        if rang == 2:  # kurz warten, ob gleich etwas Wichtigeres kommt
            time.sleep(0.05)
            if jetzt - self.wichtig_ab < 1.2 or not self.wartend.empty():
                faktor *= NEBENBEI
        elif rang > 2:
            self.wichtig_ab = jetzt
        nummer = random.randint(1, VARIANTEN.get(name, 1))
        datei = f"{name}{f'_{nummer}' if nummer > 1 else ''}.wav"
        if self.alt:
            self.einzeln(datei, faktor, rang)
            return
        if (datei, faktor) not in self.klaenge:
            self.klaenge[datei, faktor] = lesen(datei, faktor)[1]
        klang = self.klaenge[datei, faktor]
        try:
            self.stimme(rang).spielen(klang, rang)
        except OSError:  # Kopfhörer abgezogen? Einmal neu öffnen
            self.freigeben()
            try:
                self.stimme(rang).spielen(klang, rang)
            except OSError:
                self.freigeben()
                self.alt = True
                self.einzeln(datei, faktor, rang)

    def stimme(self, rang):
        """Eine freie Stimme, eine neue oder die unwichtigste."""
        for stimme in self.stimmen:
            if stimme.ist_frei():
                return stimme
        if len(self.stimmen) < STIMMEN:
            self.stimmen.append(Stimme())
            return self.stimmen[-1]
        return min(self.stimmen, key=lambda s: (s.rang, s.seit))

    # ---------- Ersatz: immer nur ein Ton ----------
    belegt = 0, 0.0  # Rang und Ende vom laufenden Ton

    def einzeln(self, datei, faktor, rang):
        jetzt = time.monotonic()
        if jetzt < self.belegt[1] and rang < self.belegt[0]:
            return
        ziel = FERTIG / f"{faktor:.2f}_{datei}"
        if (datei, faktor, "datei") not in self.klaenge:
            art, klang = lesen(datei, faktor)
            FERTIG.mkdir(exist_ok=True)
            with wave.open(str(ziel), "wb") as w:
                w.setparams(art)
                w.writeframes(klang)
            self.klaenge[datei, faktor, "datei"] = art.nframes / art.framerate
        self.belegt = rang, jetzt + self.klaenge[datei, faktor, "datei"]
        winsound.PlaySound(str(ziel), winsound.SND_FILENAME | winsound.SND_ASYNC
                           | winsound.SND_NODEFAULT)
