"""Kurier für Forza Horizon 6: Hauptprogramm mit HUD und Menü.

--dev      Entwickler: Orte setzen, Straßen aufzeichnen (nicht in der EXE)
--demo     Vorschau ohne Spiel, speichert nichts
--pruefen  Selbsttest nach dem Bauen: startet kurz und beendet sich
"""
import ctypes
import ctypes.wintypes
import math
import os
import re
import shutil
import socket
import sys
import time
import traceback

try:
    from PySide6.QtCore import QPoint, Qt, QTimer
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import (QApplication, QMenu, QMessageBox,
                                   QSystemTrayIcon)
except ImportError:
    sys.exit("PySide6 fehlt. Installiere es mit: python -m pip install PySide6")

import horizon_design as design
import kurier_bilder
import kurier_chauffeur
import kurier_demo
import kurier_discord
import kurier_himmel
import kurier_hud
import kurier_mp
import kurier_pedal
import kurier_pfade
import kurier_sprache as sprache
import kurier_stil
import kurier_strassen
import kurier_ton
from kurier_stift import Fenster, Stift

km, glas, pro = design.km, design.glas, design.pro

BLITZER = kurier_pfade.karte("kurier_blitzer.json")  # mit ausliefern
LIMITS = [60, 80, 100, 130, 160, 200]  # km/h
HOEHEN = pro.KALIB.with_name("kurier_hoehen.json")  # gelernt beim Fahren
# Diese Dateien gehören zur Karriere, siehe von_vorn()
KARRIERE_DATEIEN = [
    pro.basis.SPEICHER, pro.v2.KARRIERE, pro.STATISTIK, glas.TANKDATEI,
    *(pro.KALIB.with_name(f"kurier_{name}.json") for name in (
        "fortschritt", "leben", "laden", "fahrt", "handel"))]


class Spiel(kurier_chauffeur.Chauffeur):
    def __init__(self):
        super().__init__()
        self.blitzer = pro.lies(BLITZER, [])  # [x, z, Limit]
        self.geblitzt, self.gerade = 0.0, None
        self.bericht = None  # letzte Lieferung für die Anzeige
        self.navi_karte = kurier_strassen.Navi(hoehen=pro.lies(HOEHEN, {}))
        self.route_stand = None
        if self.umgestellt:
            self.neues.append("Neu: Lizenzen ab PI 100. Deine bleibt bis PI "
                              f"{pro.v2.PI_LIMIT[self.stufe]}")

    # ---------- Speichern ----------
    def alles_sichern(self):
        super().alles_sichern()
        if self.navi_karte.neues:
            self.navi_karte.neues = False
            pro.schreibe(HOEHEN, self.navi_karte.hoehen)

    def von_vorn(self):
        """Karriere neu beginnen. Der alte Stand wandert in "alter_stand"."""
        if self.mp:
            self.meldung = "Erst den Multiplayer trennen"
            return
        self.alles_sichern()
        ordner = pro.KALIB.with_name("alter_stand") / time.strftime(
            "%Y-%m-%d_%H-%M-%S")
        try:
            ordner.mkdir(parents=True, exist_ok=True)
            for datei in KARRIERE_DATEIEN:
                if datei.exists():
                    shutil.copy2(datei, ordner / datei.name)
            for datei in KARRIERE_DATEIEN:
                datei.unlink(missing_ok=True)
        except OSError as fehler:
            print("Neuanfang ging nicht:", fehler)
            self.meldung = "Das ging nicht, es bleibt alles beim Alten"
            return
        ziele = self.ziele
        bleibt = self.opt, self.einheit, self.tasten, self.himmel, self.navi_karte
        self.__init__()
        self.opt, self.einheit, self.tasten, self.himmel, self.navi_karte = bleibt
        self.ziele = ziele
        self.alles_sichern()
        self.meldung = "Neue Karriere. Wähle im Spiel dein Startauto"

    # ---------- Fahren ----------
    def paket(self, daten):
        p = pro.basis.lies_paket(daten)
        if p and p["an"] and self.pos:
            sprung = math.dist((p["x"], p["z"]), self.pos)
            if sprung > 12 + 0.5 * max(p["tempo"], self.tempo):
                # Rückspulen oder Zurücksetzen: kein Crash
                self.verlauf, self.anker = [], None
        super().paket(daten)
        if p and p["an"] and self.opt["blitzer"]:
            self.blitzen()

    # ---------- Orte aus dem Spiel (Entwickler) ----------
    def nahe(self, liste, meter):
        nah = [o for o in liste if math.dist(o[:2], self.pos) < meter]
        return min(nah, key=lambda o: math.dist(o[:2], self.pos), default=None)

    def f1(self):
        """Entwickler: Tankstelle setzen oder verschieben, nochmal = löschen."""
        alt = (self.nahe(self.stationen, 80)
               if pro.v2.ENTWICKLER and self.pos else None)
        if alt and self.hierher(alt):
            pro.schreibe(glas.STATIONEN, self.stationen)
            self.meldung = "Tankstelle genau hierher verschoben"
        elif alt:
            self.stationen.remove(alt)
            pro.schreibe(glas.STATIONEN, self.stationen)
            self.meldung = f"Tankstelle gelöscht, noch {len(self.stationen)}"
        else:
            super().f1()

    def blitzer_setzen(self):
        """Neu = 100 km/h, in der Nähe = verschieben, nochmal = nächstes Limit."""
        if not pro.v2.ENTWICKLER or not self.pos:
            return
        b = self.nahe(self.blitzer, 150)
        if not b:
            b = [round(self.pos[0], 1), round(self.pos[1], 1), 100]
            self.blitzer.append(b)
            self.gerade = b  # nicht sofort selbst geblitzt werden
            self.meldung = (f"Blitzer {len(self.blitzer)}: Limit "
                            f"{self.einheit.tempo(100)}")
        elif self.hierher(b):
            self.gerade = b
            self.meldung = "Blitzer genau hierher verschoben"
        else:
            i = (LIMITS.index(b[2]) + 1) if b[2] in LIMITS else 0
            if i == LIMITS.index(100):  # einmal rum
                self.blitzer.remove(b)
                self.meldung = f"Blitzer gelöscht, noch {len(self.blitzer)}"
            else:
                b[2] = LIMITS[i % len(LIMITS)]
                self.meldung = f"Blitzer-Limit {self.einheit.tempo(b[2])}"
        pro.schreibe(BLITZER, self.blitzer)

    def blitzen(self):
        if self.gerade:  # erst wieder scharf, wenn du weg bist
            if math.dist(self.gerade[:2], self.pos) > 100:
                self.gerade = None
            return
        b = self.nahe(self.blitzer, 25)
        if not b:
            return
        self.gerade = b
        zuviel = round(self.tempo * 3.6) - b[2]
        if zuviel > 5:  # Toleranz
            strafe = min(self.konto, 1000, 50 + 5 * zuviel)
            self.konto -= strafe
            self.geblitzt = time.time()
            self.meldung = (f"GEBLITZT! {self.einheit.tempo(b[2] + zuviel, False)} "
                            f"statt {self.einheit.tempo(b[2])}"
                            + (f"   -{strafe} €" if strafe else ""))
            self.nach_blitzer(zuviel)

    def blitzer_voraus(self):
        """Nächster Blitzer in Fahrtrichtung, höchstens 350 m entfernt."""
        if self.kurs is None:
            return None
        vorne = [b for b in self.blitzer
                 if (b[0] - self.pos[0]) * math.sin(self.kurs)
                 + (b[1] - self.pos[1]) * math.cos(self.kurs) > 0]
        return self.nahe(vorne, 350)

    def update(self, p):
        a, konto, xp, sterne = self.auftrag, self.konto, self.xp, self.sterne
        super().update(p)
        if a and not self.auftrag and self.sterne > sterne:
            self.bericht = {
                "typ": a["typ"], "geld": self.konto - konto + self.letzte_rate,
                "rate": self.letzte_rate, "note": a.get("note"),
                "gast": a.get("gast"), "kunde": a.get("kunde"), "zeit": a["zeit"],
                "chauffeur": self.chauffeur_anteil(a),
                "sterne": self.sterne - sterne, "crashs": a["crashs"],
                "xp": self.xp - xp, "seit": time.time()}

    def schaetzung(self, angebot):
        return round(super().schaetzung(angebot) * (1 + self.bonus()))

    def fahrziel(self):
        """Gewählte Route (auch als Zwischenstopp), sonst das Auftragsziel."""
        if self.navi:
            return self.navi[1]
        return self.auftrag["ziel"] if self.auftrag else None

    def naechster_punkt(self):
        """Punkt ein Stück voraus auf der Route, sonst das Ziel."""
        if not self.navi_karte.route:
            return self.fahrziel()
        return self.navi_karte.punkt_voraus(15 + 0.6 * self.tempo)

    def zielwinkel(self):
        """Richtung zum nächsten Wegpunkt, 0 = geradeaus, rechts positiv."""
        if not self.fahrziel() or self.kurs is None:
            return None
        return self.richtung(self.naechster_punkt())[1]

    # ---------- Route und Ansagen, siehe kurier_strassen.py ----------
    def richtung(self, ort):
        """(Entfernung, Winkel zur Fahrtrichtung) zu einem Ort."""
        weg = math.dist(ort, self.pos)
        if self.kurs is None:
            return weg, None
        w = math.atan2(ort[0] - self.pos[0], ort[1] - self.pos[1]) - self.kurs
        return weg, -w if pro.basis.PFEIL_SPIEGELN else w

    def reststrecke(self):
        """Meter bis zum Ziel, über die Route, sonst Luftlinie."""
        if not self.navi_karte.route:
            return math.dist(self.pos, self.fahrziel())
        return self.navi_karte.rest()

    def ansage(self):
        """Nächste Stelle zum Abbiegen: (Meter, Grad, Art, danach) oder None."""
        return self.navi_karte.ansage()

    def fuehren(self, jetzt):
        """Läuft ständig mit: Straße erkennen, Route halten oder neu planen."""
        if not self.pos:
            return
        grad = None if self.kurs is None else math.degrees(self.kurs)
        self.navi_karte.fuehren(jetzt, self.pos, self.hoehe, grad, self.tempo,
                                self.fahrziel())
        self.route_merken()

    def plane(self):
        """Sofort eine Route zum aktuellen Ziel, zum Beispiel für Rivalen."""
        self.navi_karte.weg()
        self.fuehren(time.time())

    def route_merken(self):
        n = self.navi_karte
        stand = id(n.route), int(n.meter // 10)
        if stand != self.route_stand:
            self.route_stand = stand
            self.route = n.rest_punkte() if n.route else []


class Spielfenster:
    """Findet das Forza-Fenster und merkt, ob es gerade vorne ist."""

    def __init__(self):
        self.nummer = None

    def vorne(self):
        """True, wenn Spiel oder Kurier vorne sind (oder Forza unbekannt)."""
        user = ctypes.windll.user32
        fenster = user.GetForegroundWindow()
        titel = ctypes.create_unicode_buffer(200)
        user.GetWindowTextW(fenster, titel, 200)
        name = "".join(z for z in titel.value.lower() if z.isalnum())
        if name == "forzahorizon6":
            self.nummer = fenster
            return True
        if not self.nummer or not user.IsWindow(self.nummer):
            self.nummer = None
            return True
        prozess = ctypes.wintypes.DWORD()
        user.GetWindowThreadProcessId(fenster, ctypes.byref(prozess))
        return prozess.value == os.getpid()

    def im_spiel(self):
        """Streng: nur wenn wirklich das Forza-Fenster vorne ist."""
        return bool(self.nummer) and (
            ctypes.windll.user32.GetForegroundWindow() == self.nummer)

    def zurueck(self):
        """Nach dem Menü wieder ins Spiel wechseln."""
        if self.nummer:
            ctypes.windll.user32.SetForegroundWindow(self.nummer)


def fehler_melden(art, fehler, spur):
    """Jeden Fehler einmal in kurier_fehler.txt schreiben, weiterlaufen."""
    text = "".join(traceback.format_exception(art, fehler, spur))
    if text in fehler_melden.bekannt:
        return
    fehler_melden.bekannt.add(text)
    print(text, file=sys.stderr)
    try:
        with open(pro.KALIB.with_name("kurier_fehler.txt"), "a",
                  encoding="utf-8") as datei:
            datei.write(time.strftime("%d.%m.%Y %H:%M:%S\n") + text + "\n")
    except OSError:
        pass


fehler_melden.bekannt = set()


def sicherungskopie():
    """Einmal am Tag alle Spielstände kopieren, die letzten 5 Tage bleiben."""
    ordner = pro.KALIB.with_name("sicherung")
    ziel = ordner / time.strftime("%Y-%m-%d")
    if ziel.exists():
        return
    try:
        ziel.mkdir(parents=True)
        for datei in ordner.parent.glob("kurier_*.json"):
            shutil.copy2(datei, ziel / datei.name)
        tage = sorted(o for o in ordner.iterdir()
                      if o.is_dir() and re.fullmatch(r"\d{4}-\d\d-\d\d", o.name))
        for alt in tage[:-5]:
            shutil.rmtree(alt, ignore_errors=True)
    except OSError as fehler:
        print("Sicherungskopie ging nicht:", fehler)


def symbol_unten(app, menue_auf):
    """Symbol neben der Uhr: Menü, Datenordner, Beenden."""
    menue = QMenu()
    texte = kurier_pfade.PROGRAMM
    for text, aktion in (
            ("Menü öffnen", menue_auf),
            ("Datenordner öffnen", lambda: os.startfile(kurier_pfade.DATEN)),
            ("Anleitung", lambda: os.startfile(
                texte / ("LIESMICH.txt" if sprache.aktiv == "de" else "README.txt"))),
            ("Was ist neu?", lambda: os.startfile(texte / "CHANGELOG.txt")),
            ("Kurier beenden", app.quit)):
        menue.addAction(sprache.t(text)).triggered.connect(lambda *_, a=aktion: a())
    symbol = QSystemTrayIcon(app.windowIcon(), app)
    symbol.setToolTip(f"Kurier {kurier_pfade.VERSION}")
    symbol.setContextMenu(menue)
    symbol.activated.connect(
        lambda grund: menue_auf() if grund == QSystemTrayIcon.Trigger else None)
    symbol.show()
    return symbol, menue  # beide müssen am Leben bleiben


def main():
    sys.excepthook = fehler_melden
    try:  # eigenes Symbol in der Taskleiste statt dem von Python
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Kurier.FH6")
    except (AttributeError, OSError):
        pass
    app = QApplication(sys.argv)
    app.setApplicationName("Kurier")
    app.setWindowIcon(QIcon(str(kurier_pfade.PROGRAMM / "kurier.ico")))
    app.setQuitOnLastWindowClosed(False)  # Menü schließen beendet nichts
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    pruefen = "--pruefen" in sys.argv
    probe = pruefen or "--demo" in sys.argv
    kurier_pfade.DATEN.mkdir(parents=True, exist_ok=True)
    if pruefen and kurier_pfade.EXE:  # ist alles eingepackt?
        for teil in ("autos.json", "strassen.json", "kurier.ico",
                     *(f"sprachen/{kurz}.json" for kurz in sprache.SPRACHEN
                       if kurz != "de"),
                     *(f"karte/{name}" for name in kurier_pfade.KARTE)):
            if not (kurier_pfade.PROGRAMM / teil).exists():
                raise FileNotFoundError(teil)
    if probe:
        kurier_demo.ohne_speichern()
    else:
        kurier_pfade.umziehen()
        sicherungskopie()
    try:
        sock.bind(("0.0.0.0", 0 if pruefen else pro.basis.PORT))
    except OSError:
        sprache.setzen(pro.lies(km.DATEI, {}).get("sprache", "auto"))
        QMessageBox.warning(
            None, "Kurier", sprache.t(
                "Kurier läuft schon oder ein anderes Programm benutzt "
                f"Port {pro.basis.PORT}.\n\nBeende es zuerst. Kurier findest du "
                "unten rechts neben der Uhr."))
        sys.exit(0)
    sock.setblocking(False)
    spiel = Spiel()
    demo = kurier_demo.Demo(spiel) if probe else None
    gestartet = time.time()
    d = design.Design(spiel)
    d.ton = d.schnell.ton = kurier_ton.Ton(spiel.opt)
    d.netz = kurier_mp.aus_startbefehl(sys.argv)
    if d.netz:
        spiel.opt["modus"] = "mp"
    else:
        d.modus_zeigen()
    d.kopieren = lambda text: app.clipboard().setText(text)
    d.einfuegen = lambda: app.clipboard().text()
    discord = kurier_discord.Discord()
    letztes = [0.0]  # wann kamen zuletzt Fahrdaten?
    wieder = [0.0]  # wann ging es nach einer Pause weiter?
    sichtbar = [True]
    forza, vorne = Spielfenster(), [True]
    bewegt = [0.0]  # letzte Eingabe im Menü, danach reichen 30 Bilder/s

    def zeichne_hud(st, W, H):
        if (d.offen and d.zu_seit is None) or not sichtbar[0] or not vorne[0]:
            return
        st.deck = spiel.opt["deckkraft"]
        if not letztes[0]:
            d.warten(st, W, H, time.time() - gestartet)
        elif time.time() - letztes[0] < 0.7 and spiel.pos:  # nur beim Fahren
            st.deck *= kurier_stil.sanft((time.time() - wieder[0]) / 0.35)
            d.hud(st, W, H)

    def zeichne_menue(st, W, H):
        if d.offen:
            d.menue(st, W, H)

    oben = Fenster(zeichne_hud, False, spiel.einheit.geld)
    menue = Fenster(zeichne_menue, True, spiel.einheit.geld)
    menue.setMouseTracking(True)  # Kacheln leuchten schon beim Drüberfahren

    def maus(aktion):
        def los(e):
            bewegt[0] = time.time()
            if d.offen and d.zu_seit is None:
                aktion(e)
        return los

    menue.mousePressEvent = maus(
        lambda e: d.zurueck() if e.button() == Qt.RightButton
        else d.klick(e.position().x(), e.position().y()))
    menue.mouseMoveEvent = maus(
        lambda e: d.ziehen(e.position().x(), e.position().y()))
    menue.mouseReleaseEvent = maus(lambda e: d.loslassen())

    def getippt(e):
        if not d.feld:
            return
        if e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Escape):
            d.tippen_fertig()
        else:
            d.tippe("<" if e.key() == Qt.Key_Backspace else e.text())

    menue.keyPressEvent = getippt

    def lage():
        """Spielfenster in Qt-Koordinaten, sonst der ganze Bildschirm."""
        schirm = app.primaryScreen()
        feld = kurier_hud.spielfenster(forza.nummer)
        if not feld:
            return schirm.geometry().getRect()
        for s in app.screens():  # auch auf dem zweiten Monitor richtig
            x, y, b, h = s.geometry().getRect()
            d_ = s.devicePixelRatio()
            if x <= feld[0] + 50 < x + b * d_ and y <= feld[1] + 50 < y + h * d_:
                return (round(x + (feld[0] - x) / d_),
                        round(y + (feld[1] - y) / d_),
                        round(feld[2] / d_), round(feld[3] / d_))
        dpr = schirm.devicePixelRatio()
        return tuple(round(w / dpr) for w in feld)

    for fenster in (oben, menue):
        fenster.setGeometry(*lage())
    oben.show()

    def schnappschuss():
        """Bild vom Spiel, stark verkleinert: der Hintergrund für „Glas“.

        Bleibt nur im Speicher und wird beim nächsten Öffnen ersetzt.
        """
        x, y, b, h = lage()
        schirm = (app.screenAt(QPoint(x + b // 2, y + h // 2))
                  or app.primaryScreen())
        ecke = schirm.geometry()
        bild = schirm.grabWindow(0, x - ecke.x(), y - ecke.y(), b, h)
        Stift.unschaerfe(None if bild.isNull() else bild)

    def himmel_blick(jetzt):
        """Wie hell ist es oben im Bild? Es bleiben nur ein paar Zahlen übrig."""
        zeiten["himmel"] = jetzt
        x, y, b, h = lage()
        schirm = (app.screenAt(QPoint(x + b // 2, y + h // 2))
                  or app.primaryScreen())
        ecke, felder = schirm.geometry(), []
        for links, oben_, breit, hoch in kurier_himmel.FELDER:
            bild = schirm.grabWindow(
                0, round(x - ecke.x() + b * links), round(y - ecke.y() + h * oben_),
                round(b * breit), round(h * hoch)).toImage()
            if bild.isNull():
                return
            bild = bild.scaled(16, 8, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            farben = [bild.pixel(i, j) for i in range(16) for j in range(8)]
            felder.append([0.299 * (f >> 16 & 255) + 0.587 * (f >> 8 & 255)
                           + 0.114 * (f & 255) for f in farben])
        neu = spiel.himmel.sehen(spiel.pos, felder)
        if neu:
            spiel.himmel_neu(neu)

    def falten():
        sichtbar[0] = not sichtbar[0]

    aktionen = {
        "schnell": d.schnell.umschalten, "ok": d.schnell.ok,
        "hoch": lambda: d.schnell.bewegen(-1),
        "runter": lambda: d.schnell.bewegen(1),
        "menue": d.umschalten, "hud": falten, "beenden": app.quit,
        "bremse": lambda: None}  # gehört Forza, siehe kurier_pedal.py
    fuss, haende = kurier_pedal.Pedal(), kurier_pedal.Haende()
    app.aboutToQuit.connect(fuss.los)
    pfeile = {0x25: lambda: d.bewegen(-1, 0), 0x26: lambda: d.bewegen(0, -1),
              0x27: lambda: d.bewegen(1, 0), 0x28: lambda: d.bewegen(0, 1)}
    menue_tasten = {**pfeile, 0x0D: d.enter, 0x1B: d.zurueck, 0x08: d.zurueck,
                    0x21: lambda: d.blaettern(-1), 0x22: lambda: d.blaettern(1)}
    gedrueckt = {}  # Taste -> wann sie gehalten das nächste Mal zählt
    zeiten = {"sichern": time.time(), "lage": 0.0, "himmel": 0.0, "bild": 0.0}

    def tasten(jetzt):
        """Alle belegten Tasten abfragen, Pfeile wiederholen sich beim Halten."""
        belegt = [(spiel.tasten.code[a], a, aktionen[a])
                  for a in spiel.tasten.sichtbar()]
        belegt += [(c, "", f) for c, f in menue_tasten.items()]
        offen, neu = d.offen, set()
        for code in {c for c, _, _ in belegt if d.gedrueckt(c)}:
            if code not in gedrueckt:
                gedrueckt[code] = jetzt + 0.40
                neu.add(code)
            elif code in pfeile and offen and jetzt > gedrueckt[code]:
                gedrueckt[code] = jetzt + 0.07
                neu.add(code)
        for code in [c for c in gedrueckt if not d.gedrueckt(c)]:
            del gedrueckt[code]
        if not vorne[0] or d.feld or jetzt < d.sperre or d.zu_seit is not None:
            return  # nicht beim Tippen in anderen Programmen
        for code, name, aktion in belegt:
            if code in neu and (name in ("menue", "beenden")
                                or bool(name) != offen):
                bewegt[0] = jetzt
                aktion()

    def takt():
        jetzt = time.time()
        vorne[0] = forza.vorne()
        try:
            while True:
                daten = sock.recv(1024)
                spiel.paket(daten)
                p = pro.basis.lies_paket(daten)
                if p and p["an"]:
                    if jetzt - letztes[0] > 0.7:
                        wieder[0] = jetzt
                    letztes[0] = jetzt
        except OSError:  # nichts mehr da oder fremdes, zu großes Paket
            pass
        if demo:
            if not d.offen or not spiel.pos:  # im Menü hält das Auto an
                spiel.paket(demo.paket())
            letztes[0] = jetzt
        if spiel.tasten.fange:  # gerade wird eine Taste neu belegt
            code = spiel.tasten.pruefen(d.gedrueckt) if vorne[0] else None
            if code:
                gedrueckt[code] = jetzt + 9  # nicht sofort auslösen
        else:
            tasten(jetzt)
        spiel.puls(jetzt)
        if vorne[0]:
            spiel.hand(jetzt, haende.benutzt(jetzt, d.gedrueckt, fuss.unten))
        fuss.takt(jetzt, spiel, not demo and not d.offen and forza.im_spiel()
                  and jetzt - letztes[0] < 0.3)
        if (jetzt - zeiten["himmel"] > kurier_himmel.PAUSE and spiel.pos
                and spiel.opt["himmel"] == "auto" and not demo and not d.offen
                and jetzt - letztes[0] < 0.3 and forza.im_spiel()):
            try:
                himmel_blick(jetzt)
            except Exception:  # dann eben ohne, das Spiel läuft weiter
                fehler_melden(*sys.exc_info())
                spiel.himmel.schwarz = kurier_himmel.BLIND
                zeiten["himmel"] = jetzt + 3600
        if not probe:
            discord.takt(jetzt, spiel, letztes[0], d.netz)
        d.zu_fertig()
        if d.offen and not menue.isVisible():
            if spiel.opt["thema"] == "glas":
                schnappschuss()
            menue.setVisible(True)
            menue.raise_()
            menue.activateWindow()
        elif menue.isVisible() and not d.offen and not any(
                map(d.gedrueckt, (0x0D, 0x1B, 0x08))):
            menue.setVisible(False)  # erst jetzt, sonst sieht Forza das Esc
            forza.zurueck()
        if spiel.pos:
            spiel.fuehren(jetzt)
        if jetzt - zeiten["sichern"] > 10:
            zeiten["sichern"] = jetzt
            spiel.alles_sichern()
        if jetzt - zeiten["lage"] > 1:
            zeiten["lage"] = jetzt
            for fenster in (oben, menue):
                fenster.setGeometry(*lage())
            if not d.offen:
                oben.raise_()
        if not menue.isVisible() or d.zu_seit is not None:
            oben.update()
        if menue.isVisible() and (
                jetzt - bewegt[0] < 1 or jetzt - d.offen_seit < 1
                or jetzt - zeiten["bild"] > 0.03):
            zeiten["bild"] = jetzt
            menue.update()

    def menue_auf():
        if not d.offen:
            d.umschalten()

    unten = None if pruefen else symbol_unten(app, menue_auf)
    uhr = QTimer()
    uhr.timeout.connect(takt)
    uhr.start(16)
    if pruefen:
        QTimer.singleShot(4000, app.quit)
        fehlt = kurier_bilder.fehlende() + kurier_ton.fehlende()
        if fehlt:
            raise FileNotFoundError(f"Es fehlt: {fehlt}")
    app.exec()
    spiel.alles_sichern()
    if unten:
        unten[0].hide()
    if pruefen and fehler_melden.bekannt:
        sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        fehler_melden(*sys.exc_info())
        if "--pruefen" not in sys.argv:
            ctypes.windll.user32.MessageBoxW(
                None, sprache.t(
                    "Kurier konnte nicht starten. Die Einzelheiten stehen in\n"
                    f"{pro.KALIB.with_name('kurier_fehler.txt')}"), "Kurier", 0x10)
        sys.exit(1)
