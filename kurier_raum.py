"""Räume über das Internet, ohne dass Freunde deine IP sehen.

Alle PCs verbinden sich nur mit einem Vermittler (MQTT über TLS). Die Daten
sind mit dem Raumcode verschlüsselt, der Vermittler kann sie nicht lesen.

Der voreingestellte Testserver ist kostenlos, aber ohne Garantie. Für eine
Veröffentlichung einen eigenen Server in kurier_server.json eintragen:
{"host": "...", "port": 8883, "name": "...", "passwort": "..."}
"""
import hashlib
import hmac
import json
import os
import random
import socket
import ssl
import struct
import threading
import time
from collections import deque

import kurier_mp
import kurier_pro as pro

SERVER = {"host": "test.mosquitto.org", "port": 8886}
SERVERDATEI = pro.KALIB.with_name("kurier_server.json")
ZEICHEN = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LAENGE = 12


# ---------- Raumcode und Verschlüsselung ----------
def neuer_code():
    zufall = random.SystemRandom()
    return schoen("".join(zufall.choices(ZEICHEN, k=CODE_LAENGE)))


def schoen(code):
    return "-".join(code[i:i + 4] for i in range(0, len(code), 4))


def code_pruefen(text):
    """Nimmt auch Kleinbuchstaben, Leerzeichen und fehlende Striche."""
    code = "".join(z for z in str(text).upper() if z.isalnum())
    if len(code) != CODE_LAENGE or any(z not in ZEICHEN for z in code):
        raise ValueError("Der Raumcode hat 12 Zeichen, z. B. AB2C-D3EF-GH4J")
    return schoen(code)


class Tresor:
    """Verschlüsseln und versiegeln mit Schlüsseln aus dem Raumcode."""

    def __init__(self, code):
        roh = hashlib.pbkdf2_hmac("sha256", code.encode(), b"kurier-raum-1",
                                  200_000, 88)
        self.k_text, self.k_siegel, raum = roh[:32], roh[32:64], roh[64:]
        self.thema = "kurierhorizon/" + raum.hex()

    def strom(self, nonce, laenge):
        teile = (hmac.digest(self.k_text, nonce + struct.pack("!I", i), "sha256")
                 for i in range(laenge // 32 + 1))
        return b"".join(teile)[:laenge]

    def zu(self, daten):
        nonce = os.urandom(16)
        text = bytes(a ^ b for a, b in zip(daten, self.strom(nonce, len(daten))))
        return nonce + text + hmac.digest(self.k_siegel, nonce + text,
                                          "sha256")[:16]

    def auf(self, paket):
        """Klartext oder None, wenn das Paket nicht aus dem Raum stammt."""
        if not 32 < len(paket) < 20000:
            return None
        nonce, text, siegel = paket[:16], paket[16:-16], paket[-16:]
        if not hmac.compare_digest(siegel, hmac.digest(
                self.k_siegel, nonce + text, "sha256")[:16]):
            return None
        return bytes(a ^ b for a, b in zip(text, self.strom(nonce, len(text))))


# ---------- Verbindung zum Vermittler (MQTT 3.1.1) ----------
def feld(text):
    roh = text.encode()
    return struct.pack("!H", len(roh)) + roh


def rahmen(art, inhalt):
    laenge, kopf = len(inhalt), bytes([art])
    while True:
        laenge, teil = laenge >> 7, laenge & 127
        kopf += bytes([teil | (128 if laenge else 0)])
        if not laenge:
            return kopf + inhalt


def zerlegen(puffer):
    """(Art, Inhalt, Rest) oder None, wenn noch etwas fehlt."""
    laenge = 0
    for i in range(1, 5):
        if i >= len(puffer):
            return None
        laenge |= (puffer[i] & 127) << 7 * (i - 1)
        if puffer[i] < 128:
            if laenge > 100000:
                raise ConnectionError("Paket zu groß")
            ende = i + 1 + laenge
            return ((puffer[0], puffer[i + 1:ende], puffer[ende:])
                    if len(puffer) >= ende else None)
    raise ConnectionError("Kaputtes Paket")


class Leitung(threading.Thread):
    """Läuft nebenher, damit das HUD nie auf das Internet wartet."""

    def __init__(self, thema, server):
        super().__init__(daemon=True)
        self.thema, self.server = thema, server
        self.raus = deque(maxlen=3)  # Veraltetes fällt einfach weg
        self.rein = deque(maxlen=300)
        self.bereit, self.ende, self.fehler = False, False, ""

    def run(self):
        warten = 1
        while not self.ende:
            try:
                self.verbunden()
            except (OSError, ValueError, IndexError) as fehler:
                self.fehler = str(fehler)[:80]
            if self.bereit:
                warten = 1
            self.bereit = False
            bis = time.time() + warten + random.random()
            while time.time() < bis and not self.ende:
                time.sleep(0.05)
            warten = min(20, warten * 2)

    def anschliessen(self):
        s = self.server
        sock = socket.create_connection((s["host"], int(s["port"])), 8)
        if s.get("tls", True):
            try:
                sock = ssl.create_default_context().wrap_socket(
                    sock, server_hostname=s["host"])
            except OSError:
                sock.close()
                raise
        return sock

    def verbunden(self):
        s, sock = self.server, self.anschliessen()
        try:
            flaggen, anmeldung = 2, feld("kh" + os.urandom(9).hex())
            if s.get("name"):
                flaggen |= 0xC0
                anmeldung += feld(s["name"]) + feld(s.get("passwort", ""))
            sock.sendall(rahmen(0x10, feld("MQTT") + bytes([4, flaggen, 0, 30])
                                + anmeldung))
            puffer, gehoert, ping = b"", time.time(), time.time()
            sock.settimeout(0.05)
            while not self.ende:
                while self.bereit and self.raus:
                    sock.settimeout(8)
                    sock.sendall(rahmen(0x30, feld(self.thema)
                                        + self.raus.popleft()))
                    sock.settimeout(0.05)
                if time.time() - ping > 12:
                    ping = time.time()
                    sock.sendall(b"\xc0\x00")
                try:
                    neu = sock.recv(65536)
                    if not neu:
                        raise ConnectionError("Vermittler hat aufgelegt")
                    puffer, gehoert = puffer + neu, time.time()
                except (TimeoutError, ssl.SSLWantReadError):
                    if time.time() - gehoert > 40:
                        raise ConnectionError("Vermittler antwortet nicht")
                while stueck := zerlegen(puffer):
                    art, inhalt, puffer = stueck
                    self.verarbeite(sock, art >> 4, inhalt)
            if self.bereit:
                sock.sendall(b"\xe0\x00")
        finally:
            sock.close()

    def verarbeite(self, sock, art, inhalt):
        if art == 2:  # angemeldet
            if inhalt[1]:
                raise ConnectionError(f"Vermittler lehnt ab ({inhalt[1]})")
            sock.sendall(rahmen(0x82, b"\x00\x01" + feld(self.thema) + b"\x00"))
        elif art == 9:  # Raum betreten
            if inhalt[2] > 2:
                raise ConnectionError("Raum abgelehnt")
            self.bereit, self.fehler = True, ""
        elif art == 3:
            laenge = struct.unpack_from("!H", inhalt)[0]
            self.rein.append(inhalt[2 + laenge:])


# ---------- Der Raum, benutzbar wie das WLAN-Netz ----------
class RaumNetz(kurier_mp.Netz):
    def __init__(self, name, code=None):
        self.grundwerte(name)
        self.host = code is None
        self.raum = code_pruefen(code) if code else neuer_code()
        self.tresor = Tresor(self.raum)
        eigener = pro.lies(SERVERDATEI, None)
        self.leitung = Leitung(self.tresor.thema,
                               eigener if isinstance(eigener, dict) else SERVER)
        self.leitung.start()

    def schliessen(self):
        self.leitung.ende = True

    def zustand(self):
        if self.andere:
            return "Verbunden"
        if self.leitung.bereit:
            return ("Raum offen, warte auf Freunde" if self.host
                    else "Im Raum, noch niemand da")
        if self.leitung.fehler:
            return "Keine Verbindung, neuer Versuch läuft …"
        return "Verbinde …"

    def tick(self, spiel):
        while self.leitung.rein:
            daten = self.tresor.auf(self.leitung.rein.popleft())
            try:
                if daten:
                    self.melden(kurier_mp.pruefen(json.loads(daten)))
            except (ValueError, TypeError, RecursionError):
                continue
        jetzt = time.time()
        self.aufraeumen(jetzt)
        # sparsam senden, der Vermittler ist ein Gemeinschaftsserver
        if (self.leitung.bereit
                and jetzt - self.zuletzt >= (0.4 if self.andere else 1.0)):
            self.zuletzt = jetzt
            daten = json.dumps(self.eigene(spiel), separators=(",", ":"))
            self.leitung.raus.append(self.tresor.zu(daten.encode()))
