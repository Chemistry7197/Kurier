"""Leben für den Kurier: Stammkunden, Funk, Story, Firma, Werkstatt, Ruf,
Tanken, heiße Ware, Nachtschicht und Freunde-Features.

Alle Zahlen zum Ausbalancieren stehen oben.
"""
import datetime
import math
import random
import struct
import time
from collections import deque

import kurier_einheiten
import kurier_himmel
import kurier_menu as km
import kurier_orte
import kurier_pfade
import kurier_tasten

grind, glas, pro = km.grind, km.glas, km.pro
DATEI = pro.KALIB.with_name("kurier_leben.json")
WERKSTAETTEN = kurier_pfade.karte("kurier_werkstaetten.json")  # ausliefern

# Neue Einstellungen mit Startwerten (gespeichert mit den alten)
km.STANDARD.update({"modus": "solo", "sprit": 1, "verschleiss": 1, "blitzer": True,
                    "ansagen": True, "funk": True, "gebiete": True,
                    "e_strecke": "km", "e_tempo": "kmh", "e_tank": "prozent",
                    "e_geld": "CR", "thema": "hell", "eigen": None,
                    "himmel": "auto", "tafel": "links", "kontostand": "kurz",
                    "bewegung": True})

# ---------- Neue Jobs ----------
pro.JOBS.update({
    "Heiße Ware": ("#ff5a36", 3.0, 0.95, 1, "Geheimer Prototyp. Kein Kratzer!"),
    "Nachtlieferung": ("#8f7bff", 1.7, 1.0, 2, "Hunger um Mitternacht."),
    "Krankentransport": ("#ff7d9c", 2.2, 0.95, 2, "Schnell, aber sanft!"),
    "Fernfahrt": ("#5fd0b0", 1.5, 1.1, 1, "Einmal quer durchs Land."),
    "Abschleppdienst": ("#ffc24a", 1.7, 1.7, 2, "Da steht jemand am Straßenrand."),
    "Rennen": ("#ffffff", 1.0, 1.2, 1, "Wer zuerst da ist, gewinnt!")})
HEISS_AB_LEVEL = 5
FERN_AB = 5000  # Meter Luftlinie
RENN_ZEIT, RENN_AB = 150, 800  # Sekunden Fahrt, Meter mindestens

# ---------- Stammkunden: Name -> (Lieblingsjob, Wunsch, Begrüßung, Lob) ----------
KUNDEN = {
    "Oma Sato": ("Torte", "sanft", "Fahr bitte vorsichtig, mein Kind.",
                 "So ruhig gefahren, danke dir!"),
    "Koch Daichi": ("Nachtlieferung", "schnell", "Die Suppe wird kalt, los!",
                    "Noch heiß! Du bist der Beste."),
    "DJ Mika": ("Taxi", "schnell", "In zehn Minuten ist mein Auftritt!",
                "Geschafft! Du stehst auf der Gästeliste."),
    "Dr. Hayashi": ("Express", "schnell", "Jede Sekunde zählt.",
                    "Du hast heute jemandem geholfen."),
    "Tuner Kenji": ("Überführung", "heil", "Kein Kratzer im Lack, klar?",
                    "Wie neu. Respekt!"),
    "Frau Mori": ("Tour", "sanft", "Die Blumen mögen keine Schlaglöcher.",
                  "Alle Blüten noch dran, wunderbar."),
}
# Wer bestellt was? Kunde -> Job -> was er beim Bestellen sagt
BESTELLT = {
    "Oma Sato": {
        "Torte": "Fahr bitte vorsichtig, mein Kind.",
        "Kurier": "Das Päckchen ist für meine Enkelin.",
        "Express": "Meine Tabletten gehen aus. Beeil dich bitte.",
        "Taxi": "Zum Arzt bitte. Schön langsam, mein Kind."},
    "Koch Daichi": {
        "Nachtlieferung": "Die Suppe wird kalt, los!",
        "Kurier": "Mein bestes Messer. Pass gut darauf auf!",
        "Tour": "Drei Tische haben bestellt. Los, los!"},
    "DJ Mika": {
        "Taxi": "In zehn Minuten ist Soundcheck!",
        "Kurier": "Meine neuen Platten! Bloß nicht werfen.",
        "Driftshow": "Ich lege auf, du driftest!"},
    "Dr. Hayashi": {
        "Express": "Jede Sekunde zählt.",
        "Krankentransport": "Mein Patient verträgt keine Schläge.",
        "Kurier": "Die Laborproben müssen heute noch ankommen.",
        "Taxi": "Ich muss in die Klinik, es eilt!"},
    "Tuner Kenji": {
        "Überführung": "Kein Kratzer im Lack, klar?",
        "Kurier": "Ein Turbolader. Schwer, aber heilig.",
        "Klassikfahrt": "Den habe ich selbst restauriert. Sanft!",
        "Bergpost": "Ersatzteile für die Berghütte. Rauf damit!"},
    "Frau Mori": {
        "Tour": "Die Blumen mögen keine Schlaglöcher.",
        "Kurier": "Ein Geburtstagsstrauß. Schön aufrecht halten!",
        "Taxi": "Zum Blumenmarkt bitte, und ganz sanft."},
}
NACHTGRUSS = {("DJ Mika", "Taxi"): "In zehn Minuten ist mein Auftritt!",
              ("Dr. Hayashi", "Taxi"): "Notdienst! Ich muss in die Klinik."}
# Wer nachts schläft und was es nachts nicht gibt
SCHLAEFT_NACHTS = {"Oma Sato", "Frau Mori"}
NUR_TAGS = {"Torte"}

WUNSCH = {"sanft": "sanft fahren", "schnell": "schnell sein",
          "heil": "kein Crash"}

# ---------- Gespräche: Job -> (Sprecher, Sätze unterwegs) ----------
GESPRAECHE = {
    "Kurier": ("Zentrale", [
        "Der Kunde steht schon am Fenster.", "Klingel ist kaputt, bitte klopfen.",
        "Danach habe ich noch mehr für dich.", "Vorsicht, dort ist viel Verkehr."]),
    "Express": ("Praxis", [
        "Der Patient wartet schon.", "Wir halten dir die Tür auf.",
        "Bitte nicht trödeln!", "Du schaffst das, weiter so."]),
    "Torte": ("Konditorei", [
        "Drei Stockwerke Sahne. Denk dran!", "Die Braut ist schon nervös.",
        "Kurven bitte wie auf Eiern.", "Wenn sie heil ist, kriegst du ein Stück."]),
    "Tour": ("Zentrale", [
        "Ein Stopp nach dem anderen.", "Hast du die Liste dabei?",
        "Der nächste Kunde macht bald zu.", "Läuft gut heute!"]),
    "Überführung": ("Besitzer", [
        "Das ist mein Ein und Alles.", "Hört sich der Motor gut an?",
        "Bitte keine Kratzer!", "Ich verfolge dich auf der Karte."]),
    "Heiße Ware": ("Unbekannt", [
        "Schau nicht unter die Plane.", "Die Presse sucht den Wagen schon.",
        "Bleib unauffällig.", "Halt dich von Blitzern fern."]),
    "Nachtlieferung": ("Küche", [
        "Die Nudeln dampfen noch.", "Der Kunde hat extra viel bestellt.",
        "Nachts ist die Stadt am schönsten.",
        "Die Stäbchen liegen in der Tüte."]),
}
GESPRAECHE["Krankentransport"] = ("Sanitäter", [
    "Dem Patienten geht es besser, wenn du ruhig fährst.",
    "Das Krankenhaus ist informiert.", "Sanft in die Kurven, bitte!",
    "Puls ist stabil. Weiter so."])
GESPRAECHE["Fernfahrt"] = ("Zentrale", [
    "Lange Strecke heute. Schön durchhalten.", "Denk an den Sprit!",
    "Die Aussicht dort ist den Weg wert.", "Halbzeit! Mach Musik an."])
GESPRAECHE["Abschleppdienst"] = ("Pannenauto", [
    "Zum Glück bist du da!", "Der Motor hat einfach Peng gemacht.",
    "Hält das Seil auch wirklich?", "Meine Frau fährt ab jetzt."])
# Auf dem Weg zum Abholen spricht die Zentrale, der Fahrgast sitzt ja noch nicht
# im Auto. {name} ist der Fahrgast.
HINWEG = {
    "Taxi": ["{name} steht am Straßenrand und winkt.",
             "{name} hat schon zweimal angerufen."],
    "Krankentransport": ["Der Patient liegt schon auf der Trage.",
                         "Ab dem Einladen bitte ganz ruhig fahren."],
    "Abschleppdienst": ["Er steht mit Warnblinker am Rand.",
                        "Nimm das dicke Seil, sicher ist sicher."],
    "VIP-Shuttle": ["Der Star wartet am Hintereingang.",
                    "Kein Wort zur Presse!"],
    "Nachtlieferung": ["Die Küche packt gerade ein.",
                       "Es riecht bis auf die Straße."],
}
# Zusätzliche Sätze bei Dunkelheit und Sätze, die nur bei Tageslicht passen
NACHTS = {
    "Kurier": ["Klingel leise, es ist spät.", "Um die Zeit ist kaum Verkehr."],
    "Express": ["Der Notdienst wartet auf dich."],
    "Tour": ["Um diese Zeit sind nur noch wir wach."],
    "Fernfahrt": ["Trink einen Kaffee, die Nacht ist lang.",
                  "Um die Zeit gehört dir die Straße."],
    "Krankentransport": ["Die Nachtschwester weiß Bescheid."],
    "Bergpost": ["Oben auf der Hütte brennt noch Licht."],
    "Abschleppdienst": ["Allein im Dunkeln war mir ganz schön mulmig."],
}
NUR_HELL = {"Die Aussicht dort ist den Weg wert.", "Die Aussicht lohnt sich.",
            "Der nächste Kunde macht bald zu.", "Vorsicht, dort ist viel Verkehr."}
SPAETER = {"Halbzeit! Mach Musik an."}  # passt erst in der zweiten Hälfte

# Job -> (am Zwischenstopp, am letzten Ziel)
LADEN = {"Krankentransport": ("Patient wird eingeladen",
                              "Patient ist im Krankenhaus"),
         "Abschleppdienst": ("Seil wird befestigt", "Seil wird gelöst"),
         "Taxi": ("Fahrgast steigt ein", "Fahrgast steigt aus"),
         "Nachtlieferung": ("Essen wird eingeladen", "Essen wird übergeben"),
         "Torte": ("Torte wird verladen", "Torte wird vorsichtig ausgeladen"),
         "Überführung": ("Übergabe", "Besitzer prüft den Wagen"),
         "Heiße Ware": ("Übergabe", "Wagen verschwindet in der Halle")}
LADEZEIT = 3.0  # Sekunden Stillstand

# ---------- Abschleppen zu zweit ----------
SEIL_WARNUNG, SEIL_MAX = 60, 120  # Meter
SCHLEPP_TEMPO = 70  # km/h
SCHLEPP_LOHN, SCHLEPP_KM, SCHLEPP_PAUSE = 1500, 500, 600

# ---------- Solo: Ersatz für alles, was sonst Freunde machen ----------
HELFER = "Abschlepper Goro"
HELFER_WARTEN, HELFER_PREIS = 15, 300  # Sekunden im Stand, Euro
FREUNDE_WARTEN = 60  # im Multiplayer: danach kommt Goro
RIVALEN = ["Taro", "Hana", "Blitz-Kaito", "Mio", "Der Schatten"]
SOLOZIELE = [(10000, 1000), (30000, 3000), (75000, 8000)]

# ---------- Gebiete, siehe kurier_orte.py ----------
GEBIETE = kurier_orte.GEBIETE
RUF_STUFEN = [100, 300, 700, 1500, 3000]

# ---------- Werkstatt: Teil -> (hält Meter, Euro je Prozent) ----------
TEILE = {"Reifen": (60000, 8), "Öl": (100000, 3),
         "Bremsen": (80000, 6), "Fahrwerk": (400000, 10)}
KANISTER_PREIS = 200

# ---------- Firma (kommt spät und ist teuer) ----------
FIRMA_PREIS, FIRMA_LEVEL = 500000, 18
MAX_FAHRER, MAX_FUHRPARK = 5, 5
FAHRER_LOHN = 40  # Euro je Minute und Fahrer
KASSE_MINUTEN = 240  # danach ist die Kasse voll
FAHRER = ["Yuki", "Ren", "Aoi", "Haru", "Sora", "Nao", "Riku", "Emi"]

NACHT_DAUER, NACHT_PAUSE = 20 * 60, 40 * 60

# ---------- Story: (Titel, Sprecher, Text, Aufgabe, Zähler, Ziel, Geld) ----------
STORY = [
    ("Der erste Tag", "Chefin Rin", "Willkommen im Team. Zeig mal, was du "
     "kannst.", "Liefere 3 Aufträge", "fahrten", 3, 500),
    ("Bekannte Gesichter", "Chefin Rin", "Kunden merken sich, wer gut fährt.",
     "Gewinne 1 Herz bei Stammkunden", "herzen", 1, 1000),
    ("Ruhige Hand", "Tuner Kenji", "Schnell kann jeder. Heil ankommen nicht.",
     "10 Lieferungen ohne Crash", "sauber", 10, 2000),
    ("Dein Viertel", "Chefin Rin", "Such dir ein Gebiet und mach dir dort "
     "einen Namen.", "Ruf-Stufe 2 in einem Gebiet", "ruf", 2, 3000),
    ("Mehr Leistung", "Tuner Kenji", "Mit der Kiste kommst du nicht weiter.",
     "Kaufe 3 Lizenzen", "lizenz", 3, 4000),
    ("Streng geheim", "Unbekannt", "Ich habe einen Prototyp. Kein Kratzer, "
     "keine Fragen.", "2x Heiße Ware (ab Level 5)", "Heiße Ware", 2, 8000),
    ("Wenn die Stadt schläft", "Koch Daichi", "Nachts verdient man am besten.",
     "3 Lieferungen in der Nachtschicht", "nacht", 3, 8000),
    ("Alte Hasen", "Chefin Rin", "Ich höre bald auf. Jemand muss übernehmen.",
     "Erreiche Level 18", "level", 18, 15000),
    ("Dein Name am Tor", "Chefin Rin", "Die Halle steht zum Verkauf. "
     "Jetzt bist du dran.", "Gründe deine Firma", "firma", 1, 25000),
    ("Chef", "Chefin Rin", "Ein Chef braucht ein Team. Ich bin stolz auf dich.",
     "Stelle 3 Fahrer ein", "fahrer", 3, 100000),
]

# ---------- Freunde ----------
PHRASEN = ["Hallo!", "Danke!", "Warte auf mich", "Fahr mir nach",
           "Gut gemacht!", "Haha!", "Treffen hier", "Brauche Sprit"]
GESCHENK = 500
RENN_PREIS = 2000
TEAMZIELE = [(20000, 1000), (60000, 3000), (150000, 8000)]


gebiet = kurier_orte.gebiet
GRENZE_WEIT = 40  # Meter hinter der Grenze meldet sich das neue Gebiet


class Leben(km.Spiel):
    def __init__(self):
        super().__init__()
        s = pro.lies(DATEI, {})
        self.kunden = s.get("kunden", {})  # Name -> Punkte
        self.ruf = s.get("ruf", {})  # Gebiet -> Punkte
        self.kapitel = s.get("kapitel", 0)
        self.autos = s.get("autos", {})  # Auto-Nummer -> Teil -> 0..1
        self.firma = s.get("firma")
        self.kanister = s.get("kanister", 0)
        self.nacht_ende = s.get("nacht_ende", 0)  # nur bei "Von Hand"
        self.himmel = kurier_himmel.Himmel()
        self.schicht = False  # Nachtschicht, endet mit dem Sonnenaufgang
        self.team = s.get("team", {})
        self.werkstaetten = pro.lies(WERKSTAETTEN, [])
        self.ortsnamen = pro.lies(kurier_orte.NAMEN, [])
        self.einheit = kurier_einheiten.Einheiten(self.opt)
        self.tasten = kurier_tasten.Tasten()
        self.meldung = f"Drück {self.tasten.kappe('schnell')} für das Schnellmenü"
        self.mp = None
        self.navi = None  # (Name, Ort): Navigation ohne Auftrag
        self.funk = deque(maxlen=6)
        self.funk_jetzt = None  # (von, Text, Farbe, seit)
        self.zone, self.zone_neu, self.zone_zeit = None, 0.0, 0.0
        self.rennsieger, self.rennen_nr = {}, 0
        self.treffen = None  # (Name, Ort, Ablaufzeit)
        self.hilferufe = {}  # Spieler-ID -> (Name, Ablaufzeit)
        self.helfer = None  # {"rest": Sekunden} solange Goro kommt
        self.ruf_ende = 0.0  # Multiplayer: ab dann kommt Goro statt Freunden
        self.rivale = None  # Gegner im Solo-Rennen
        self.solo_tag = s.get("solo_tag", {})
        self.gezaehlt = 0
        self.schlepprufe = {}  # Spieler-ID -> (Name, Ablaufzeit)
        self.schlepp = None  # laufendes Abschleppen, siehe schleppen()
        self.schlepp_frei = 0.0  # ab wann es wieder Lohn gibt
        self.sendezeit, self.puls_zeit = 0.0, time.time()
        self.fahrerfunk = time.time() + 300

    def alles_sichern(self):
        super().alles_sichern()
        pro.schreibe(DATEI, {
            "kunden": self.kunden, "ruf": self.ruf, "kapitel": self.kapitel,
            "autos": self.autos, "firma": self.firma,
            "kanister": self.kanister, "nacht_ende": self.nacht_ende,
            "team": self.team, "solo_tag": self.solo_tag})
        self.himmel.sichern()

    @property
    def solo(self):
        return self.opt["modus"] == "solo"

    # ---------- Funk ----------
    def funke(self, von, text, farbe="#35e0ff"):
        if self.opt["funk"]:
            self.funk.append((von, text, farbe))

    # ---------- Werte ----------
    def herzen(self, kunde):
        return min(5, self.kunden.get(kunde, 0) // 3)

    def ruf_stufe(self, name):
        return sum(self.ruf.get(name, 0) >= p for p in RUF_STUFEN)

    def nacht(self):
        """Läuft gerade die Nachtschicht?"""
        if self.opt["himmel"] == "hand":
            return time.time() < self.nacht_ende
        return self.schicht and self.himmel.stand != "tag"

    def dunkel(self):
        """Nacht im Spiel: True, False oder None, wenn es unklar ist."""
        if self.opt["himmel"] == "hand":
            return True if self.nacht() else None
        return {"tag": False, "nacht": True}.get(self.himmel.stand)

    def zustand_auto(self):
        werte = self.autos.setdefault(str(self.auto), {})
        for teil in TEILE:
            werte.setdefault(teil, 1.0)
        return werte

    def abzug_auto(self):
        """Verschlissene Teile kosten Lohn, sperren aber nie die Arbeit."""
        # ohne Mechaniker oder ausgeschaltet: kein Verschleiß
        if not self.werkstaetten or not self.opt["verschleiss"]:
            return 0
        return min(0.6, sum(0.2 if w <= 0 else 0.1 if w < 0.2 else 0
                            for w in self.zustand_auto().values()))

    def faktor(self, auftrag, ziel):
        f = 1 + 0.04 * self.herzen(auftrag.get("kunde"))
        f += 0.03 * self.ruf_stufe(gebiet(ziel))
        if auftrag.get("nacht", self.nacht()):
            f += 0.25
        if auftrag.get("mit", 0) > auftrag.get("allein", 0):
            f += 0.10  # in Kolonne gefahren
        elif self.solo and not auftrag.get("crashs"):
            f += 0.10  # Solo-Bonus für saubere Fahrt
        return f * auftrag.get("extra", 1) * (1 - self.abzug_auto())

    def lohn(self):
        a = self.auftrag
        zustand = self.zustand() / 100 if a["typ"] == "Krankentransport" else 1
        return round(super().lohn() * zustand * self.faktor(self.auftrag,
                                                  self.auftrag["ziel"]))

    def schaetzung(self, angebot):
        return round(super().schaetzung(angebot)
                     * self.faktor(angebot, angebot["stationen"][-1]))

    # ---------- Jobs ----------
    def jobtypen(self):
        weg = {"Rennen"}
        if not self.pos or not any(math.dist(z, self.pos) > FERN_AB
                                   for z in self.ziele):
            weg.add("Fernfahrt")
        if not self.solo:  # dort schleppen sich echte Spieler ab
            weg.add("Abschleppdienst")
        if not self.nacht():
            weg.add("Nachtlieferung")
        if self.dunkel():
            weg |= NUR_TAGS
        if self.level() < HEISS_AB_LEVEL:
            weg.add("Heiße Ware")
        return [t for t in pro.JOBS if t not in weg]

    def boerse(self):
        if self.schlepp:
            self.meldung = "Erst das Abschleppen beenden"
            return
        super().boerse()
        frei = [k for k in KUNDEN
                if not (self.dunkel() and k in SCHLAEFT_NACHTS)]
        for o in self.angebote:
            if o["typ"] == "Fernfahrt" and "kunde" not in o:
                weit = sorted((z for z in self.ziele
                               if math.dist(z, self.pos) > FERN_AB),
                              key=lambda z: math.dist(z, self.pos))
                o.update(self.angebot(o["typ"], [random.choice(weit[:8])]))
            if o["typ"] == "Abschleppdienst" and "kunde" not in o:
                o["kunde"] = None
                start = o["stationen"][0]
                nah = [w for w in self.werkstaetten if math.dist(w, start) > 300]
                if nah:  # zum nächsten Mechaniker, sonst zu einem Lieferziel
                    ziel = min(nah, key=lambda w: math.dist(w, start))
                    neu = self.angebot(o["typ"], [start, ziel])
                    o.update(neu)
                continue
            if "kunde" in o:
                frei = [k for k in frei if k != o["kunde"]]
                continue
            passend = [k for k in frei if o["typ"] in BESTELLT[k]]
            fans = [k for k in passend if KUNDEN[k][0] == o["typ"]]
            o["kunde"] = None
            if passend and random.random() < 0.7:
                o["kunde"] = random.choice(fans * 2 + passend)
                frei.remove(o["kunde"])

    def abbrechen(self, grund="Auftrag abgebrochen"):
        if self.schlepp and not self.auftrag:
            self.schlepp_ende("Abschleppen beendet", True)
            return
        super().abbrechen(grund)

    def annehmen(self):
        if self.schlepp:
            self.meldung = "Erst das Abschleppen beenden"
            return
        angebot = (self.angebote[self.wahl]
                   if self.angebote and not self.auftrag else None)
        if angebot and angebot["typ"] == "Nachtlieferung" and not self.nacht():
            self.angebote = []
            self.meldung = "Dafür ist es schon zu hell"
            return
        vorher = self.auftrag
        super().annehmen()
        a = self.auftrag
        if not a or a is vorher or not angebot:
            return
        a.update(kunde=angebot.get("kunde"), nacht=self.nacht(), mit=0.0,
                 allein=0.0, extra=1, gesagt=set(), start=a["strecke"],
                 plan=a["typ"] == "Kurier" and random.random() < 0.25)
        if a["kunde"]:
            self.funke(a["kunde"], self.gruss(a["kunde"], a["typ"]), "#ffd200")
        else:
            self.funke("Zentrale", pro.JOBS[a["typ"]][4])

    def gruss(self, kunde, typ):
        """Was der Kunde zu diesem Job sagt, nachts manchmal etwas anderes."""
        nachts = NACHTGRUSS.get((kunde, typ)) if self.dunkel() else None
        return nachts or BESTELLT[kunde].get(typ, KUNDEN[kunde][2])

    def planaenderung(self, a):
        """Der Kunde nennt unterwegs eine neue Adresse und zahlt mehr."""
        weg = math.dist(self.pos, a["ziel"])
        if not a.get("plan") or not 300 < weg < 0.5 * a["start"]:
            return
        a["plan"] = False
        neu = [z for z in self.ziele_ab(self.pos, pro.LAENGEN[1])
               if z != a["ziel"]]
        if not neu:
            return
        a["ziel"] = random.choice(neu)
        mehr = max(0, math.dist(self.pos, a["ziel"]) - weg)
        a["strecke"] += mehr
        a["soll"] += mehr * pro.UMWEG / self.soll_tempo() + 15
        a["extra"] = 1.25
        self.funke(a["kunde"] or "Zentrale",
                   f"Planänderung! Neue Adresse: {self.adresse(a['ziel'])}. "
                   "Dafür 25 % mehr.", "#ff5a36")

    def update(self, p):
        a, fahrten, sterne = self.auftrag, self.fahrten, self.sterne
        crashs = a["crashs"] if a else 0
        ziel = a["ziel"] if a else None
        if a and p["an"] and self.laedt(a, p):
            # noch nicht fertig: die Abrechnung sieht "rollt noch"
            super().update({**p, "tempo": 1.6})
            self.tempo = p["tempo"]
        else:
            super().update(p)
        if a and self.auftrag is a and a["ziel"] is not ziel:
            self.eingeladen(a)
        if a and a["crashs"] > crashs:
            self.crash_abfangen(a, crashs)
        if a and a["crashs"] > crashs:
            teile = self.zustand_auto()
            teile["Fahrwerk"] = max(0.0, teile["Fahrwerk"] - 0.08)
        if a and not self.auftrag and self.fahrten > fahrten:
            self.nach_lieferung(a, self.sterne - sterne)
        elif a and self.auftrag is a and p["an"]:
            self.unterwegs(a, crashs)

    def crash_abfangen(self, a, vorher):
        """Platz für den Crashschutz, siehe kurier_laden.py."""

    # ---------- Ein- und Ausladen, Gespräche ----------
    def laedt(self, a, p):
        """True, solange am Ziel noch geladen wird."""
        ort = (p["x"], p["z"])
        if (a["typ"] == "Rennen" or p["tempo"] >= 1.5
                or math.dist(ort, a["ziel"]) > pro.basis.ZIEL_RADIUS):
            a["lade"] = None
            return False
        if not a.get("lade"):
            a["lade"] = (p["zeit"], 0.0)
        anteil = (p["zeit"] - a["lade"][0]) / 1000 / max(0.01, LADEZEIT)
        a["lade"] = (a["lade"][0], min(1.0, max(0.0, anteil)))
        return a["lade"][1] < 1

    def ladetext(self, a):
        mitte, ende = LADEN.get(a["typ"], ("Wird eingeladen", "Wird übergeben"))
        return mitte if a["rest"] else ende

    def sprecher(self, a):
        """Wer unterwegs plaudert: der Kunde nur, wenn es sein Fachgebiet ist."""
        kunde = a.get("kunde")
        if kunde and KUNDEN[kunde][0] == a["typ"] and a["typ"] in (
                "Überführung", "Express", "Nachtlieferung"):
            return kunde
        return GESPRAECHE.get(a["typ"], ("Zentrale",))[0]

    def begleitung(self, a):
        """Wer sich bei Crash oder Zeitnot meldet."""
        if a["typ"] == "Krankentransport" and not a["rest"]:
            return "Sanitäter"
        return a.get("kunde") or "Zentrale"

    def eingeladen(self, a):
        a["lade"] = None
        ort = self.adresse(a["ziel"])
        self.funke(self.sprecher(a), f"{ort}, bitte!" if a["typ"] == "Taxi"
                   else f"Alles drin. Nächster Halt: {ort}!", "#ffd200")

    def lage(self, ort):
        """Wo ein Geschäft liegt: Gebiet und der nächste bekannte Ort."""
        name = kurier_orte.ortsname(self.ortsnamen, ort, 5000)
        return gebiet(ort) + (f", nahe {name}" if name else "")

    def adresse(self, ort):
        """Name des Ziels, ohne Namen das Gebiet."""
        ort = list(ort)
        if ort in self.werkstaetten and ort not in self.ziele:
            return "Mechaniker"
        return kurier_orte.ortsname(self.ortsnamen, ort) or gebiet(ort)

    def saetze(self, a, hinweg):
        """Alle Sätze, die gerade passen, gemischt."""
        if hinweg:
            liste = HINWEG[a["typ"]]
        else:
            liste = list(GESPRAECHE[a["typ"]][1])
            if self.dunkel():
                liste = ([t for t in liste if t not in NUR_HELL]
                         + NACHTS.get(a["typ"], []))
        return random.sample(liste, len(liste))

    def plaudern(self, a):
        """Auf jedem Abschnitt zwei Sätze, bei 25 und 65 % des Weges."""
        hinweg = bool(a["rest"]) and a["typ"] in HINWEG
        if not hinweg and a["typ"] not in GESPRAECHE:
            return
        weg = math.dist(self.pos, a["ziel"])
        if a.get("abschnitt", (None,))[0] != a["ziel"]:
            a["abschnitt"] = [a["ziel"], max(1, weg), 0]
        _, start, gesagt = a["abschnitt"]
        if gesagt >= 2 or 1 - weg / start <= (0.25, 0.65)[gesagt]:
            return
        a["abschnitt"][2] += 1
        feld = "hinweg" if hinweg else "saetze"
        if feld not in a:
            a[feld] = self.saetze(a, hinweg)
        satz = next((t for t in a[feld] if gesagt or t not in SPAETER), None)
        if satz:
            a[feld].remove(satz)
            gast = a["gast"]["name"] if a.get("gast") else ""
            self.funke("Zentrale" if hinweg else self.sprecher(a),
                       satz.format(name=gast), "#ffd200")

    def unterwegs(self, a, crashs):
        self.plaudern(a)
        if a["typ"] == "Abschleppdienst" and not a["rest"]:
            if self.tempo * 3.6 > SCHLEPP_TEMPO + 3:
                a["last"] = a.get("last", 0) + a["zeit"] - a.get("uhr", a["zeit"])
                if a["last"] > 6:
                    self.abbrechen("Das Seil ist gerissen! Zu schnell gefahren")
                    return
            a["uhr"] = a["zeit"]
        if a["typ"] == "Krankentransport" and self.zustand() == 0:
            self.abbrechen("Zu wild gefahren, der Sanitäter übernimmt")
            return
        self.rivale_faehrt(a)
        gesagt = a.setdefault("gesagt", set())
        von = self.begleitung(a)
        if a["crashs"] > crashs:
            if a["typ"] == "Heiße Ware":
                self.abbrechen("Prototyp beschädigt, Auftrag verloren")
                self.funke("Unbekannt", "Ein Kratzer. Wir sind fertig.", "#ff5a36")
                return
            if "crash" not in gesagt:
                gesagt.add("crash")
                self.funke(von, "Was war das für ein Knall?!", "#ff5a36")
        if a["soll"] - a["zeit"] < 0.2 * a["soll"] and "zeit" not in gesagt:
            gesagt.add("zeit")
            self.funke(von if von in KUNDEN else "Zentrale",
                       "Beeil dich, die Zeit läuft!", "#ff5a36")
        self.planaenderung(a)

    def nach_blitzer(self, zuviel=0):
        if self.auftrag and self.auftrag["typ"] == "Heiße Ware":
            self.abbrechen("Geblitzt! Der Prototyp ist aufgeflogen")

    def nach_lieferung(self, a, sterne):
        # Ruf im Gebiet
        ort = gebiet(a["ziel"])
        stufe = self.ruf_stufe(ort)
        self.ruf[ort] = self.ruf.get(ort, 0) + round(50 * sterne
                                                     / pro.MAX_STERNE)
        if self.ruf_stufe(ort) > stufe:
            self.neues.append(f"{ort}: Ruf-Stufe {self.ruf_stufe(ort)}")
        # Stammkunde
        kunde = a.get("kunde")
        if kunde:
            liebling, wunsch, _, lob = KUNDEN[kunde]
            erfuellt = {"sanft": a["hart"] < 2 and not a["crashs"],
                        "schnell": a["zeit"] < 0.8 * a["soll"],
                        "heil": not a["crashs"]}[wunsch]
            alt = self.herzen(kunde)
            plus = (1 + (liebling == a["typ"])) if erfuellt else (
                -1 if a["crashs"] else 0)
            self.kunden[kunde] = max(0, self.kunden.get(kunde, 0) + plus)
            self.funke(kunde, lob if erfuellt else
                       f"Na ja. Nächstes Mal: {WUNSCH[wunsch]}.", "#ffd200")
            if self.herzen(kunde) > alt:
                self.neues.append(f"{kunde}: {self.herzen(kunde)} von 5 Herzen")
                dank = kunde + "+"  # Dankeschön gibt es nur einmal
                if self.herzen(kunde) == 5 and dank not in self.kunden:
                    self.kunden[dank] = 1
                    self.konto += 5000
                    self.neues.append(f"Geschenk von {kunde}  +5000 €")
        else:
            self.funke("Zentrale", "Sauber abgeliefert."
                       if sterne == pro.MAX_STERNE else "Angekommen, aber da geht mehr.")
        if a.get("nacht"):
            self.zahlen["nacht"] = self.zahlen.get("nacht", 0) + 1
        # Freunde
        nummer = a.get("rennen")
        if nummer and nummer not in self.rennsieger:
            self.rennsieger[nummer] = "Du"
            self.konto += RENN_PREIS
            self.neues.append(f"Rennen gewonnen!  +{RENN_PREIS} €")
            self.sende("sieg", nummer)
        elif self.mp:
            self.sende("news", a["typ"])
        self.story()
        self.alles_sichern()

    # ---------- Story ----------
    def zaehler(self, name):
        if name == "herzen":
            return sum(self.herzen(k) for k in KUNDEN)
        if name == "ruf":
            return max(map(self.ruf_stufe, GEBIETE))
        return {"level": self.level(), "lizenz": self.stufe,
                "fahrten": self.fahrten, "firma": int(bool(self.firma)),
                "fahrer": len(self.firma["fahrer"]) if self.firma else 0,
                }.get(name, self.zahlen.get(name, 0))

    def story(self):
        if self.kapitel >= len(STORY):
            return
        titel, _, _, _, name, ziel, geld = STORY[self.kapitel]
        if self.zaehler(name) < ziel:
            return
        self.konto += geld
        self.kapitel += 1
        self.neues.append(f"Kapitel geschafft: {titel}  +{geld} €")
        if self.kapitel < len(STORY):
            _, von, text, *_ = STORY[self.kapitel]
            self.funke(von, text, "#c6ff00")
        else:
            self.funke("Chefin Rin", "Jetzt bist du eine Legende.", "#c6ff00")

    def kaufen(self):
        super().kaufen()
        self.story()

    # ---------- Auto, Werkstatt, Tanken ----------
    def paket(self, daten):
        alt, zeit, tank = self.pos, self.letzte_zeit, self.tank
        super().paket(daten)
        if self.tank < tank:  # doppelter oder dreifacher Verbrauch
            self.tank = max(0.0, tank - (tank - self.tank) * self.opt["sprit"])
        p = pro.basis.lies_paket(daten)
        if not p or not p["an"] or not alt or not self.auto or zeit is None:
            return
        weg = math.dist(alt, self.pos)
        if weg > 12 + 0.5 * self.tempo:  # Rückspulen, Schnellreise
            return
        self.beim_mechaniker()
        if not self.werkstaetten or not self.opt["verschleiss"]:
            return
        gas, bremse = daten[315] / 255, daten[316] / 255
        quer = math.hypot(*struct.unpack_from("<f4xf", daten, 20)) > 7
        last = {"Reifen": 1 + 2 * quer, "Öl": 1 + gas,
                "Bremsen": 0.3 + 2.5 * bremse, "Fahrwerk": 1}
        teile = self.zustand_auto()
        for teil, (haelt, _) in TEILE.items():
            vorher = teile[teil]
            teile[teil] = max(0.0, vorher - weg / haelt * last[teil]
                              * self.opt["verschleiss"])
            if vorher >= 0.2 > teile[teil]:
                self.funke("Mechaniker", f"{teil} fast hinüber. Komm zu mir!",
                           "#ff5a36")

    def an_werkstatt(self):
        return bool(self.pos) and any(math.dist(w, self.pos) < 40
                                      for w in self.werkstaetten)

    def kosten_teil(self, teil):
        fehlt = (1 - self.zustand_auto()[teil]) * 100
        return math.ceil(fehlt * TEILE[teil][1])

    def werkstatt_nah(self):
        if not self.werkstaetten or not self.pos:
            return None
        return min(self.werkstaetten, key=lambda w: math.dist(w, self.pos))

    def zur_tankstelle(self):
        """Navigation zur nächsten Tankstelle an oder aus."""
        self.navi_umschalten("Tankstelle", self.station_nah(),
                             "Es sind noch keine Tankstellen gesetzt")

    def zum_mechaniker(self):
        """Navigation zum nächsten Mechaniker an oder aus."""
        self.navi_umschalten("Mechaniker", self.werkstatt_nah(),
                             "Es sind noch keine Mechaniker gesetzt")

    def navi_umschalten(self, name, ort, fehlt):
        if self.schlepp:
            self.meldung = "Erst das Abschleppen beenden"
        elif self.navi and self.navi[0] == name:
            self.navi, self.meldung = None, "Route beendet"
        elif not ort:
            self.meldung = fehlt
        else:
            self.navi = (name, tuple(ort))
            self.meldung = f"Route: {name}"

    def beim_mechaniker(self):
        da = self.an_werkstatt()
        if (self.navi and not self.schlepp
                and math.dist(self.navi[1], self.pos) < 30):
            self.navi = None  # angekommen
        steht = da and self.tempo < 1
        if steht and not getattr(self, "stand", False) and not self.auftrag:
            kosten = sum(map(self.kosten_teil, TEILE))
            self.meldung = (f"Alles warten für {kosten} €: "
                            f"{self.tasten.kappe('schnell')}"
                            if kosten else "Mechaniker: Alles wie neu")
        self.stand = steht

    def warten(self, teile):
        if not self.auto:
            self.meldung = "Setz dich erst ins Auto"
            return
        if not self.an_werkstatt():
            self.meldung = "Dafür musst du zum Mechaniker fahren"
            return
        if self.tempo >= 1:
            self.meldung = "Halte erst beim Mechaniker an"
            return
        kosten = sum(map(self.kosten_teil, teile))
        if not kosten:
            self.meldung = "Alles noch wie neu"
        elif self.konto < kosten:
            self.meldung = f"Dir fehlen {kosten - self.konto} € für die Wartung"
        else:
            self.konto -= kosten
            for teil in teile:
                self.zustand_auto()[teil] = 1.0
            self.meldung = f"Gewartet für {kosten} €"
            self.alles_sichern()

    def spritpreis(self, station):
        """Jede Tankstelle hat täglich einen eigenen Preis (€ je Prozent)."""
        saat = f"{datetime.date.today()}{station[0]:.0f}{station[1]:.0f}"
        return round(random.Random(saat).uniform(0.7, 1.4), 2)

    def reichweite(self):
        """Ungefähre Restkilometer bei normaler Fahrt."""
        spar = 1 - 0.12 * self.upgrades.get("Spartank", 0)
        spar *= self.opt["sprit"] or 1
        return self.tank * glas.REICHWEITE / 1.4 / spar / 1000

    def tanken(self, dt):
        station = self.station_nah()
        if station and self.tank < 1 and math.dist(station, self.pos) < 30:
            preis = self.spritpreis(station)
            if self.tempo >= 1:
                self.meldung = (f"Tankstelle: {self.einheit.spritpreis(preis)}. "
                                "Anhalten!")
            elif self.konto <= 0 and preis:
                self.meldung = "Kein Geld zum Tanken"
            else:
                menge = min(0.2 * dt, 1 - self.tank)
                self.tank += menge
                self.bezahlt = getattr(self, "bezahlt", 0.0) + menge * 100 * preis
                euro = int(self.bezahlt)
                self.bezahlt -= euro
                self.konto = max(0, self.konto - euro)
                self.meldung = (f"Tanke {self.einheit.tank(self.tank)}  "
                                f"({self.einheit.spritpreis(preis)})")
        knapp = bool(self.stationen) and self.tank < 0.2
        if knapp and not getattr(self, "knapp", False):
            self.funke("Bordcomputer", f"Der Sprit reicht noch ca. "
                       f"{self.einheit.km(self.reichweite()):.0f} "
                       f"{self.einheit.weit}.",
                       "#ff5a36")
        self.knapp = knapp

    def an_tankstelle(self):
        station = self.station_nah()
        return bool(station) and math.dist(station, self.pos) < 40

    def kanister_kaufen(self):
        if not self.an_tankstelle():
            self.meldung = "Kanister gibt es nur an der Tankstelle"
        elif self.tempo >= 1:
            self.meldung = "Halte erst an der Zapfsäule an"
        elif self.kanister >= 2:
            self.meldung = "Mehr als 2 Kanister passen nicht rein"
        elif self.konto < KANISTER_PREIS:
            self.meldung = (f"Dir fehlen {KANISTER_PREIS - self.konto} € "
                            "für den Kanister")
        else:
            self.konto -= KANISTER_PREIS
            self.kanister += 1
            self.meldung = f"{self.kanister} Kanister im Kofferraum"

    def kanister_nutzen(self):
        if not self.kanister:
            self.meldung = "Kein Kanister dabei"
        elif self.tempo >= 1.5:
            self.meldung = "Zum Einfüllen musst du anhalten"
        elif self.tank > 0.6:
            self.meldung = "Der Tank ist noch voll genug"
        else:
            self.kanister -= 1
            self.tank += 0.4
            self.meldung = "Kanister eingefüllt, +40 %"

    def f1(self):
        if (not pro.v2.ENTWICKLER and self.kanister and self.stationen
                and self.tank <= 0.05):
            self.kanister_nutzen()
        elif pro.v2.ENTWICKLER:
            super().f1()
        else:
            self.panne()

    # ---------- Nachtschicht ----------
    def nacht_lage(self):
        """(Text für das Menü, darf man die Nachtschicht jetzt starten?)"""
        if self.opt["himmel"] == "hand":
            rest = self.nacht_ende - time.time()
            if rest > 0:
                return f"Läuft noch {math.ceil(rest / 60)} min.", False
            pause = math.ceil((rest + NACHT_PAUSE) / 60)
            return ((f"Ausruhen, wieder in {pause} min.", False) if pause > 0
                    else ("Starte sie, wenn es im Spiel dunkel ist.", True))
        if self.nacht():
            return "Läuft, bis es im Spiel hell wird.", False
        if self.himmel.blind:
            return "Himmel nicht zu sehen. Stell unter Spiel auf „Von Hand“.", False
        return {"nacht": ("Es ist dunkel, du kannst loslegen.", True),
                "tag": ("Im Spiel ist es noch hell.", False)}.get(
            self.himmel.stand, ("Kurier schaut beim Fahren nach dem Himmel.",
                                False))

    def nachtschicht(self):
        text, frei = self.nacht_lage()
        if not frei:
            self.meldung = text
            return
        self.angebote = []
        if self.opt["himmel"] == "hand":
            self.nacht_ende = time.time() + NACHT_DAUER
            dauer = "20 Minuten lang"
        else:
            self.schicht, dauer = True, "Bis zum Sonnenaufgang"
        self.meldung = "Nachtschicht gestartet"
        self.funke("Zentrale", f"Nachtschicht! {dauer} 25 % mehr.", "#8f7bff")

    def himmel_neu(self, stand):
        """Im Spiel ist es gerade hell oder dunkel geworden."""
        if self.opt["himmel"] == "hand":
            return
        if stand == "tag" and self.schicht:
            self.schicht = False
            self.funke("Zentrale", "Die Sonne geht auf. Feierabend, gute Arbeit!",
                       "#ffd200")
        elif stand == "nacht" and self.starter:
            self.funke("Zentrale", f"Es ist dunkel. {self.tasten.kappe('schnell')} "
                       "für die Nachtschicht.", "#8f7bff")
        if not self.auftrag:  # alte Angebote passen nicht mehr zur Tageszeit
            self.angebote = []

    # ---------- Firma ----------
    def firma_rate(self):
        """Einnahmen je Minute."""
        f = self.firma
        return FAHRER_LOHN * len(f["fahrer"]) * (1 + 0.5 * f["fuhrpark"])

    def firma_gruenden(self):
        if self.firma:
            return
        if self.level() < FIRMA_LEVEL:
            self.meldung = f"Eine Firma gibt es ab Level {FIRMA_LEVEL}"
        elif self.konto < FIRMA_PREIS:
            self.meldung = f"Dir fehlen {FIRMA_PREIS - self.konto} € für die Firma"
        else:
            self.konto -= FIRMA_PREIS
            self.firma = {"fahrer": [], "fuhrpark": 0, "kasse": 0.0,
                          "zeit": time.time()}
            self.neues.append("Deine Firma ist gegründet!")
            self.story()
            self.alles_sichern()

    def preis_fahrer(self):
        return 40000 * (len(self.firma["fahrer"]) + 1)

    def preis_fuhrpark(self):
        return 50000 * (self.firma["fuhrpark"] + 1)

    def einstellen(self):
        f = self.firma
        if not f or len(f["fahrer"]) >= MAX_FAHRER:
            return
        if self.konto < self.preis_fahrer():
            self.meldung = f"Ein Fahrer kostet {self.preis_fahrer()} €"
            return
        self.firma_tick()
        self.konto -= self.preis_fahrer()
        name = random.choice([n for n in FAHRER if n not in f["fahrer"]])
        f["fahrer"].append(name)
        self.funke(name, "Danke für den Job, Chef!", "#c6ff00")
        self.story()
        self.alles_sichern()

    def fuhrpark_ausbauen(self):
        f = self.firma
        if not f or f["fuhrpark"] >= MAX_FUHRPARK:
            return
        if self.konto < self.preis_fuhrpark():
            self.meldung = (f"Dir fehlen {self.preis_fuhrpark() - self.konto} € "
                            "für den Fuhrpark")
            return
        self.firma_tick()
        self.konto -= self.preis_fuhrpark()
        f["fuhrpark"] += 1
        self.meldung = f"Fuhrpark jetzt Stufe {f['fuhrpark']}"
        self.alles_sichern()

    def firma_tick(self):
        f = self.firma
        if not f:
            return
        jetzt = time.time()
        minuten = min(KASSE_MINUTEN, max(0, (jetzt - f["zeit"]) / 60))
        f["zeit"] = jetzt
        rate = self.firma_rate()
        voll = rate * KASSE_MINUTEN
        f["kasse"] = max(f["kasse"], min(voll, f["kasse"] + minuten * rate))
        if f["fahrer"] and jetzt > self.fahrerfunk:
            self.fahrerfunk = jetzt + random.uniform(400, 900)
            self.funke(random.choice(f["fahrer"]), random.choice([
                "Lieferung erledigt, Chef!", "Stau in Tokyo City, dauert kurz.",
                "Kunde war super zufrieden.", "Mache kurz Pause am Meer."]))

    def kasse_leeren(self):
        if self.firma and self.firma["kasse"] >= 1:
            geld = int(self.firma["kasse"])
            self.firma["kasse"] -= geld
            self.konto += geld
            self.meldung = f"{geld} € aus der Firma geholt"
            self.alles_sichern()

    # ---------- Orte setzen (Entwickler) ----------
    def werkstatt_setzen(self):
        if not pro.v2.ENTWICKLER or not self.pos:
            return
        alt = min(self.werkstaetten, key=lambda w: math.dist(w, self.pos),
                  default=None)
        if alt and math.dist(alt, self.pos) >= 80:
            alt = None
        if alt and self.hierher(alt):
            self.meldung = "Mechaniker genau hierher verschoben"
        elif alt:
            self.werkstaetten.remove(alt)
            self.meldung = f"Mechaniker gelöscht, noch {len(self.werkstaetten)}"
        else:
            self.werkstaetten.append([round(self.pos[0], 1), round(self.pos[1], 1)])
            self.meldung = f"Mechaniker {len(self.werkstaetten)} gespeichert"
        pro.schreibe(WERKSTAETTEN, self.werkstaetten)

    # ---------- Freunde ----------
    def sende(self, art, wert="", an="*", ort=None):
        if self.mp:
            self.mp.ereignis(art, wert, an, ort or self.pos)

    def phrase(self, nummer):
        jetzt = time.time()
        if not self.mp or jetzt - self.sendezeit < 1:
            return
        self.sendezeit = jetzt
        self.sende("phrase", nummer)
        self.funke("Du", PHRASEN[nummer], "#ffffff")

    def schenken(self, spieler):
        if self.konto < GESCHENK:
            self.meldung = f"Dir fehlen {GESCHENK - self.konto} € für das Geschenk"
        elif self.mp and time.time() - self.sendezeit > 1:
            self.sendezeit = time.time()
            self.konto -= GESCHENK
            self.sende("geld", GESCHENK, spieler)
            self.meldung = f"{GESCHENK} € verschenkt"

    def sprit_geben(self, spieler):
        s = self.mp.andere.get(spieler) if self.mp else None
        if not s or not self.pos:
            return
        if math.dist((s["x"], s["z"]), self.pos) > 60:
            self.meldung = f"Fahr näher an {s['name']} heran"
        elif self.tank < 0.35:
            self.meldung = "Du hast selbst zu wenig Sprit"
        elif self.hilferufe.pop(spieler, None):
            self.tank -= 0.25
            self.konto += 150
            self.xp += 100
            self.sende("sprit", 25, spieler)
            self.meldung = "Geholfen!  +150 €  +100 XP"

    def rennen_starten(self):
        """Alle Freunde im Umkreis von 300 m bekommen dasselbe Ziel."""
        if not self.mp or not self.pos or not self.starter:
            return
        weit = self.rennziele()
        if self.auftrag or not weit:
            self.meldung = ("Erst den Auftrag beenden" if self.auftrag
                            else self.kein_ziel())
            return
        self.rennen_nr += 1
        nummer = f"{self.mp.ich}{self.rennen_nr}"
        ziel = random.choice(weit)
        self.ins_rennen(nummer, ziel)
        if self.auftrag:
            self.sende("rennen", nummer, ort=ziel)

    def rennziele(self):
        """Ziele für ein kurzes Rennen, leer = hier geht keins."""
        return self.ziele_ab(self.pos, RENN_ZEIT, RENN_AB) if self.pos else []

    # ---------- Solo: Rennen gegen einen Rivalen ----------
    def solo_rennen(self):
        if not self.pos or not self.starter:
            self.meldung = "Fahr erst kurz los"
            return
        weit = self.rennziele()
        if self.auftrag or self.schlepp or not weit:
            self.meldung = (self.kein_ziel() if not weit
                            else "Erst den Auftrag beenden")
            return
        self.rennen_nr += 1
        nummer = f"solo{self.rennen_nr}"
        self.rennsieger.pop(nummer, None)
        self.ins_rennen(nummer, random.choice(weit))
        if not self.auftrag:
            return
        self.plane()  # der Rivale fährt dieselbe Route
        weg = [self.pos, *self.route, tuple(self.auftrag["ziel"])]
        laenge = sum(math.dist(a, b) for a, b in zip(weg, weg[1:]))
        umweg = 1 if self.route else pro.UMWEG
        name = random.choice(RIVALEN)
        self.rivale = {"name": name, "weg": weg, "laenge": laenge,
                       "nr": nummer, "pos": self.pos,
                       "tempo": self.soll_tempo() * random.uniform(0.85, 1.15)
                       / umweg}
        self.funke(name, "Du willst gegen mich fahren? Süß.", "#ff5a36")

    def rivale_faehrt(self, a):
        """Position aus der Auftragszeit, steht also bei Pause auch still."""
        r = self.rivale
        if not r or a.get("rennen") != r["nr"]:
            self.rivale = None
            return
        rest = a["zeit"] * r["tempo"]
        if rest >= r["laenge"]:
            r["pos"] = r["weg"][-1]
            if r["nr"] not in self.rennsieger:
                self.rennsieger[r["nr"]] = r["name"]
                self.funke(r["name"], "Erster! Versuch es morgen nochmal.",
                           "#ff5a36")
            return
        for von, bis in zip(r["weg"], r["weg"][1:]):
            stueck = math.dist(von, bis)
            if rest <= stueck:
                t = rest / stueck if stueck else 0
                r["pos"] = (von[0] + (bis[0] - von[0]) * t,
                            von[1] + (bis[1] - von[1]) * t)
                return
            rest -= stueck

    def liegt_vorn(self):
        ziel = self.auftrag["ziel"]
        return math.dist(self.pos, ziel) <= math.dist(self.rivale["pos"], ziel)

    # ---------- Panne: Solo sofort Goro, sonst erst die Freunde ----------
    def braucht_hilfe(self):
        leer = (self.stationen and self.opt["sprit"] and self.tank <= 0.1)
        return bool(leer or self.abzug_auto())

    def panne(self):
        if self.helfer or self.ruf_ende:
            self.helfer, self.ruf_ende = None, 0.0
            self.meldung = "Hilfe abbestellt"
        elif not self.braucht_hilfe():
            self.meldung = "Dein Auto fährt noch gut"
        elif self.mp and self.mp.andere and not self.auftrag and not self.schlepp:
            self.abschlepper_rufen()
            self.ruf_ende = time.time() + FREUNDE_WARTEN
        else:
            self.goro_rufen()

    def goro_rufen(self):
        self.ruf_ende = 0.0
        self.helfer = {"rest": float(HELFER_WARTEN)}
        self.funke(HELFER, "Bin gleich da. Halt an und warte kurz!", "#ffc24a")

    def helfer_tick(self, jetzt, dt):
        if self.ruf_ende and self.schlepp:
            self.ruf_ende = 0.0
        elif self.ruf_ende and jetzt > self.ruf_ende:
            self.goro_rufen()  # kein Freund hat Zeit
        if not self.helfer or self.tempo >= 1.5:
            return
        self.helfer["rest"] -= dt
        if self.helfer["rest"] > 0:
            return
        self.helfer = None
        preis = min(self.konto, HELFER_PREIS)  # scheitert nie am Geld
        self.konto -= preis
        self.tank = max(self.tank, 0.4)
        teile = self.zustand_auto()
        for teil in teile:  # Notreparatur, richtig geht nur beim Mechaniker
            teile[teil] = max(teile[teil], 0.4)
        self.funke(HELFER, "Läuft wieder! Fahr bald zum Mechaniker."
                   if preis else "Läuft wieder. Geht heute aufs Haus!", "#ffc24a")
        self.meldung = (f"Pannenhilfe: {preis} €" if preis
                        else "Pannenhilfe geht aufs Haus")
        self.alles_sichern()

    def solo_tick(self):
        """Tagesziele für Einzelspieler, statt der Teamziele."""
        neu, self.gezaehlt = self.verdient - self.gezaehlt, self.verdient
        heute = datetime.date.today().isoformat()
        if self.solo_tag.get("datum") != heute:
            self.solo_tag = {"datum": heute, "stufe": 0, "geld": 0}
        if not self.solo:
            return
        self.solo_tag["geld"] += max(0, neu)
        stufe = self.solo_tag["stufe"]
        if (stufe < len(SOLOZIELE)
                and self.solo_tag["geld"] >= SOLOZIELE[stufe][0]):
            self.solo_tag["stufe"] += 1
            self.konto += SOLOZIELE[stufe][1]
            self.neues.append(f"Tagesziel erreicht!  +{SOLOZIELE[stufe][1]} €")

    def ins_rennen(self, nummer, ziel, typ="Rennen"):
        if self.auftrag or self.schlepp or not self.starter or not self.pos:
            return
        self.angebote = [self.angebot(typ, [list(ziel)])]
        self.wahl = 0
        self.annehmen()
        if self.auftrag:
            self.auftrag["rennen"] = nummer
        else:
            self.angebote = []

    def post(self, spieler, e):
        """Ein Ereignis von einem Freund verarbeiten."""
        name, art, wert, ort = spieler["name"], e["art"], e["wert"], e["ort"]
        nah = self.pos and math.dist((spieler["x"], spieler["z"]), self.pos) < 300
        if art == "phrase" and isinstance(wert, int) and 0 <= wert < len(PHRASEN):
            self.funke(name, PHRASEN[wert], "#35e0ff")
            if PHRASEN[wert] == "Treffen hier":
                self.treffen = (name, ort, time.time() + 90)
                if not self.auftrag and not self.schlepp:
                    self.navi = (f"TREFFEN MIT {name.upper()}", tuple(ort))
            elif PHRASEN[wert] == "Brauche Sprit":
                self.hilferufe[spieler["id"]] = (name, time.time() + 180)
        elif art == "geld" and isinstance(wert, int) and 0 < wert <= GESCHENK:
            self.konto += wert
            self.neues.append(f"{name} schenkt dir {wert} €")
        elif art == "sprit":
            self.tank = min(1.0, self.tank + 0.25)
            self.funke(name, "Hier, etwas Sprit für dich!")
        elif art == "news" and wert in pro.JOBS:
            self.funke(name, f"{wert} geliefert!")
        elif art == "rennen" and nah:
            self.funke(name, "Rennen! Wer zuerst da ist, gewinnt.", "#ff5a36")
            self.ins_rennen(str(wert), ort)
        elif art in ("panne", "helfe", "abgemacht", "seil", "schlepp_ok",
                     "schlepp_aus"):
            self.schlepp_post(spieler, art, ort)
        elif art == "sieg" and str(wert) not in self.rennsieger:
            self.rennsieger[str(wert)] = name
            if self.auftrag and self.auftrag.get("rennen") == str(wert):
                self.funke(name, "Erster! Fahr zu Ende, es gibt noch Lohn.")

    # ---------- Abschleppen: ein Spieler zieht den anderen ----------
    def abschlepper_rufen(self):
        if not self.mp or not self.pos:
            return
        if self.auftrag or self.schlepp:
            self.meldung = "Erst den Auftrag beenden"
        elif time.time() - self.sendezeit > 1:
            self.sendezeit = time.time()
            self.sende("panne")
            self.wartet_bis = time.time() + 180
            self.meldung = "Abschlepper gerufen. Bleib stehen!"

    def abschleppen(self, spieler):
        """Dem Freund mit der Panne Hilfe anbieten."""
        if self.auftrag or self.schlepp:
            self.meldung = "Erst den Auftrag beenden"
        elif self.schlepprufe.pop(spieler, None):
            self.sende("helfe", "", spieler)
            self.meldung = "Hilfe angeboten"

    def schlepp_post(self, spieler, art, ort):
        nr, name, s = spieler["id"], spieler["name"], self.schlepp
        if art == "panne":
            self.schlepprufe[nr] = (name, time.time() + 180)
            self.funke(name, "Panne! Kann mich jemand abschleppen?", "#ff5a36")
        elif art == "helfe":  # nur der erste Helfer bekommt den Job
            if (not s and not self.auftrag
                    and time.time() < getattr(self, "wartet_bis", 0)):
                self.wartet_bis = 0
                self.schlepp = {"rolle": "panne", "partner": nr, "name": name,
                                "phase": "warten", "last": 0.0}
                self.angebote, self.navi = [], None
                self.sende("abgemacht", "", nr)
                self.funke(name, "Bin unterwegs, bleib wo du bist!")
        elif art == "abgemacht" and not s and not self.auftrag:
            self.schlepp = {"rolle": "helfer", "partner": nr, "name": name,
                            "phase": "hin", "last": 0.0}
            self.angebote = []
            self.navi = (f"Zu {name}", (spieler["x"], spieler["z"]))
            self.funke(name, "Danke! Ich warte hier auf dich.")
        elif s and s["partner"] == nr:
            if art == "seil" and s["rolle"] == "panne":
                s["phase"] = "zug"
                self.navi = (f"Hinter {name} her", tuple(ort))
                self.funke(name, "Seil ist dran. Bleib dicht hinter mir!")
            elif art == "schlepp_ok":
                self.schlepp = self.navi = None
                self.autos[str(self.auto)] = {teil: 1.0 for teil in TEILE}
                self.tank = max(self.tank, 0.3)
                self.neues.append("Auto wieder flott, danke " + name + "!")
            elif art == "schlepp_aus":
                self.schlepp_ende("Abschleppen vorbei")

    def schlepp_ende(self, grund, melden=False):
        if melden and self.schlepp:
            self.sende("schlepp_aus", "", self.schlepp["partner"])
        self.schlepp = self.navi = None
        self.meldung = grund

    def schleppen(self, dt):
        """Der Helfer entscheidet, der andere bekommt das Ergebnis."""
        s = self.schlepp
        partner = self.mp.andere.get(s["partner"])
        if not partner:
            self.schlepp_ende("Verbindung zum Freund verloren")
            return
        ort = (partner["x"], partner["z"])
        s["weg"] = math.dist(ort, self.pos)
        if s["rolle"] == "panne":
            return
        if s["phase"] == "hin":
            if math.dist(ort, self.navi[1]) > 50:  # nicht ständig neu planen
                self.navi = (self.navi[0], ort)
            if s["weg"] < 30 and self.tempo < 1.5:
                ziel = self.werkstatt_nah()
                if not ziel or math.dist(ziel, self.pos) < 200:
                    weit = [z for z in self.ziele
                            if math.dist(z, self.pos) >= 500]
                    ziel = min(weit, key=lambda z: math.dist(z, self.pos),
                               default=None)
                if not ziel:
                    self.schlepp_ende("Zum Abschleppen ist kein Ziel in der Nähe", True)
                    return
                s.update(phase="zug", km=math.dist(ziel, self.pos) / 1000)
                self.navi = ("Abschleppen", tuple(ziel))
                self.sende("seil", "", s["partner"], ziel)
                self.funke("Du", "Seil ist dran, los geht's. Schön langsam!",
                           "#ffffff")
            return
        zu_viel = (s["weg"] > SEIL_WARNUNG) + (self.tempo * 3.6 > SCHLEPP_TEMPO)
        s["last"] = max(0.0, s["last"] + (dt * zu_viel if zu_viel else -dt / 2))
        if s["last"] > 6 or s["weg"] > SEIL_MAX:
            self.schlepp_ende("Das Seil ist gerissen!", True)
        elif (math.dist(self.pos, self.navi[1]) < 40 and self.tempo < 1.5
              and s["weg"] < SEIL_WARNUNG):
            self.sende("schlepp_ok", "", s["partner"])
            self.schlepp = self.navi = None
            if time.time() >= self.schlepp_frei:
                self.schlepp_frei = time.time() + SCHLEPP_PAUSE
                geld = round(SCHLEPP_LOHN + s["km"] * SCHLEPP_KM)
                self.konto += geld
                self.verdient += geld
                self.xp += 250
                self.neues.append(f"{s['name']} abgeschleppt  +{geld} €")
            else:
                self.neues.append(f"{s['name']} abgeschleppt!")
            self.zahlen["schlepp"] = self.zahlen.get("schlepp", 0) + 1
            self.alles_sichern()

    def freunde_tick(self, jetzt, dt):
        netz = self.mp
        if not netz:
            if self.schlepp:
                self.schlepp_ende("Abschleppen vorbei")
            return
        netz.tick(self)
        while netz.eingang:
            self.post(*netz.eingang.popleft())
        if self.treffen and jetzt > self.treffen[2]:
            self.treffen = None
        self.hilferufe = {i: h for i, h in self.hilferufe.items()
                          if h[1] > jetzt and i in netz.andere}
        self.schlepprufe = {i: h for i, h in self.schlepprufe.items()
                            if h[1] > jetzt and i in netz.andere}
        if self.schlepp and self.pos:
            self.schleppen(dt)
        if self.auftrag and self.pos:
            mit = any(math.dist((s["x"], s["z"]), self.pos) < 200
                      for s in netz.andere.values())
            feld = "mit" if mit else "allein"
            self.auftrag[feld] = self.auftrag.get(feld, 0) + dt
        heute = datetime.date.today().isoformat()
        if self.team.get("datum") != heute:
            self.team = {"datum": heute, "stufe": 0}
        stufe = self.team["stufe"]
        if (netz.andere and stufe < len(TEAMZIELE)
                and self.teamgeld() >= TEAMZIELE[stufe][0]):
            self.team["stufe"] += 1
            self.konto += TEAMZIELE[stufe][1]
            self.neues.append(f"Teamziel erreicht!  +{TEAMZIELE[stufe][1]} €")

    def teamgeld(self):
        return sum(e[1] for e in self.mp.rangliste(self))

    # ---------- Läuft ständig mit ----------
    def puls(self, jetzt):
        dt = min(1.0, max(0.0, jetzt - self.puls_zeit))
        self.puls_zeit = jetzt
        self.freunde_tick(jetzt, dt)
        self.helfer_tick(jetzt, dt)
        self.solo_tick()
        if self.funk_jetzt and jetzt - self.funk_jetzt[3] > 5:
            self.funk_jetzt = None
        if not self.funk_jetzt and self.funk:
            self.funk_jetzt = (*self.funk.popleft(), jetzt)
        if jetzt - self.zone_zeit > 2:
            self.zone_zeit = jetzt
            self.firma_tick()
            self.story()
            if self.pos:
                ort = gebiet(self.pos)
                # erst ein Stück hinter der Grenze wechseln, sonst flackert es
                if self.zone is None or (ort != self.zone and kurier_orte.abstand(
                        self.zone, self.pos) > GRENZE_WEIT):
                    self.zone, self.zone_neu = ort, jetzt
