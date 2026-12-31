"""Startbild mit Solo und Multiplayer, Freunde, Raumcode und Textfelder."""
import ipaddress
import re
import time

import kurier_laden as laden
import kurier_leben as leben
import kurier_menu as km
import kurier_mp
import kurier_raum
import kurier_stil as stil
from horizon_menue import LINKS, OBEN, RECHTS, UNTEN
from kurier_stil import SCHWARZ, euro, gross

pro = km.pro
NETZDATEI = pro.KALIB.with_name("kurier_netz.json")
# Textfeld -> höchstens so viele Zeichen
LAENGE = {"name": 14, "ip": 15, "code": 6, "raum": 14, "auto": 18}


class Online:
    """Ergänzt die Klasse Design."""

    def __init__(self):
        super().__init__()
        self.netzdaten = {"name": "Spieler", "ip": "", "code": "", "raum": "",
                          **pro.lies(NETZDATEI, {})}
        self.netz_text = ""
        self.ip = ""
        self.wagen = None  # Auto, das gerade einen Namen bekommt
        self.feld_seit = 0.0
        self.sperre = 0.0  # bis dahin zählen Enter und Esc nicht nochmal

    @property
    def netz(self):  # Multiplayer (kurier_mp.Netz) gehört dem Spiel
        return self.spiel.mp

    @netz.setter
    def netz(self, wert):
        self.spiel.mp = wert

    # ---------- Textfelder ----------
    def tippen(self, feld):
        self.feld, self.feld_seit = feld, time.time()

    def tippen_fertig(self):
        """Enter oder Esc im Textfeld."""
        if time.time() - self.feld_seit > 0.25:
            self.feld, self.sperre = None, time.time() + 0.3
            self.ton("ok")

    def tippe(self, zeichen):
        """Taste für das aktive Textfeld ("<" = löschen)."""
        alt = self.netzdaten[self.feld]
        if zeichen == "<":
            neu = alt[:-1]
        else:
            neu = alt + "".join(z for z in zeichen if z.isprintable())
        neu = neu.upper() if self.feld in ("code", "raum") else neu
        self.netzdaten[self.feld] = neu[:LAENGE[self.feld]]
        if self.feld == "auto":
            self.spiel.auto_benennen(self.wagen, self.netzdaten["auto"])

    def eingabe_text(self, feld):
        """Inhalt vom Textfeld, beim Tippen mit blinkendem Strich."""
        strich = self.feld == feld and int(time.time() * 2) % 2
        return self.netzdaten[feld] + ("|" if strich else "")

    def eingabe(self, t, feld, titel, x, y, b, hilfe=""):
        aktiv = self.feld == feld
        with self.kachel(t, x, y, b, 82, lambda: self.tippen(feld), "feld", 4,
                         name=f"feld_{feld}", tut="Schreiben", hilfe=hilfe):
            if aktiv:
                t.rect(x, y + 76, b, 6, "akzent")
            t.text(x + 22, y + 24, titel, 18, "akzent" if aktiv else "grau")
            t.text(x + 22, y + 53, self.eingabe_text(feld), 28, art="fett")

    # ---------- Verbinden ----------
    def verbinden(self, hosten):
        n = self.netzdaten
        self.trennen()
        try:
            if hosten:
                self.netz = kurier_mp.Netz(n["name"].strip())
            else:
                ip = str(ipaddress.IPv4Address(n["ip"].strip()))
                if len(n["code"]) != 6:
                    self.netz_text = "Der Code hat 6 Zeichen"
                    return
                self.netz = kurier_mp.Netz(n["name"].strip(), n["code"], ip)
        except ValueError:
            self.netz_text = "Die IP sieht falsch aus, z. B. 192.168.178.20"
        except OSError as fehler:
            self.netz_text = f"Geht nicht: {fehler}"[:60]
        else:
            self.ip = kurier_mp.eigene_ip() if hosten else ""
            pro.schreibe(NETZDATEI, n)

    # im Hauptprogramm mit der Windows-Zwischenablage verbunden
    @staticmethod
    def kopieren(text):
        pass

    @staticmethod
    def einfuegen():
        return ""

    def raum_oeffnen(self, code=None):
        """Ohne Code: neuer Raum. Mit Code: einem Freund beitreten."""
        self.trennen()
        try:
            self.netz = kurier_raum.RaumNetz(self.netzdaten["name"].strip(), code)
            pro.schreibe(NETZDATEI, self.netzdaten)
        except ValueError as fehler:
            self.netz_text = str(fehler)

    def raum_beitreten(self):
        self.raum_oeffnen(self.netzdaten["raum"] or "-")

    def raum_einfuegen(self):
        """Raumcode aus der Zwischenablage ins Feld übernehmen."""
        fund = re.search(r"[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}",
                         str(self.einfuegen())[:5000].upper())
        if fund:
            self.netzdaten["raum"], self.netz_text = fund[0], ""
        else:
            self.netz_text = "Kein Raumcode in der Zwischenablage"

    def code_kopieren(self):
        self.kopieren(self.netz.raum)
        self.netz_text = "Kopiert! Schick ihn deinem Freund"

    def trennen(self):
        if self.netz:
            self.netz.schliessen()
        self.netz, self.netz_text = None, ""

    def netz_lage(self):
        """Ein Satz zum Stand der Verbindung."""
        n = self.netz
        if n.raum:
            return n.zustand()
        return ("Verbunden" if n.andere else "Warte auf Freunde" if n.host
                else "Suche den Host …")

    # ---------- Seite Multiplayer ----------
    def multiplayer(self, t):
        (self.verbunden if self.netz else self.nicht_verbunden)(t)

    def nicht_verbunden(self, t):
        b, h, n = 713, UNTEN - OBEN, self.netzdaten
        rechts = LINKS + b + 14
        for x, titel, bild in ((LINKS, "Über das Internet", "internet"),
                               (rechts, "Im selben WLAN", "wlan")):
            with self.kachel(t, x, OBEN, b, h):
                t.symbol(bild, x + 52, OBEN + 50, 44, "akzent")
                t.text(x + 88, OBEN + 50, gross(titel), 32, art="titel")
        x, breit = LINKS + 30, b - 60
        self.eingabe(t, "name", "Dein Name", x, OBEN + 92, breit)
        self.knopf(t, x, OBEN + 188, breit, "Raum eröffnen", self.raum_oeffnen,
                   h=64, art="akzent", symbol="plus",
                   hilfe="Du bekommst einen Code für deine Freunde.")
        t.text(x, OBEN + 288, "Oder einem Raum beitreten", 21, "grau")
        self.eingabe(t, "raum", "Raumcode", x, OBEN + 312, breit)
        halb = (breit - 14) / 2
        self.knopf(t, x, OBEN + 408, halb, "Code einfügen", self.raum_einfuegen,
                   h=60, symbol="kopieren", hilfe="Holt den Code aus der "
                   "Zwischenablage.")
        self.knopf(t, x + halb + 14, OBEN + 408, halb, "Beitreten",
                   self.raum_beitreten, bool(n["raum"]), 60, symbol="tuer")
        if self.netz_text:
            t.text(x, OBEN + 508, self.netz_text, 22, "rot", art="fett",
                   platz=breit)
        t.symbol("schild", x + 14, OBEN + 554, 28, "gruen")
        t.text(x + 38, OBEN + 554, "Freunde sehen deine IP-Adresse nicht.", 21,
               art="fett")
        t.text(x + 38, OBEN + 586, "Wer den Code hat, sieht deine Position im "
               "Spiel.", 20, "grau")
        x = rechts + 30
        self.knopf(t, x, OBEN + 92, breit, "Spiel hosten",
                   lambda: self.verbinden(True), h=82, symbol="wlan",
                   hilfe="Die anderen geben dann deine IP und den Code ein.")
        t.text(x, OBEN + 214, "Oder mitspielen", 21, "grau")
        self.eingabe(t, "ip", "IP vom Host", x, OBEN + 238, breit)
        self.eingabe(t, "code", "Code", x, OBEN + 334, breit)
        self.knopf(t, x, OBEN + 430, breit, "Beitreten",
                   lambda: self.verbinden(False), bool(n["ip"] and n["code"]),
                   64, symbol="tuer")
        t.text(x, OBEN + 554, "Schneller, aber nur im eigenen Netzwerk.", 20,
               "grau")

    def verbunden(self, t):
        n, s, b = self.netz, self.spiel, 640
        with self.kachel(t, LINKS, OBEN, b, 232, farbe=None):
            self.bunt(t, LINKS, OBEN, b, 232, "akzent")
            self.held(t, "DJ Mika", LINKS + b + 4, OBEN + 232, 250)
            if n.raum:
                t.text(LINKS + 28, OBEN + 42, "Dein Raum" if n.host else
                       "Raum vom Freund", 22, "auf_akzent")
                t.text(LINKS + 26, OBEN + 96, n.raum, 46, "auf_akzent",
                       art="zahl")
            elif n.host:
                self.ip = self.ip or kurier_mp.eigene_ip()
                t.text(LINKS + 28, OBEN + 42, "Gib deinen Freunden im WLAN", 22,
                       "auf_akzent")
                t.text(LINKS + 26, OBEN + 96, self.ip, 44, "auf_akzent",
                       art="zahl")
                t.text(LINKS + 26, OBEN + 152, f"Code {n.code}", 44,
                       "auf_akzent", art="zahl")
            else:
                t.text(LINKS + 26, OBEN + 96, gross(self.netz_lage()), 40,
                       "auf_akzent", art="titel", platz=400)
            if n.raum:
                t.text(LINKS + 28, OBEN + 142, self.netz_text or self.netz_lage(),
                       20, "auf_akzent", platz=400)
        if n.raum:
            self.knopf(t, LINKS + 26, OBEN + 170, 250, "Code kopieren",
                       self.code_kopieren, h=46, art="hell", symbol="kopieren")
        self.sprueche(t, LINKS, OBEN + 246, b, 222)
        self.gemeinsam(t, LINKS, OBEN + 482, b, UNTEN - OBEN - 482)
        self.rangliste_seite(t, LINKS + b + 14, OBEN, RECHTS - LINKS - b - 14,
                             UNTEN - OBEN - 142)
        self.teamziel(t, LINKS + b + 14, UNTEN - 128, RECHTS - LINKS - b - 14,
                      128)

    def sprueche(self, t, x, y, b, h):
        zeilen = (len(leben.PHRASEN) + 1) // 2
        hoch, breit = (h - (zeilen - 1) * 8) / zeilen, (b - 8) / 2
        for i, text in enumerate(leben.PHRASEN):
            links, oben = x + i % 2 * (breit + 8), y + i // 2 * (hoch + 8)
            with self.kachel(t, links, oben, breit, hoch,
                             lambda i=i: self.spiel.phrase(i), r=4, tut="Senden",
                             hilfe="Alle Freunde sehen den Spruch im Spiel."):
                t.symbol("spruch", links + 30, oben + hoch / 2, 24, "akzent")
                t.text(links + 54, oben + hoch / 2, text, 20, art="fett",
                       platz=breit - 70)

    def gemeinsam(self, t, x, y, b, h):
        s = self.spiel
        frei = not s.auftrag and not s.schlepp
        hoch, breit = (h - 10) / 2, (b - 2 * 10) / 3
        for i, (wort, bild, aktion) in enumerate((
                ("Rennen", "rennen", s.rennen_starten),
                ("Konvoi", "konvoi", s.konvoi_starten),
                ("Räuberjagd", "jagd", s.jagd_starten))):
            self.knopf(t, x + i * (breit + 10), y, breit, wort, aktion,
                       frei and not s.jagd, hoch, symbol=bild, tut="Starten")
        halb = (b - 10) / 2
        self.knopf(t, x, y + hoch + 10, halb, "Abschlepper", s.panne
                   if s.braucht_hilfe() else s.abschlepper_rufen, frei, hoch,
                   symbol="abschleppdienst", tut="Rufen")
        self.knopf(t, x + halb + 10, y + hoch + 10, halb, "Trennen",
                   self.trennen, h=hoch, symbol="kreuz", tut="Trennen")

    def rangliste_seite(self, t, x, y, b, h):
        n, s = self.netz, self.spiel
        with self.kachel(t, x, y, b, h):
            t.text(x + 28, y + 42, "RANGLISTE", 29, art="titel")
        for i, (name, geld, level, ton, ich, nr) in enumerate(
                n.rangliste(s)[:7]):
            oben = y + 96 + i * 55
            if ich:
                t.rect(x + 14, oben - 25, b - 28, 50, "feld", r=4)
            t.text(x + 42, oben, i + 1, 26, "gold" if not i else "matt", "m",
                   "zahl")
            t.kreis(x + 74, oben, 7, "tinte" if ich else ton)
            t.text(x + 94, oben - 9, name, 22, art="fett", platz=190)
            nummer = s.titel if ich else n.andere.get(nr, {}).get("titel", 0)
            titel = laden.TITEL[min(nummer, len(laden.TITEL) - 1)][0]
            t.text(x + 94, oben + 14, f"{titel}, Level {level}", 15, "grau",
                   platz=230)
            t.text(x + b - 206, oben, euro(geld), 23, anker="r", art="zahl")
            if ich:
                continue
            if nr in s.schlepprufe:
                text, aktion = "Ziehen", lambda k=nr: s.abschleppen(k)
            elif nr in s.hilferufe:
                text, aktion = "Sprit geben", lambda k=nr: s.sprit_geben(k)
            else:
                text = f"{leben.GESCHENK} € geben"
                aktion = lambda k=nr: s.schenken(k)
            self.knopf(t, x + b - 186, oben - 20, 160, text, aktion, h=40,
                       name=f"freund{nr}", tut="Geben")

    def teamziel(self, t, x, y, b, h):
        s = self.spiel
        stufe = s.team.get("stufe", 0)
        with self.kachel(t, x, y, b, h):
            if stufe >= len(leben.TEAMZIELE):
                t.text(x + 28, y + h / 2, "Alle Teamziele geschafft", 25,
                       "gruen", art="fett")
                return
            ziel, lohn = leben.TEAMZIELE[stufe]
            geld = s.teamgeld()
            t.text(x + 28, y + 34, f"Teamziel: {euro(lohn)} für alle", 23,
                   art="fett")
            t.text(x + b - 28, y + 34, f"{euro(geld)} von {euro(ziel)}", 20,
                   "grau", "r")
            self.balken(t, x + 28, y + 58, b - 56, geld / ziel, h=14)
            t.text(x + 28, y + 98, "Fahrt ihr in der Kolonne, gibt es 10 % mehr "
                   "Lohn.", 19, "grau")

    # ---------- Startbild ----------
    def modus_zeigen(self):
        """Startbildschirm mit den zwei Modi."""
        self.offen, self.offen_seit, self.zu_seit = True, time.time(), None
        self.wahl, self.frage, self.pfad = True, None, []
        self.neue_seite(0)
        self.fokus = "solo" if self.spiel.solo else "mp"

    def modus_waehlen(self, modus):
        self.spiel.opt["modus"] = modus
        pro.schreibe(km.DATEI, self.spiel.opt)
        if modus == "solo":
            self.trennen()
            self.schliessen()  # gleich losfahren
            return
        self.wahl = False
        self.reiter = self.REITER.index("Online")
        self.oeffnen("Multiplayer")

    def startbild(self, t, breit, hoch):
        s = self.spiel
        dunkel = stil.auf(t.farbe("auf")[0]) == SCHWARZ
        rein = stil.sanft((self.jetzt - self.seit) / 0.4)
        with t.ebene(80, 200, 0.96 + 0.04 * rein, dx=-40 * (1 - rein),
                     alpha=rein):
            t.bild("logo_dunkel" if dunkel else "logo_hell", 62, 128, 590)
            t.text(88, 306, "Dein Lieferdienst in Japan.", 34, "auf", art="fett")
            t.absatz(88, 362, "Fahr Aufträge, gewinne Stammkunden und bau dir "
                     "deine eigene Firma auf.", 25, 500, "auf_leise")
            self.level_zeichen(t, 128, 560, 88)
            t.text(188, 540, self.netzdaten["name"], 28, "auf", art="fett")
            t.text(188, 576, f"{self.titel_name()}, {euro(s.konto)}", 22,
                   "auf_leise")
            t.text(88, 700, "Inoffizielles Fanprojekt. Kurier liest nur die "
                   "Telemetrie, die", 17, "auf_leise")
            t.text(88, 726, "Forza selbst verschickt, und verändert das Spiel "
                   "nicht.", 17, "auf_leise")
        for i, (modus, titel, ort, leute, zeilen) in enumerate((
                ("solo", "Solo", "ort_abend", (("Chefin Rin", 0, 520),),
                 ("Deine eigene Karriere", "Rennen gegen Rivalen",
                  "Goro hilft bei Pannen")),
                ("mp", "Multiplayer", "ort_tag",
                 (("Tuner Kenji", -62, 392), ("Hana", 176, 380),
                  ("DJ Mika", 38, 436)),
                 ("Im WLAN oder über das Internet", "Rennen, Konvoi, Räuberjagd",
                  "Schleppen und Sprit teilen")))):
            x, y, b, h = 704 + i * 416, 96, 400, 700
            with self.kachel(t, x, y, b, h, lambda m=modus: self.modus_waehlen(m),
                             None, name=modus, tut="Spielen",
                             hilfe="Geld, Level und Story gelten in beiden Modi."
                             ) as nah:
                self.szene(t, x, y, b, h, ort, 0.4, 0, zoom=1 + 0.05 * nah)
                for wer, weg, gross_ in leute:
                    self.held(t, wer, x + b - weg + 10, y + 500, gross_,
                              (x, y, b, h, 6))
                t.rect(x, y + 480, b, h - 480, "kachel" if self.spiel.opt["thema"]
                       != "glas" else "#16181d")
                t.rect(x, y + 480, b * nah, 8, "akzent")
                t.text(x + 32, y + 538, gross(titel), 46, art="titel",
                       platz=b - 64)
                for n, zeile in enumerate(zeilen):
                    t.symbol("haken", x + 44, y + 592 + n * 34, 22, "akzent")
                    t.text(x + 64, y + 592 + n * 34, zeile, 21, "grau",
                           platz=b - 92)
