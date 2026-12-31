"""Fahren: Polizei, Fahrstil, Taxi, Zufallsereignisse und Auto-Sammlung.

Alles wird nur aus der Telemetrie berechnet. Zahlen zum Ändern stehen oben.
"""
import json
import math
import random
import struct
import time

import kurier_laden as laden
import kurier_pfade

leben, km, glas, pro = laden.leben, laden.km, laden.glas, laden.pro
DATEI = pro.KALIB.with_name("kurier_fahrt.json")
ROT, GELB, GRUEN = "#ff5a36", "#ffd200", "#6fe39a"

km.STANDARD.update({"polizei": True, "ereignisse": True, "fahrstil": True})

# ---------- Neue Jobs (Farbe, Lohn, Zeit, Stationen, Text) ----------
pro.JOBS.update({
    "Geldtransport": ("#8bd450", 2.0, 1.1, 1, "Räuber wissen Bescheid. Gib Gas!"),
    "Bergpost": ("#7fb685", 1.6, 1.2, 1, "Nur Allrad kommt da sicher hoch."),
    "Driftshow": ("#ff6fae", 1.7, 1.3, 1, "Heckantrieb! Die Fans wollen Drifts."),
    "Klassikfahrt": ("#d9b27c", 1.6, 1.5, 1, "Ein altes Auto fährt man sanft."),
    "VIP-Shuttle": ("#e8d9a0", 1.8, 0.95, 2, "Der Star will ein schnelles Auto.")})
GELD_AB_LEVEL = 8
KLASSIKER = 1985  # bis zu diesem Baujahr ist ein Auto ein Klassiker
# Spezialjobs: Job -> (Bedingung als Text, Prüfung)
SPEZIAL = {"Bergpost": ("Allradantrieb", lambda s: s.antrieb == 2),
           "Driftshow": ("Heckantrieb", lambda s: s.antrieb == 1),
           "Klassikfahrt": (f"Baujahr bis {KLASSIKER}",
                            lambda s: 0 < s.baujahr() <= KLASSIKER),
           "VIP-Shuttle": ("ab PI 800", lambda s: s.pi >= 800)}
ANTRIEB = ["Frontantrieb", "Heckantrieb", "Allrad"]
leben.GESPRAECHE.update({
    "VIP-Shuttle": ("Star", ["Haben Sie mich schon im Radio gehört?",
                             "Bitte keine Fotos.", "Geht das auch schneller?",
                             "Mein letzter Fahrer war langweilig."]),
    "Driftshow": ("Fans", ["Quer! Quer! Quer!", "Wir filmen alles mit!",
                           "Mehr Rauch, bitte!", "Das wird ein Hit im Netz."]),
    "Bergpost": ("Zentrale", ["Die Hütte wartet auf Post.",
                              "Oben soll es glatt sein.",
                              "Die Aussicht lohnt sich."]),
    "Klassikfahrt": ("Besitzer", ["Hören Sie diesen Klang?",
                                  "So baut man heute nicht mehr.",
                                  "Schön langsam, dann hält er ewig."]),
    "Geldtransport": ("Bank", ["Halten Sie auf keinen Fall an.",
                               "Der Tresor geht nur bei uns auf.",
                               "Wir verfolgen Sie auf der Karte."])})
leben.LADEN.update({"VIP-Shuttle": ("Der Star steigt ein", "Der Star steigt aus"),
                    "Geldtransport": ("Übergabe", "Geld kommt in den Tresor")})

# ---------- Polizei ----------
ABSTAND_START, ABSTAND_FREI = 350, 700  # Meter
ZU_SCHNELL = 30  # km/h über dem Limit, ab da kommt die Polizei
BREMSZEIT = 8  # Sekunden zum Abbremsen, bevor zu schnelles Fahren auffällt
RUHIG, WILD = 100, 150  # km/h: unauffällig / fällt sofort auf
STRAFE = 500  # Euro je Stufe
MAX_STUFE = 5


def polizei_tempo(stufe, soll=22.0):
    """Tempo der Verfolger in m/s, gegen schwache Autos fahren sie langsamer."""
    return (90 + 12 * stufe) / 3.6 * min(1.0, soll / 22)


# ---------- Fahrstil ----------
SANFT = {"Torte", "Krankentransport", "Überführung", "Abschleppdienst",
         "Klassikfahrt"}
NOTEN = [("S", 500, 0.15), ("A", 280, 0.08), ("B", 100, 0.03), ("C", 0, 0.0)]
DRIFT_AB, DRIFT_TEMPO = 14, 8.0  # Grad, m/s
SCHWUNG_AB = 12.5  # m/s², nur bei Torten und Ähnlichem ist das zu wild

# ---------- Taxi: Wunsch -> (Text im HUD, Begrüßung) ----------
WUENSCHE = {
    "sanft": ("will es sanft", "Bitte ruhig fahren, mir wird schnell schlecht."),
    "schnell": ("hat es eilig", "Mein Zug fährt gleich! Schnell!"),
    "drift": ("will Drifts", "Zeig mal, was die Karre kann. Quer, bitte!"),
    "luft": ("will Sprünge", "Kennst du Abkürzungen? Mit Sprung?"),
    "angst": ("mag kein Tempo", "Unter 110, sonst steige ich aus.")}
# Fahrgast -> was zu ihm passt
GAESTE = {
    "Yumi": ("drift", "luft"), "Kazu": ("drift", "luft", "schnell"),
    "Leo": ("drift", "schnell"), "Jin": ("schnell", "drift"),
    "Mia": ("luft", "schnell"), "Toshi": ("angst", "schnell"),
    "Emma": ("sanft", "angst"), "Nana": ("sanft", "luft"),
    "Sakura": ("sanft", "angst"), "Herr Ota": ("schnell", "angst"),
    "Frau Ishii": ("schnell", "sanft"), "Professor Abe": ("angst", "sanft")}
# Diese Fahrgäste siezen dich
SIEZT = {"Herr Ota", "Frau Ishii", "Professor Abe"}
WUENSCHE_SIE = {
    "sanft": "Bitte fahren Sie ruhig, mir wird schnell schlecht.",
    "schnell": "Mein Zug fährt gleich. Beeilen Sie sich bitte!",
    "angst": "Unter 110 bitte, sonst steige ich aus."}
PLAUDERN = ["Schönes Auto! Ist das deins?", "Mach mal die Musik lauter!",
            "Fährst du schon lange Taxi?", "Ich bin ja so aufgeregt.",
            "Mir wird beim Lesen immer schlecht.", "Kennst du den Weg wirklich?"]
PLAUDERN_SIE = ["Schönes Auto! Gehört das Ihnen?", "Früher war hier alles Wald.",
                "Fahren Sie schon lange Taxi?",
                "Könnten Sie das Radio etwas leiser machen?",
                "Mein Enkel fährt auch so ein Auto."]
PLAUDERN_NACHTS = ["Ganz schön dunkel hier draußen.",
                   "Die Lichter sehen toll aus.", "Endlich nach Hause …"]

# ---------- Zufallsereignisse ----------
EREIGNIS_PAUSE = (300, 600)  # Sekunden reine Fahrzeit dazwischen
HOCH_DAUER, BILLIG_DAUER = 600, 600
EIL_ZEIT, FUND_ZEIT = 60, 300

# ---------- Auto-Sammlung: Kilometer je Stufe ----------
AUTO_STUFEN = [10, 40, 100, 250, 500]


try:  # Nummer -> Name, Quelle steht in LIZENZEN.txt
    AUTONAMEN = json.loads((kurier_pfade.PROGRAMM / "autos.json").read_text("utf-8"))
except (OSError, ValueError):
    AUTONAMEN = {}


class Fahrt(laden.Laden):
    def __init__(self):
        super().__init__()
        s = pro.lies(DATEI, {})
        self.sammlung = s.get("sammlung", {})  # Auto-Nummer -> Daten
        self.stilrekord = s.get("stilrekord", 0)
        self.zuletzt = s.get("zuletzt", "")  # Nummer deines letzten Autos
        self.fahndung = None  # siehe verfolgen()
        self.polizei_frei = 0.0  # so lange bleibt es nach einer Strafe ruhig
        self.trick = None  # (Text, Punkte, Zeit) für die Anzeige
        self.drift = None  # {"punkte", "pause"}
        self.luft, self.federn = 0.0, False
        self.taxi = None  # laufende Taxischicht
        self.taxi_uhr = 0.0
        self.letzte_gaeste = []
        self.antrieb, self.zylinder = 0, 0
        self.sprint = None  # {"seit": Uhr beim Losfahren, "spitze", "fertig"}
        self.ereignis = None  # Angebot oder Fund, siehe ereignis_neu()
        self.ereignis_in = random.uniform(*EREIGNIS_PAUSE) / 2
        self.hoch = None  # (Gebiet, Ende): doppelter Lohn
        self.billig = 0.0  # so lange kostet Sprit die Hälfte
        self.fahrt_uhr = None

    def alles_sichern(self):
        super().alles_sichern()
        pro.schreibe(DATEI, {"sammlung": self.sammlung,
                             "stilrekord": self.stilrekord,
                             "zuletzt": self.zuletzt})

    # ---------- Telemetrie ----------
    def paket(self, daten):
        alt, auto = self.pos, self.auto
        super().paket(daten)
        p = pro.basis.lies_paket(daten)
        if not p or not p["an"]:
            self.fahrt_uhr = None
            return
        dt = 0.0 if self.fahrt_uhr is None else (p["zeit"] - self.fahrt_uhr) / 1000
        self.fahrt_uhr = p["zeit"]
        self.antrieb, self.zylinder = struct.unpack_from("<2i", daten, 224)
        if not 0 < dt <= 0.5 or not alt or self.auto != auto:
            self.drift, self.luft, self.sprint = None, 0.0, None
            return
        weg = math.dist(alt, self.pos)
        if weg > 200:
            self.schnellreise()
        if weg > 12 + 0.5 * self.tempo:  # Rückspulen oder Zurücksetzen
            self.drift, self.luft, self.sprint = None, 0.0, None
            return
        self.auto_zaehlen(weg)
        self.messen(daten, p)
        self.fahrstil(daten, dt, weg)
        self.gast_fahren(dt)
        self.polizei(dt)
        self.ereignis_fahren(dt)

    def schnellreise(self):
        """Wer sich wegteleportiert, entkommt, verliert aber die Ware."""
        if self.fahndung:
            self.fahndung = None
            self.beschlagnahmen("Bei der Flucht verloren")

    def beschlagnahmen(self, grund):
        """Platz für die Schwarzmarktware, siehe kurier_handel.py."""

    # ---------- Auto-Sammlung ----------
    def auto_daten(self, nummer=None):
        return self.sammlung.get(str(nummer or self.auto))

    def auto_zaehlen(self, weg):
        if not self.auto:
            return
        a = self.sammlung.setdefault(str(self.auto), {
            "meter": 0.0, "fahrten": 0, "pi": 0, "antrieb": 0, "zylinder": 0,
            "name": ""})
        vorher = self.auto_stufe(a)
        self.zuletzt = str(self.auto)
        if a["pi"] != self.pi:  # umgebaut, also neu messen
            a["werte"] = {}
        a["meter"] += weg
        a["pi"], a["antrieb"], a["zylinder"] = self.pi, self.antrieb, self.zylinder
        if self.auto_stufe(a) > vorher:
            self.neues.append(f"{self.auto_name()}: Auto-Stufe {vorher + 1}")

    def messen(self, daten, p):
        """Bestwerte deines Autos: Leistung, Drehmoment, Ladedruck, Tempo."""
        werte = self.auto_daten().setdefault("werte", {})
        watt, nm = struct.unpack_from("<2f", daten, 260)
        druck = struct.unpack_from("<f", daten, 284)[0] * 0.0689476  # psi in bar
        kmh = p["tempo"] * 3.6
        for name, wert, hoechstens in (("watt", watt, 5e6), ("nm", nm, 1e4),
                                       ("bar", druck, 10), ("kmh", kmh, 700)):
            if werte.get(name, 0) < wert < hoechstens:
                werte[name] = round(wert, 2)
        s = self.sprint
        if kmh < 1:
            self.sprint = {"seit": p["zeit"], "spitze": 0.0, "fertig": set()}
        elif s:
            s["spitze"] = max(s["spitze"], kmh)
            if kmh < s["spitze"] - 10:  # gebremst, der Versuch zählt nicht
                self.sprint = None
                return
            for name, ziel in (("t100", 100), ("t60", 96.56)):
                if kmh >= ziel and name not in s["fertig"]:
                    s["fertig"].add(name)
                    zeit = (p["zeit"] - s["seit"]) / 1000
                    if 1 < zeit < min(60, werte.get(name, 60)):
                        werte[name] = round(zeit, 1)

    @staticmethod
    def auto_original(nummer):
        """(Baujahr oder 0, Name ohne Jahr) aus der Autoliste."""
        voll = AUTONAMEN.get(str(nummer), "")
        jahr, _, name = voll.partition(" ")
        return (int(jahr), name) if jahr.isdecimal() and name else (0, voll)

    def baujahr(self):
        return self.auto_original(self.auto)[0]

    @staticmethod
    def auto_stufe(a):
        return sum(a["meter"] >= km * 1000 for km in AUTO_STUFEN) if a else 0

    def auto_name(self, nummer=None):
        nummer = str(nummer or self.auto)
        a = self.sammlung.get(nummer)
        if a and a["name"]:
            return a["name"]
        return AUTONAMEN.get(nummer, f"Auto {nummer}")

    def auto_benennen(self, nummer, name):
        if str(nummer) in self.sammlung:
            self.sammlung[str(nummer)]["name"] = name[:18]

    def auto_passt(self, typ):
        return SPEZIAL[typ][1](self)

    def jobtypen(self):
        weg = {t for t in SPEZIAL if not self.auto_passt(t)}
        if self.level() < GELD_AB_LEVEL or not self.opt["polizei"]:
            weg.add("Geldtransport")
        return [t for t in super().jobtypen() if t not in weg]

    # ---------- Fahrstil ----------
    def tricksen(self, text, punkte):
        """Punkte für einen Drift oder Sprung gutschreiben und anzeigen."""
        a = self.auftrag
        if not a or "stil" not in a or a["typ"] in SANFT:
            return
        a["stil"] += punkte
        self.trick = (text, round(punkte), time.time())

    def wild_gefahren(self, p):
        a = self.auftrag
        wunsch = a["gast"]["wunsch"] if a.get("gast") else ""
        if a["typ"] == "Driftshow" or wunsch == "drift":
            return False  # hier ist Rutschen erwünscht
        empfindlich = a["typ"] in SANFT or wunsch == "sanft"
        return super().wild_gefahren(p) or (
            empfindlich and math.hypot(p["ax"], p["az"]) > SCHWUNG_AB)

    def fahrstil(self, daten, dt, weg):
        a = self.auftrag
        quer, _, vor = struct.unpack_from("<3f", daten, 32)
        winkel = abs(math.degrees(math.atan2(quer, vor)))
        # ---- Drift
        if self.tempo > DRIFT_TEMPO and DRIFT_AB < winkel < 100:
            self.drift = self.drift or {"punkte": 0.0, "pause": 0.0}
            self.drift["pause"] = 0.0
            self.drift["punkte"] += self.tempo * min(winkel, 60) / 10 * dt
        elif self.drift:
            self.drift["pause"] += dt
            if self.drift["pause"] > 0.5:
                punkte, self.drift = self.drift["punkte"], None
                if punkte >= 15:
                    if a:
                        a["driftp"] = a.get("driftp", 0) + punkte
                    self.gast_freuen("drift", punkte / 5)
                    self.tricksen("Drift", punkte)
        # ---- Sprung: alle vier Räder hängen voll ausgefedert
        hoechste = max(struct.unpack_from("<4f", daten, 68))
        self.federn = self.federn or hoechste > 0.1
        if self.federn and hoechste < 0.02 and self.tempo > 8:
            self.luft += dt
        else:
            if self.luft > 0.35:
                self.gast_freuen("luft", 30 + self.luft * 20)
                self.tricksen("Sprung", 120 * self.luft)
            self.luft = 0.0
        # ---- Strecke
        if not a or "stil" not in a:
            return
        a["gefahren"] += weg
        if a["crashs"] > a["stil_crashs"]:
            a["stil"] *= 0.6
        a["stil_crashs"] = a["crashs"]
        if a["typ"] in SANFT:
            a["stil"] += 0.55 * weg * (self.zustand() / 100) ** 2
        else:
            a["stil"] += weg * (0.12 + 0.08 * (self.tempo > 50))

    def note(self, a):
        """(Note, Lohnbonus) nach Punkten je Kilometer."""
        kilometer = max(600, a["gefahren"]) / 1000  # kurze Wege nicht bevorzugen
        for name, ab, bonus in NOTEN:
            if a["stil"] / kilometer >= ab:
                return name, bonus
        return NOTEN[-1][0], 0.0

    # ---------- Lohn ----------
    def faktor(self, auftrag, ziel):
        f = super().faktor(auftrag, ziel)
        f *= 1 + 0.02 * self.auto_stufe(self.auto_daten())
        if auftrag.get("stil") is not None:
            f *= 1 + self.note(auftrag)[1]
        gast = auftrag.get("gast")
        if gast:
            f *= 1 + 0.5 * max(0, gast["froh"] - 40) / 60
            if self.taxi:
                f *= 1 + 0.04 * min(5, self.taxi["serie"])
        if auftrag["typ"] == "Driftshow" and "driftp" in auftrag:
            f *= 0.6 + min(0.9, auftrag["driftp"] / 600)
        if auftrag.get("schwur") and auftrag["zeit"] <= auftrag["soll"]:
            f *= 1.3
        if self.lohn_doppelt(ziel):
            f *= 2
        return f

    def lohn_doppelt(self, ziel):
        return bool(self.hoch and time.time() < self.hoch[1]
                    and leben.gebiet(ziel) == self.hoch[0])

    def spritpreis(self, station):
        preis = super().spritpreis(station)
        return round(preis / 2, 2) if time.time() < self.billig else preis

    # ---------- Auftrag beginnt und endet ----------
    def auf_der_flucht(self):
        """Mit der Polizei im Nacken nimmt dir niemand etwas ab."""
        if self.fahndung and self.fahndung["phase"] == "flucht":
            self.meldung = "Erst die Verfolger abhängen!"
            return True
        return False

    def boerse(self):
        if self.auftrag or not self.auf_der_flucht():
            super().boerse()

    def warten(self, teile):
        if not self.auf_der_flucht():
            super().warten(teile)

    def goro_rufen(self):
        if self.auf_der_flucht():
            self.ruf_ende = 0.0
        else:
            super().goro_rufen()

    def annehmen(self):
        rennen = bool(self.angebote) and self.angebote[
            min(self.wahl, len(self.angebote) - 1)]["typ"] == "Rennen"
        if self.angebote and not self.auftrag and not rennen \
                and self.auf_der_flucht():
            return
        vorher = self.auftrag
        super().annehmen()
        a = self.auftrag
        if not a or a is vorher:
            return
        if self.opt["fahrstil"] and a["typ"] != "Rennen":
            a.update(stil=0.0, gefahren=0.0, stil_crashs=0)
        if a["typ"] == "Driftshow":
            a["driftp"] = 0.0
        if a["typ"] == "Taxi":
            kunde = a.get("kunde")  # Stammkunden haben ihren festen Wunsch
            name = kunde or self.neuer_gast()
            wunsch = (random.choice(self.gast_wuensche(name)) if not kunde
                      else "schnell" if leben.KUNDEN[kunde][1] == "schnell"
                      else "sanft")
            a["gast"] = {"name": name, "froh": 65.0, "wunsch": wunsch}
            if self.funk:  # die Begrüßung kommt erst beim Einsteigen
                self.funk.pop()
            self.funke("Zentrale", f"{name} wartet auf ein Taxi.")
        if a["typ"] == "Geldtransport":
            a["ueberfall"] = [random.uniform(0.75, 0.9), random.uniform(0.3, 0.5)]
        elif a["typ"] == "Heiße Ware" and random.random() < 0.4:
            a["ueberfall"] = [random.uniform(0.4, 0.7)]

    def gast_wuensche(self, name):
        """Was zum Fahrgast passt. Sprünge nur, wenn Forza die Federn meldet."""
        return [w for w in GAESTE[name] if w != "luft" or self.federn]

    def neuer_gast(self):
        """Ein Fahrgast, der nicht gerade erst mitgefahren ist."""
        name = random.choice([g for g in GAESTE if g not in self.letzte_gaeste])
        self.letzte_gaeste = [*self.letzte_gaeste, name][-5:]
        return name

    def sprecher(self, a):
        return a["gast"]["name"] if a.get("gast") else super().sprecher(a)

    def begleitung(self, a):
        """Sitzt schon jemand im Auto, dann erschrickt der."""
        if a.get("gast"):
            return a["gast"]["name"] if not a["rest"] else "Zentrale"
        return super().begleitung(a)

    def saetze(self, a, hinweg):
        gast = a.get("gast")
        if hinweg or not gast:
            return super().saetze(a, hinweg)
        liste = PLAUDERN_SIE if gast["name"] in SIEZT else PLAUDERN
        if self.dunkel():
            liste = liste + PLAUDERN_NACHTS
        return random.sample(liste, len(liste))

    def ladetext(self, a):
        if a.get("gast"):
            return f"{a['gast']['name']} steigt {'ein' if a['rest'] else 'aus'}"
        return super().ladetext(a)

    def eingeladen(self, a):
        super().eingeladen(a)
        gast = a.get("gast")
        if gast:
            text = (self.gruss(a["kunde"], "Taxi") if a.get("kunde")
                    else WUENSCHE_SIE[gast["wunsch"]] if gast["name"] in SIEZT
                    else WUENSCHE[gast["wunsch"]][1])
            self.funke(gast["name"], text, GELB)

    def abbrechen(self, grund="Auftrag abgebrochen"):
        if self.fahndung and self.fahndung["art"] == "raeuber":
            self.fahndung = None
        war = self.auftrag
        super().abbrechen(grund)
        if war and self.taxi:
            self.taxi_ende("Taxischicht vorbei")

    def nach_lieferung(self, a, sterne):
        if self.fahndung and self.fahndung["art"] == "raeuber":
            self.fahndung = None
        daten = self.auto_daten()
        if daten:
            daten["fahrten"] += 1
        if a.get("stil") is not None:
            note, _ = self.note(a)
            a["note"] = note
            if note == "S":
                self.zahlen["note_s"] = self.zahlen.get("note_s", 0) + 1
            if a["stil"] > self.stilrekord:
                if self.stilrekord:
                    self.neues.append(f"Stil-Rekord: {a['stil']:.0f} Punkte")
                self.stilrekord = round(a["stil"])
        if a.get("gast"):
            self.gast_zahlt(a["gast"], bool(a.get("kunde")))
        super().nach_lieferung(a, sterne)

    # ---------- Taxi ----------
    def gast_aktiv(self):
        a = self.auftrag
        return (a["gast"] if a and a.get("gast") and not a["rest"]
                and not a.get("lade") else None)

    def gast_freuen(self, wunsch, plus):
        gast = self.gast_aktiv()
        if gast and gast["wunsch"] == wunsch:
            gast["froh"] = min(100.0, gast["froh"] + plus)

    def gast_fahren(self, dt):
        gast, a = self.gast_aktiv(), self.auftrag
        if not gast:
            return
        hart = a["hart"] - gast.get("hart", a["hart"])
        crash = a["crashs"] - gast.get("crashs", a["crashs"])
        gast["hart"], gast["crashs"] = a["hart"], a["crashs"]
        plus, tempo = -25.0 * crash, self.tempo * 3.6
        nah = math.dist(self.pos, a["ziel"]) < 150
        if gast["wunsch"] == "sanft":
            plus += 0.8 * dt * (tempo > 20) - 14 * hart
        elif gast["wunsch"] == "angst":
            plus += -6 * dt if tempo > 110 else 0.8 * dt * (tempo > 20)
        elif gast["wunsch"] == "schnell" and not nah:
            schnell = self.soll_tempo() * 3.6
            plus += dt * (1.5 if tempo > schnell else -2.0 if tempo < schnell / 2
                          else 0)
        elif gast["wunsch"] in ("drift", "luft") and not nah:
            plus -= 0.4 * dt
        gast["froh"] = max(0.0, min(100.0, gast["froh"] + plus))

    def gast_zahlt(self, gast, stammkunde=False):
        froh = gast["froh"]
        if not stammkunde:  # Stammkunden sagen ihren eigenen Satz
            self.funke(gast["name"], "Beste Fahrt meines Lebens!" if froh >= 85
                       else "Danke, das passt so." if froh >= 60
                       else "Das nächste Mal nehme ich den Bus.", GELB)
        if self.taxi:
            self.taxi["fahrten"] += 1
            self.taxi["serie"] = self.taxi["serie"] + 1 if froh >= 70 else 0

    def taxi_grund(self):
        """Warum gerade keine Taxischicht geht, "" = es geht."""
        if self.auftrag or self.schlepp:
            return "Erst den Auftrag beenden"
        if self.erlaubt():
            return self.erlaubt()
        if not self.pos:
            return "Fahr erst kurz los"
        return "" if self.kette(2) else "Für Fahrgäste gibt es hier zu wenige Ziele"

    def taxi_schicht(self):
        """Nach jedem Fahrgast kommt von selbst der nächste."""
        if self.taxi:
            self.taxi_ende("Taxischicht beendet")
        elif self.taxi_grund():
            self.meldung = self.taxi_grund()
        else:
            self.taxi = {"fahrten": 0, "serie": 0, "start": self.konto}
            self.taxi_uhr = 0.0
            self.angebote = []
            self.meldung = "Taxischicht gestartet"

    def taxi_ende(self, grund):
        t, self.taxi = self.taxi, None
        self.meldung = grund
        if t and t["fahrten"]:
            self.neues.append(f"Taxischicht: {t['fahrten']} "
                              + ("Fahrgast" if t["fahrten"] == 1 else "Fahrgäste"))

    def taxi_weiter(self):
        """Den nächsten Fahrgast annehmen, möglichst nah."""
        stationen = min((k for k in (self.kette(2) for _ in range(6)) if k),
                        key=lambda k: math.dist(k[0], self.pos), default=None)
        if not stationen:
            self.taxi_ende("Kein Fahrgast in der Nähe")
            return
        self.angebote, self.wahl = [self.angebot("Taxi", stationen)], 0
        self.annehmen()
        if not self.auftrag:
            self.angebote = []
            self.taxi_ende(self.meldung)

    # ---------- Polizei und Räuber ----------
    def verfolgen(self, stufe, text, art="polizei"):
        """Verfolgung starten oder verschärfen."""
        alt = self.fahndung
        if art == "polizei" and (not self.opt["polizei"]
                                 or time.time() < self.polizei_frei):
            return
        if alt and alt["art"] != art:
            return  # nie zwei Verfolger gleichzeitig
        stufe = min(MAX_STUFE, max(stufe, alt["stufe"] + 1) if alt else stufe)
        self.fahndung = {
            "art": art, "stufe": stufe, "phase": "flucht", "vorsprung": 3.0,
            "abstand": min(alt["abstand"], ABSTAND_START) if alt
            else float(ABSTAND_START),
            "ruhig": 0.0, "gebiet": leben.gebiet(self.pos)}
        self.funke("Polizeifunk" if art == "polizei" else "Bank", text, ROT)

    def nach_blitzer(self, zuviel=0):
        if not self.opt["polizei"]:
            super().nach_blitzer()
        elif self.auftrag and self.auftrag["typ"] == "Heiße Ware":
            self.verfolgen(3, "Das ist der gestohlene Prototyp! Hinterher!")
        elif zuviel >= ZU_SCHNELL or self.fahndung:
            self.verfolgen(1 + (zuviel >= 70), "Raser gesichtet, wir nehmen "
                           "die Verfolgung auf.")

    def such_dauer(self):
        return 15 + 5 * self.fahndung["stufe"]

    def polizei(self, dt):
        self.ueberfall()
        f = self.fahndung
        if not f:
            return
        if f["art"] == "polizei" and not self.opt["polizei"]:
            self.fahndung = None
            return
        if f["phase"] == "flucht":
            if f["vorsprung"] > 0:  # kurz Zeit zum Reagieren
                f["vorsprung"] -= dt
                return
            f["abstand"] += (self.tempo - polizei_tempo(
                f["stufe"], self.soll_tempo())) * dt
            if f["abstand"] <= 0:
                self.erwischt()
            elif f["abstand"] >= ABSTAND_FREI:
                if f["art"] == "raeuber":
                    self.fahndung = None
                    self.funke("Bank", "Abgehängt! Weiter so.", GRUEN)
                    return
                f.update(phase="suche", ruhig=0.0, ort=self.pos,
                         wild=-float(BREMSZEIT),
                         gebiet=leben.gebiet(self.pos))
                self.funke("Polizeifunk", "Sichtkontakt verloren. Sucht weiter!",
                           "#8fb8ff")
            return
        tempo = self.tempo * 3.6
        if (leben.gebiet(self.pos) != f["gebiet"]
                and math.dist(self.pos, f["ort"]) > 400):
            self.entkommen("Du hast das Gebiet verlassen")
        elif tempo > WILD:
            f["wild"] = f.get("wild", 0.0) + dt
            if f["wild"] > 2:
                f.update(phase="flucht", abstand=300.0, vorsprung=2.0, wild=0.0)
                self.funke("Polizeifunk", "Da ist er wieder!", ROT)
        else:
            f["wild"] = min(0.0, f["wild"] + dt)
            if tempo <= RUHIG and not self.drift:
                f["ruhig"] += dt
            if f["ruhig"] >= self.such_dauer():
                self.entkommen("Die Polizei gibt auf")

    def entkommen(self, grund):
        xp = 100 * self.fahndung["stufe"]
        self.fahndung = None
        self.xp += xp
        self.zahlen["flucht"] = self.zahlen.get("flucht", 0) + 1
        self.meldung = grund
        self.neues.append(f"Entkommen!  +{xp} XP")

    def erwischt(self):
        f, self.fahndung = self.fahndung, None
        if f["art"] == "raeuber":
            self.abbrechen("Die Räuber haben das Geld")
            return
        strafe = min(self.konto, STRAFE * f["stufe"])
        self.konto -= strafe
        self.polizei_frei = time.time() + 120
        self.beschlagnahmen("Beschlagnahmt")
        if self.auftrag and self.auftrag["typ"] == "Heiße Ware":
            self.abbrechen("Erwischt! Der Prototyp ist weg")
        self.meldung = f"Erwischt!  -{strafe} €" if strafe else "Erwischt!"
        self.funke("Polizeifunk", "Wir haben ihn. Führerschein, bitte.", ROT)

    def ueberfall(self):
        """Geldtransport und heiße Ware: Ärger an bestimmten Stellen."""
        a = self.auftrag
        if not a or not a.get("ueberfall") or self.fahndung:
            return
        if math.dist(self.pos, a["ziel"]) / max(1, a["start"]) > a["ueberfall"][0]:
            return
        a["ueberfall"].pop(0)
        if a["typ"] == "Geldtransport":
            self.verfolgen(random.randint(1, 3), "Räuber hinter dir! Häng sie ab!",
                           "raeuber")
        else:
            self.verfolgen(2, "Hinweis bekommen: gestohlener Prototyp unterwegs.")

    # ---------- Zufallsereignisse ----------
    def ereignis_fahren(self, dt):
        e, jetzt = self.ereignis, time.time()
        if e and jetzt > e["bis"]:
            self.ereignis = None
            if self.navi and self.navi[1] == tuple(e["ort"]) and not self.schlepp:
                self.navi = None
        elif e and e["art"] == "fund" and math.dist(e["ort"], self.pos) < 50:
            if self.tempo >= 1.5:
                self.meldung = "Hier liegt das Paket. Halt an!"
                return
            self.ereignis = None
            self.konto += e["geld"]
            self.xp += 100
            self.neues.append(f"Paket gefunden!  +{e['geld']} €  +100 XP")
        if (not self.opt["ereignisse"] or self.tempo < 5 or self.schlepp
                or self.fahndung or not self.starter):
            return
        self.ereignis_in -= dt
        if self.ereignis_in <= 0:
            self.ereignis_in = random.uniform(*EREIGNIS_PAUSE)
            self.ereignis_neu()

    def ereignis_neu(self):
        """Eines der gerade möglichen Ereignisse auslösen."""
        jetzt, weit = time.time(), max(1500, self.fahrweite(240))
        nah = [z for z in self.ziele if 400 <= math.dist(z, self.pos) <= weit]
        taste = self.tasten.kappe("schnell")
        wahl = []
        if self.ziele_ab(self.pos, 300) and not (
                self.hoch and jetzt < self.hoch[1]):
            wahl.append("hoch")
        if self.stationen and self.opt["sprit"] and jetzt > self.billig:
            wahl.append("billig")
        if nah and not self.ereignis:
            wahl.append("fund")
            if not self.auftrag and not self.taxi:
                wahl.append("eil")
        a = self.auftrag
        if (a and a["typ"] != "Rennen" and not a["rest"] and not a.get("schwur")
                and a["soll"] - a["zeit"] > 0.5 * a["soll"]):
            wahl.append("schwur")
        if not wahl:
            return
        art = random.choice(wahl)
        if art == "hoch":
            ort = leben.gebiet(random.choice(self.ziele_ab(self.pos, 300)))
            self.hoch = (ort, jetzt + HOCH_DAUER)
            self.funke("Zentrale", f"10 Minuten doppelter Lohn für Ziele in {ort}!",
                       GRUEN)
        elif art == "billig":
            self.billig = jetzt + BILLIG_DAUER
            self.funke("Radio", "Tankaktion! 10 Minuten lang halber Preis.", GRUEN)
        elif art == "schwur":
            a["schwur"] = True
            self.funke(self.sprecher(a), "Pünktlich da? Dann gibt es 30 % mehr!",
                       GRUEN)
        elif art == "fund":
            ort = random.choice(nah)
            geld = round((400 + math.dist(ort, self.pos) * 0.3)
                         * (1 + 5 * self.stufe / len(pro.v2.PREIS)))
            self.ereignis = {"art": "fund", "ort": ort, "geld": geld,
                             "bis": jetzt + FUND_ZEIT}
            self.funke("Zentrale", f"Paket verloren! {taste} zeigt den Weg.",
                       GRUEN)
        else:
            self.ereignis = {"art": "eil", "ort": random.choice(nah),
                             "bis": jetzt + EIL_ZEIT}
            self.funke("Zentrale", f"Eilpaket, doppelter Lohn! {taste} zum "
                       "Annehmen.", GRUEN)

    def ereignis_geht(self):
        """Kannst du das Ereignis jetzt annehmen?"""
        e = self.ereignis
        return bool(e) and (e["art"] == "fund" or not (
            self.auftrag or self.schlepp or self.erlaubt()
            or math.dist(e["ort"], self.pos) < pro.basis.MIN_STRECKE))

    def ereignis_annehmen(self):
        e = self.ereignis
        if not e:
            return
        if e["art"] == "fund":
            self.navi_starten("Verlorenes Paket", e["ort"])
            return
        if self.auftrag or self.schlepp:
            self.meldung = "Erst den Auftrag beenden"
            return
        self.angebote, self.wahl = [self.angebot("Express", [list(e["ort"])])], 0
        self.annehmen()
        if self.auftrag:
            self.auftrag["extra"], self.ereignis = 2, None
        else:
            self.angebote = []

    def navi_ziele(self):
        ziele, e = super().navi_ziele(), self.ereignis
        if e and e["art"] == "fund":
            ziele.insert(0, ("Verlorenes Paket", f"{e['geld']} €", e["ort"], None))
        return ziele

    # ---------- Hinweise für das HUD ----------
    def hinweise(self):
        """[(Text, Farbe)] für die kleinen Schilder."""
        jetzt, liste = time.time(), []

        def uhr(bis):
            rest = max(0, int(bis - jetzt))
            return f"{rest // 60}:{rest % 60:02d}"

        if self.hoch and jetzt < self.hoch[1]:
            liste.append((f"Doppelter Lohn: {self.hoch[0]}  {uhr(self.hoch[1])}",
                          GRUEN))
        if jetzt < self.billig:
            liste.append((f"Sprit halber Preis  {uhr(self.billig)}", GRUEN))
        if self.ereignis:
            name = ("Eilpaket" if self.ereignis["art"] == "eil"
                    else "Verlorenes Paket")
            liste.append((f"{name}  {uhr(self.ereignis['bis'])}  ·  "
                          f"{self.tasten.kappe('schnell')}", GELB))
        if self.taxi:
            serie = self.taxi["serie"]
            anzahl = self.taxi["fahrten"]
            liste.append((f"Taxischicht  ·  {anzahl} "
                          + ("Fahrgast" if anzahl == 1 else "Fahrgäste")
                          + (f"  ·  +{min(5, serie) * 4} %" if serie else ""),
                          GELB))
        return liste

    # ---------- Läuft ständig mit ----------
    def puls(self, jetzt):
        dt = min(1.0, max(0.0, jetzt - self.puls_zeit))
        super().puls(jetzt)
        if self.hoch and jetzt > self.hoch[1]:
            self.hoch = None
        if (self.taxi and not self.auftrag and self.pos and self.fahrt_uhr
                and not self.fahndung):
            self.taxi_uhr += dt
            if self.taxi_uhr > 5 and self.tempo < 60:
                self.taxi_uhr = 0.0
                self.taxi_weiter()
        else:
            self.taxi_uhr = 0.0
