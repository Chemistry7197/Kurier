"""Realistische Schäden: Bremsversagen, leerer Tank, Platten, Abschleppwagen.

Die Mod weiß, was dein Auto noch könnte. Ist "Auto wirklich abbremsen" an,
tippt sie dafür deine Bremstaste an (kurier_pedal.py). Sonst prüft sie nur, ob
du dich daran hältst.
Zahlen zum Ändern stehen oben.
"""
import math
import random
import struct
import time

import kurier_pedal as pedal
import kurier_team as team

leben, km, laden = team.leben, team.handel.km, team.handel.laden
ROT, GELB = "#ff5a36", "#ffd200"
km.STANDARD.update(schaden=True, tankuhr="links", pedal=False)

# ---------- Was kaputte Teile bedeuten ----------
SCHWACH = 0.05  # unter 5 % Sprit verliert der Motor Kraft
STOTTER_TEMPO = (40, 100)  # km/h bei fast leerem Tank und bei 5 %
OEL_HEISS, OEL_TEMPO = 0.10, 80  # unter 10 % Öl: Notlauf
PLATTEN_TEMPO, FAHRWERK_TEMPO = 50, 60  # km/h
PEDAL = 0.15  # ab so viel Druck zählt Gas oder Bremse als benutzt
REAKTION = 4.0  # Sekunden Zeit nach einem neuen Schaden
TOLERANZ = 0.6  # Sekunden, kurz antippen ist erlaubt
LOHN_WEG = 0.10  # Lohnabzug je Sekunde trotz Schaden
AUFTRAG_WEG = 10  # nach so vielen Sekunden ist der Auftrag verloren
FOLGESCHADEN = 0.01  # so viel verschleißt das Auto dabei je Sekunde

# ---------- Unfälle ----------
RUNDE_MAX = 10800  # Sekunden, darüber sind die Werte von Forza Unsinn
LEICHT = 400  # kg: Zäune, Schilder und Mülltonnen machen weniger kaputt
CRASH_AB = 8.0  # m/s Tempoverlust in einer Viertelsekunde
RUECKSPULEN = 15  # so lange nimmt Rückspulen den Schaden zurück

# ---------- Abschleppwagen ----------
WAGEN_WARTEN = 15  # Sekunden im Stand
WAGEN_PREIS, WAGEN_KM = 250, 50  # Euro, Euro je Kilometer
HAKEN_TEMPO = 70  # km/h, wenn du selbst fährst; AutoDrive darf schneller
HAKEN_NAH = 80  # Meter, AutoDrive hält nicht immer genau am Punkt
SPRIT_DAZU = 0.3


class Schaden(team.Team):
    def __init__(self):
        super().__init__()
        self.haken = None  # Abschleppwagen, siehe wagen_rufen()
        self.bremse = 0.0
        self.auto_an = False  # AutoDrive, siehe kurier_chauffeur.py
        self.hand_zeit = 0.0  # wann du am Haken zuletzt selbst gefahren bist
        self.pedal_zeit = 0.0  # wann die Mod zuletzt gebremst hat
        self.im_event = False  # Rennen im Spiel: dort gilt nichts davon
        self.defekt_alt, self.schonzeit = set(), 0.0
        self.verstoss = 0.0  # Sekunden am Stück
        self.tempi = []  # [(Zeit, Tempo)] der letzten Viertelsekunde
        self.hindernis = None  # (Uhr, Masse, Zeit) der letzten Kleinigkeit
        self.vor_crash = None  # (Uhr, Auto, Teile) zum Zurückspulen

    # ---------- Was geht noch? ----------
    def defekte(self):
        """{Name: Text für das HUD}, nur was gerade wirklich gilt."""
        if (not self.opt["schaden"] or not self.auto or self.schlepp
                or self.im_event or (self.haken and self.haken["an"])):
            return {}
        d, e = {}, self.einheit
        if self.stationen and self.opt["sprit"]:
            if self.tank <= 0:
                d["motor"] = "Tank leer  ·  Motor aus, ausrollen lassen"
            elif self.tank < SCHWACH:
                d["stottern"] = ("Motor stottert  ·  höchstens "
                                 + e.tempo(self.stotter_tempo()))
        if self.werkstaetten and self.opt["verschleiss"]:
            teile = self.zustand_auto()
            if teile["Bremsen"] <= 0:
                d["bremsen"] = "Bremsen kaputt  ·  nur Handbremse"
            if teile["Öl"] <= 0:
                d["motor"] = "Motorschaden  ·  ausrollen lassen"
            elif teile["Öl"] < OEL_HEISS:
                d["oel"] = "Motor überhitzt  ·  höchstens " + e.tempo(OEL_TEMPO)
            if teile["Reifen"] <= 0:
                d["reifen"] = "Platten  ·  höchstens " + e.tempo(PLATTEN_TEMPO)
            if teile["Fahrwerk"] <= 0:
                d["fahrwerk"] = ("Fahrwerk gebrochen  ·  höchstens "
                                 + e.tempo(FAHRWERK_TEMPO))
        return d

    def stotter_tempo(self):
        """Je leerer der Tank, desto weniger Kraft."""
        von, bis = STOTTER_TEMPO
        return round((von + (bis - von) * self.tank / SCHWACH) / 5) * 5

    def tempolimit(self, d):
        grenzen = {"stottern": self.stotter_tempo(), "oel": OEL_TEMPO,
                   "reifen": PLATTEN_TEMPO, "fahrwerk": FAHRWERK_TEMPO}
        return min((g for name, g in grenzen.items() if name in d), default=None)

    def liegt(self):
        """Mit diesem Auto geht gar nichts mehr."""
        return "motor" in self.defekte()

    # ---------- Telemetrie ----------
    def paket(self, daten):
        if len(daten) == 324:
            self.bremse = daten[316] / 255
            # Platz im Rennen, oder die Rundenuhr läuft (Zeitrennen, Rivalen)
            runde = struct.unpack_from("<f", daten, 304)[0]
            self.im_event = daten[314] > 0 or 0 < runde < RUNDE_MAX
            weg_tempo, masse = struct.unpack_from("<2f", daten, 236)
            if masse > 0 and weg_tempo > 0:
                self.hindernis = (daten[4:8], masse, time.time())
        alt, uhr, auto = self.pos, self.fahrt_uhr, self.auto
        schutz = self.extras.get("schutz", 0)
        vorher = dict(self.zustand_auto()) if auto else {}
        tank = self.tank
        a, hart = self.auftrag, self.auftrag["hart"] if self.auftrag else 0
        super().paket(daten)
        if a and self.fuss_drauf():
            a["hart"] = hart  # für unser Bremsen kann der Fahrer nichts
        if self.im_event and auto and self.auto == auto:
            # Rennen in Forza kosten weder Sprit noch Verschleiß
            self.tank = max(self.tank, tank)
            self.autos[str(auto)] = vorher
        if uhr is None or self.fahrt_uhr is None or not alt or self.auto != auto:
            self.tempi, self.verstoss = [], 0.0
            return
        dt, sprung = (self.fahrt_uhr - uhr) / 1000, math.dist(alt, self.pos)
        if not 0 < dt <= 0.5 or sprung > 12 + 0.5 * self.tempo:
            self.tempi, self.verstoss = [], 0.0
            if sprung > 12:
                self.zurueckgespult(sprung)
            return
        if self.opt["schaden"] and self.auto and not self.im_event:
            self.unfall(vorher, self.extras.get("schutz", 0) < schutz)
        self.pruefen(dt)
        if self.haken:
            self.wagen_tick(dt)

    # ---------- Unfälle ----------
    def unfall(self, vorher, geschuetzt):
        """Je härter der Aufprall, desto mehr geht kaputt."""
        jetzt = self.fahrt_uhr
        self.tempi = [(t, v) for t, v in self.tempi if jetzt - t <= 250]
        self.tempi.append((jetzt, self.tempo))
        verlust = max(v for _, v in self.tempi) - self.tempo
        if verlust <= CRASH_AB:
            return
        self.tempi = [(jetzt, self.tempo)]
        if (geschuetzt or not self.werkstaetten or not self.opt["verschleiss"]
                or (self.haken and self.haken["an"])):
            return
        if not self.vor_crash or time.time() - self.vor_crash[0] > RUECKSPULEN:
            self.vor_crash = (time.time(), self.auto, vorher)
        wucht = min(1.0, (verlust - CRASH_AB) / 30)  # 1 = mit 140 km/h vor die Wand
        h = self.hindernis
        if h and time.time() - h[2] < 0.5 and h[1] < LEICHT:
            wucht *= h[1] / LEICHT
        teile, kaputt = self.zustand_auto(), []
        schaden = {"Fahrwerk": 0.06 + 0.5 * wucht}
        for teil, chance in (("Reifen", 0.5), ("Bremsen", 0.35), ("Öl", 0.35)):
            if random.random() < chance * (0.3 + wucht):
                schaden[teil] = random.uniform(0.1, 0.3) + 0.8 * wucht
        for teil, minus in schaden.items():
            ganz = teile[teil] > 0
            teile[teil] = max(0.0, teile[teil] - minus)
            if ganz and teile[teil] <= 0:
                kaputt.append(teil)
        if kaputt:
            self.funke("Bordcomputer", "Unfall! Kaputt: " + ", ".join(kaputt), ROT)
        elif wucht > 0.3:
            self.funke("Bordcomputer", "Schwerer Unfall. Schau in die Werkstatt!",
                       GELB)

    def zurueckgespult(self, sprung):
        """Rückspulen im Spiel macht auch den Unfallschaden rückgängig."""
        v, self.vor_crash = self.vor_crash, None
        if (v and sprung < 200 and v[1] == self.auto
                and time.time() - v[0] <= RUECKSPULEN):
            self.autos[str(self.auto)] = dict(v[2])
            self.meldung = "Zurückgespult, der Schaden ist weg"

    # ---------- Wirklich abbremsen ----------
    def fuss_drauf(self):
        return time.time() - self.pedal_zeit < 0.4

    def selbst(self):
        """Fährst du selbst? Sonst hat AutoDrive das Steuer."""
        return time.time() - self.hand_zeit < 1.5

    def bremswunsch(self):
        """0 = nichts, bis 1 = voll bremsen, -1 = der Motor ruckelt."""
        if (not self.opt["pedal"] or not self.opt["schaden"] or self.im_event
                or self.tempo < pedal.STEHT or self.gang == 0):
            return 0
        gas = self.gas / 255 > PEDAL
        if self.haken:
            # bei AutoDrive nie bremsen, das würde es abschalten
            limit, d = (HAKEN_TEMPO if self.haken["an"] and self.selbst()
                        else None), {}
        else:
            d = self.defekte()
            limit = self.tempolimit(d)
        if self.schonzeit and d:
            return 0  # erst die Warnung, dann die Wirkung
        if "motor" in d:
            return 1 if gas or self.auto_an else 0  # sonst rollt es von selbst aus
        zuviel = self.tempo * 3.6 - limit if limit else 0
        if zuviel > 2:
            return min(1, 0.4 + zuviel / 20)
        return -1 if "stottern" in d and gas else 0

    # ---------- Hältst du dich daran? ----------
    def regelbruch(self, d):
        """Text, wenn du etwas benutzt, das kaputt ist."""
        # bremst die Mod wirklich, braucht es für Tempo und Motor keine Strafe
        gas = self.gas / 255 > PEDAL and not self.opt["pedal"]
        if "motor" in d and gas:
            return "Der Motor ist aus. Geh vom Gas!"
        if ("bremsen" in d and self.bremse > PEDAL and self.tempo > 3
                and not self.fuss_drauf() and self.gang != 0):  # Gang 0 = rückwärts
            return "Bremsen kaputt! Nimm die Handbremse"
        limit = self.tempolimit(d)
        if limit and gas and self.tempo * 3.6 > limit + 5:
            return f"Mehr als {self.einheit.tempo(limit)} schafft das Auto nicht"
        return ""

    def pruefen(self, dt):
        d = self.defekte()
        neu = set(d) - self.defekt_alt
        self.defekt_alt = set(d)
        if neu:
            self.schonzeit = REAKTION
            name = next(n for n in d if n in neu)
            self.funke("Bordcomputer", d[name].replace("  ·  ", ": "), ROT)
        self.schonzeit = max(0.0, self.schonzeit - dt)
        text = self.regelbruch(d) if d and not self.schonzeit else ""
        if not text:
            self.verstoss = max(0.0, self.verstoss - dt)
            return
        self.verstoss = min(TOLERANZ + 1, self.verstoss + dt)
        if self.verstoss < TOLERANZ:
            return
        self.meldung = text
        teile = self.zustand_auto()
        for teil in ("Öl", "Fahrwerk"):
            teile[teil] = max(0.0, teile[teil] - FOLGESCHADEN * dt)
        a = self.auftrag
        if a:
            a["trotz"] = a.get("trotz", 0.0) + dt
            if a["trotz"] >= AUFTRAG_WEG:
                self.abbrechen("Auto kaputt gefahren, Auftrag verloren")
                self.schonzeit = REAKTION

    def faktor(self, auftrag, ziel):
        return super().faktor(auftrag, ziel) * max(
            0.0, 1 - LOHN_WEG * auftrag.get("trotz", 0))

    def annehmen(self):
        if self.haken:
            self.meldung = "Erst zur Werkstatt"
        elif self.liegt():
            self.meldung = "Mit diesem Auto geht nichts mehr. Ruf Hilfe!"
        else:
            super().annehmen()

    # ---------- Abschleppwagen ----------
    def wagen_ziel(self):
        return self.werkstatt_nah() or self.station_nah()

    def wagen_preis(self):
        ziel = self.wagen_ziel()
        weg = math.dist(ziel, self.pos) / 1000 if ziel and self.pos else 0
        return round(WAGEN_PREIS + WAGEN_KM * weg)

    def braucht_hilfe(self):
        return super().braucht_hilfe() or bool(self.defekte())

    def wagen_rufen(self):
        """Lässt dich zur nächsten Werkstatt bringen. Nochmal = abbestellen."""
        if self.haken:
            self.haken = None
            self.navi_beenden()
            self.meldung = "Abschleppwagen abbestellt"
        elif self.fahndung:
            self.meldung = "Nicht, solange du verfolgt wirst!"
        elif self.schlepp or self.jagd:
            self.meldung = "Das geht gerade nicht"
        elif not self.pos or not self.wagen_ziel():
            self.meldung = "Es sind noch keine Mechaniker gesetzt"
        else:
            self.helfer, self.ruf_ende = None, 0.0
            self.haken = {"rest": float(WAGEN_WARTEN), "an": False,
                          "ziel": tuple(self.wagen_ziel()),
                          "preis": self.wagen_preis()}
            self.funke(leben.HELFER, "Der Abschleppwagen ist unterwegs. Halt an!",
                       "#ffc24a")

    def wagen_tick(self, dt):
        h = self.haken
        if not h["an"]:
            if self.tempo < 1.5:
                h["rest"] -= dt
            if h["rest"] <= 0:
                h["an"] = True
                self.navi_starten("Werkstatt", h["ziel"])
                self.funke(leben.HELFER, "Du hängst dran! Setz auf der Karte den "
                           "Wegpunkt und starte AutoDrive.", "#ffc24a")
            return
        weg = math.dist(h["ziel"], self.pos)
        if weg < HAKEN_NAH and self.tempo < 1.5:
            self.abgeladen()
        elif weg < 40 and self.selbst():
            self.meldung = "Du bist da. Halt an!"
        elif not self.navi and weg > 60:
            self.navi_starten("Werkstatt", h["ziel"])
        elif self.selbst() and self.tempo * 3.6 > HAKEN_TEMPO + 5:
            self.meldung = ("Am Haken höchstens "
                            + self.einheit.tempo(HAKEN_TEMPO))
            if self.opt["pedal"]:
                return  # die Mod bremst selbst herunter, das Seil hält
            h["schnell"] = h.get("schnell", 0.0) + dt
            if h["schnell"] > 6:
                self.haken = None
                self.navi_beenden()
                self.meldung = "Zu schnell! Das Seil ist gerissen"

    def abgeladen(self):
        """Angekommen: alles reparieren, scheitert nie am Geld."""
        h, self.haken, self.navi = self.haken, None, None
        teile = self.zustand_auto()
        kosten = h["preis"] + sum(map(self.kosten_teil, leben.TEILE))
        reicht = self.konto >= kosten
        zahlt = min(self.konto, kosten)
        self.konto -= zahlt
        for teil in teile:
            teile[teil] = 1.0 if reicht else max(teile[teil], 0.5)
        self.tank = max(self.tank, SPRIT_DAZU)
        self.vor_crash = None
        self.funke("Mechaniker", "Fertig, läuft wie neu!" if reicht else
                   "Für das Geld ging nur das Nötigste.", "#6fe39a")
        self.neues.append(f"Abgeschleppt und repariert: {zahlt} €")
        self.alles_sichern()

    def hinweise(self):
        liste, h = super().hinweise(), self.haken
        if h and h["an"]:
            weg = self.einheit.strecke(round(math.dist(h["ziel"], self.pos), -1))
            if self.tempo < 1.5:  # Schritt für Schritt, steht von oben nach unten
                return liste + [
                    ("2.  C, dann 2 (Controller: Steuerkreuz unten, links) = "
                     "AutoDrive", "#ffc24a"),
                    (f"1.  Karte: Wegpunkt auf die Werkstatt in "
                     f"{self.lage(h['ziel'])}, {weg}", "#ffc24a")]
            wer = (f"höchstens {self.einheit.tempo(HAKEN_TEMPO)}"
                   if self.selbst() else "AutoDrive fährt")
            return [(f"Am Haken  ·  Werkstatt {weg}  ·  {wer}",
                     "#ffc24a")] + liste
        if h:
            wann = (f"kommt in {math.ceil(h['rest'])} s" if self.tempo < 1.5
                    else "wartet, halt an")
            liste.insert(0, (f"Abschleppwagen {wann}", "#ffc24a"))
        return [(text, ROT) for text in self.defekte().values()] + liste
