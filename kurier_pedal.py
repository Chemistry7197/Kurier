"""Lässt Schäden wirklich spüren: tippt die normale Bremstaste an.

Das ist ein ganz normaler Tastendruck an Windows, wie von deiner Tastatur.
Spieldateien und Speicher bleiben unberührt. Ist aus, bis du es einschaltest,
und macht in Rennen, Menüs und Pausen nichts.
"""
import atexit
import ctypes

TAKT = 0.3  # Sekunden für einmal Drücken und Loslassen
RUCKELN = 1.5  # so oft ruckt der Motor, wenn der Sprit fast leer ist
STEHT = 1.5  # m/s: darunter loslassen, sonst fährt das Auto rückwärts


class Maus(ctypes.Structure):  # nur wegen der richtigen Größe für Windows
    _fields_ = [("dx", ctypes.c_int32), ("dy", ctypes.c_int32),
                ("daten", ctypes.c_uint32), ("art", ctypes.c_uint32),
                ("zeit", ctypes.c_uint32), ("extra", ctypes.c_size_t)]


class Taste(ctypes.Structure):
    _fields_ = [("code", ctypes.c_uint16), ("scan", ctypes.c_uint16),
                ("art", ctypes.c_uint32), ("zeit", ctypes.c_uint32),
                ("extra", ctypes.c_size_t)]


class Inhalt(ctypes.Union):
    _fields_ = [("maus", Maus), ("taste", Taste)]


class Eingabe(ctypes.Structure):
    _fields_ = [("typ", ctypes.c_uint32), ("inhalt", Inhalt)]


def sende(code, unten):
    """Eine Taste drücken oder loslassen."""
    user = ctypes.windll.user32
    e = Eingabe(typ=1)  # 1 = Tastatur
    art = 0x0008 | (0 if unten else 0x0002)  # Scancode, loslassen
    if code in (0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E):
        art |= 0x0001  # Pfeiltasten und ihr Block
    e.inhalt.taste = Taste(0, user.MapVirtualKeyW(code, 0), art, 0, 0)
    user.SendInput(1, ctypes.byref(e), ctypes.sizeof(e))


class Pedal:
    def __init__(self, senden=sende):
        self.senden = senden
        self.unten = None  # Code der Taste, die wir gerade halten
        atexit.register(self.los)

    def los(self):
        if self.unten is not None:
            code, self.unten = self.unten, None
            self.senden(code, False)

    def takt(self, jetzt, spiel, erlaubt):
        """Bei jedem Bild aufrufen. erlaubt = Forza ist vorne und fährt."""
        staerke = spiel.bremswunsch() if erlaubt else 0
        if staerke < 0:  # Ruckeln: kurzer Stoß, dann lange Pause
            an = jetzt % RUCKELN < 0.1
        else:
            an = jetzt % TAKT < TAKT * staerke
        code = spiel.tasten.code["bremse"]
        if self.unten is not None and (not an or self.unten != code):
            self.los()
        if an and self.unten is None:
            self.unten = code
            self.senden(code, True)
        if self.unten is not None:
            spiel.pedal_zeit = jetzt


class Knueppel(ctypes.Structure):  # Zustand eines Xbox-Controllers
    _fields_ = [("nummer", ctypes.c_uint32), ("knoepfe", ctypes.c_uint16),
                ("lt", ctypes.c_uint8), ("rt", ctypes.c_uint8),
                ("lx", ctypes.c_int16), ("ly", ctypes.c_int16),
                ("rx", ctypes.c_int16), ("ry", ctypes.c_int16)]


class Haende:
    """Erkennt, ob du selbst fährst. Wenn nicht, fährt AutoDrive."""
    TASTEN = (0x57, 0x41, 0x53, 0x44, 0x25, 0x26, 0x27, 0x28, 0x20)  # WASD, Pfeile

    def __init__(self):
        self.suche = 0.0  # fehlende Controller nur selten abfragen
        self.da = []
        try:
            self.xinput = ctypes.windll.xinput1_4
        except (AttributeError, OSError):
            self.xinput = None

    def lies(self, i):
        k = Knueppel()
        return k if self.xinput.XInputGetState(i, ctypes.byref(k)) == 0 else None

    def benutzt(self, jetzt, gedrueckt, unsere):
        """unsere = Taste, die gerade die Mod selbst hält."""
        if any(c != unsere and gedrueckt(c) for c in self.TASTEN):
            return True
        if not self.xinput:
            return False
        if jetzt > self.suche:
            self.suche = jetzt + 3
            self.da = [i for i in range(4) if self.lies(i)]
        for i in self.da:
            k = self.lies(i)
            if k and (k.lt > 30 or k.rt > 30 or abs(k.lx) > 9000):
                return True
        return False
