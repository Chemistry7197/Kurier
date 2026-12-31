"""Multiplayer für Freunde: einer hostet, die anderen treten bei.

Start beim Host:  kurier_horizon.py --host --name Max
Start bei Freund: kurier_horizon.py --join 192.168.178.20 --code ABC123 --name Lea

Übertragen werden nur Spieldaten: Name, Position, Level, Verdienst, Job
und kurze Ereignisse (feste Sprüche, Geschenke, Rennen). Kein freier Text.
"""
import hmac
import json
import math
import random
import socket
import time
from collections import deque

PORT = 5608
MAX_SPIELER = 8
ARTEN = {"phrase", "geld", "sprit", "news", "rennen", "sieg",
         "panne", "helfe", "abgemacht", "seil", "schlepp_ok", "schlepp_aus",
         "konvoi", "jagd", "jagd_ja", "jagd_ende"}
EREIGNIS_DAUER = 4.0  # so lange wird wiederholt, falls ein Paket fehlt
WEG_NACH = 5.0  # Sekunden ohne Lebenszeichen
FARBEN = ["#35e0ff", "#ffb020", "#b36bff", "#4ce08a",
          "#ff6b5a", "#ffe14d", "#5a8cff", "#ff8ad8"]


def pruefen(d):
    """Daten aus dem Netz nie ungeprüft übernehmen (ValueError bei Müll)."""
    try:
        s = {"id": str(d["id"])[:12],
             "name": "".join(z for z in str(d["name"]) if z.isprintable())[:14],
             "x": float(d["x"]), "z": float(d["z"]), "kurs": float(d["kurs"]),
             "level": int(d["level"]), "geld": int(d["geld"])}
        s["titel"] = max(0, min(50, int(d.get("titel", 0))))
        s["job"] = str(d.get("job", ""))[:20]
        s["ev"] = []
        for e in list(d.get("ev", []))[:6]:
            ort = [float(e["ort"][0]), float(e["ort"][1])]
            wert = e["wert"] if type(e["wert"]) is int else str(e["wert"])[:24]
            if e["art"] in ARTEN and all(abs(w) < 1e7 for w in ort):
                s["ev"].append({"n": int(e["n"]), "art": e["art"], "wert": wert,
                                "an": str(e["an"])[:12], "ort": ort})
    except (KeyError, TypeError, IndexError, AttributeError,
            OverflowError) as fehler:
        raise ValueError(fehler)
    if not all(math.isfinite(s[k]) and abs(s[k]) < 1e7
               for k in ("x", "z", "kurs", "level", "geld")):
        raise ValueError("Zahl außerhalb")
    return s


class Netz:
    """Host oder Mitspieler im selben WLAN. Internet: siehe kurier_raum.py."""

    raum = None  # Raumcode, nur im Internet

    def __init__(self, name, code=None, host_ip=None, port=PORT):
        self.grundwerte(name)
        self.host = host_ip is None
        self.code = (code or "".join(
            random.choices("ABCDEFGHJKMNPQRSTUVWXYZ23456789", k=6))).upper()
        self.ziel = None if self.host else (socket.gethostbyname(host_ip), port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock.bind(("0.0.0.0", port if self.host else 0))
        except OSError:
            self.sock.close()
            raise
        self.sock.setblocking(False)

    def grundwerte(self, name):
        self.ich = "".join(random.choices("abcdefghjkmnpqrstuvwxyz", k=8))
        self.name = name[:14] or "Spieler"
        self.andere = {}  # id -> Daten + "zeit"
        self.adressen = {}  # nur beim Host: id -> Netzadresse
        self.start_geld = None
        self.zuletzt = 0.0
        self.nummer = 0
        self.ausgang = deque(maxlen=6)  # (Ablaufzeit, Ereignis)
        self.eingang = deque(maxlen=50)  # (Spieler, Ereignis)
        self.gesehen = {}  # Spieler-ID -> höchste Ereignisnummer

    def schliessen(self):
        self.sock.close()

    def ereignis(self, art, wert, an, ort):
        self.nummer += 1
        x, z = ort or (0.0, 0.0)
        self.ausgang.append((time.time() + EREIGNIS_DAUER, {
            "n": self.nummer, "art": art, "wert": wert, "an": an,
            "ort": [round(x, 1), round(z, 1)]}))

    def eigene(self, spiel):
        if self.start_geld is None:
            self.start_geld = spiel.verdient
        x, z = spiel.pos or (0.0, 0.0)
        return {"id": self.ich, "name": self.name, "x": x, "z": z,
                "kurs": spiel.kurs or 0.0, "level": spiel.level(),
                "geld": spiel.verdient - self.start_geld,
                "titel": getattr(spiel, "titel", 0),
                "job": spiel.auftrag["typ"] if spiel.auftrag else "",
                "ev": [e for bis, e in self.ausgang if bis > time.time()]}

    def siegel(self, daten):
        return hmac.digest(self.code.encode(), daten, "sha256")[:12]

    def senden(self, paket, adresse):
        """Mit Siegel: Fremde ohne Code können nichts einschleusen."""
        daten = json.dumps(paket, separators=(",", ":")).encode()
        try:
            self.sock.sendto(self.siegel(daten) + daten, adresse)
        except OSError:
            pass  # Netz kurz weg: nächstes Mal wieder

    def melden(self, s):
        """Geprüfte Daten eines Spielers übernehmen. False = abgelehnt."""
        voll = len(self.andere) >= MAX_SPIELER - 1
        if s["id"] == self.ich or (voll and s["id"] not in self.andere):
            return False
        s["zeit"] = time.time()
        self.andere[s["id"]] = s
        for e in s["ev"]:
            if e["n"] > self.gesehen.get(s["id"], 0):
                self.gesehen[s["id"]] = e["n"]
                if e["an"] in ("*", self.ich):
                    self.eingang.append((s, e))
        return True

    def empfangen(self):
        for _ in range(200):
            try:
                roh, adresse = self.sock.recvfrom(65535)
            except BlockingIOError:
                return
            except ConnectionError:  # Windows meldet so ein taubes Ziel
                continue
            except OSError:
                return
            siegel, roh = roh[:12], roh[12:]
            if not hmac.compare_digest(siegel, self.siegel(roh)):
                continue
            if not self.host and adresse != self.ziel:
                continue
            try:
                for d in json.loads(roh.decode())["spieler"][:MAX_SPIELER]:
                    s = pruefen(d)
                    if self.melden(s) and self.host:
                        self.adressen[s["id"]] = adresse
                    if self.host:
                        break  # jeder meldet nur sich selbst
            except (ValueError, KeyError, TypeError, RecursionError):
                continue

    def aufraeumen(self, jetzt):
        for i in [i for i, s in self.andere.items() if jetzt - s["zeit"] > WEG_NACH]:
            del self.andere[i]
            self.adressen.pop(i, None)

    def tick(self, spiel):
        """Oft aufrufen; sendet höchstens 10-mal pro Sekunde."""
        self.empfangen()
        jetzt = time.time()
        self.aufraeumen(jetzt)
        if jetzt - self.zuletzt < 0.1:
            return
        self.zuletzt = jetzt
        ich = self.eigene(spiel)
        if not self.host:
            self.senden({"spieler": [ich]}, self.ziel)
            return
        alle = {self.ich: ich, **{i: {k: v for k, v in s.items() if k != "zeit"}
                                  for i, s in self.andere.items()}}
        for nummer, adresse in self.adressen.items():
            for i, s in alle.items():  # je Spieler ein kleines Paket
                if i != nummer:
                    self.senden({"spieler": [s]}, adresse)

    def rangliste(self, spiel):
        """[(Name, Verdienst, Level, Farbe, bin_ich, ID)] nach Verdienst."""
        alle = [(s["name"], s["geld"], s["level"], self.farbe(i), False, i)
                for i, s in self.andere.items()]
        ich = self.eigene(spiel)
        alle.append((self.name, ich["geld"], ich["level"], "#ffffff", True, self.ich))
        return sorted(alle, key=lambda e: -e[1])

    def farbe(self, kennung):
        """Jeder bekommt eine eigene Farbe, bei allen dieselbe."""
        alle = sorted([*self.andere, self.ich])
        return FARBEN[alle.index(kennung) % len(FARBEN)]


def eigene_ip():
    """IP dieses PCs im Heimnetz (es wird nichts gesendet)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "unbekannt"
    finally:
        s.close()


def aus_startbefehl(argumente):
    """Liest --host / --join IP / --code / --name. Sonst None."""
    def wert(flag):
        if flag in argumente[:-1]:
            return argumente[argumente.index(flag) + 1]
        return None

    ip = wert("--join")
    if "--host" not in argumente and not ip:
        return None
    if ip and not wert("--code"):
        print("Zum Beitreten fehlt --code (den sieht der Host).")
        return None
    try:
        netz = Netz(wert("--name") or "Spieler", wert("--code"), ip)
    except OSError as fehler:
        print("Multiplayer startet nicht:", fehler)
        return None
    if netz.host:
        print(f"Du hostest. Freunde starten mit:  --join {eigene_ip()} "
              f"--code {netz.code} --name IHRNAME")
    return netz
