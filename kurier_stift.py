"""Zeichenwerkzeug für HUD und Menü (Qt). Das Aussehen selbst steht in horizon_*.py.

Koordinaten sind Bildpunkte, bei Texten ist y immer die Mitte der Großbuchstaben.
"""
from contextlib import contextmanager

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QCursor, QFont, QFontDatabase, QFontMetricsF,
                           QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                           QPolygonF, QRadialGradient)
from PySide6.QtWidgets import QWidget

import kurier_bilder
import kurier_pfade

# Schriftart -> Datei im Ordner "schrift"
SCHRIFTEN = {"text": "KurierText", "fett": "KurierFett", "titel": "KurierTitel",
             "zahl": "KurierZahl"}


def farbton(farbe, alpha=1.0):
    f = QColor(farbe)
    f.setAlphaF(max(0.0, min(1.0, alpha)))
    return f


def vieleck(punkte):
    return QPolygonF([QPointF(x, y) for x, y in punkte])


class Stift:
    """Die wenigen Zeichenbefehle, die das Design braucht."""

    schriften = {}  # (Größe, Art) -> (Schrift, Maße), nur einmal bauen
    familien = {}  # Art -> Name der mitgelieferten Schrift
    bilder = {}  # Name -> Original, (Name, Breite, Höhe, Farbe) -> fertig
    hintergrund = None  # unscharfes Spielbild für das Design „Glas“

    def __init__(self, p, uebersetze=str):
        self.p = p
        self.uebersetze = uebersetze  # tauscht das Währungszeichen
        self.deck = 1.0  # Deckkraft für alles, was jetzt gezeichnet wird

    # ---------- Schrift ----------
    @classmethod
    def familie(cls, art):
        """Eigene Schrift aus dem Ordner "schrift", sonst Arial von Windows."""
        if art not in cls.familien:
            datei = kurier_pfade.PROGRAMM / "schrift" / f"{SCHRIFTEN[art]}.otf"
            nummer = QFontDatabase.addApplicationFont(str(datei))
            namen = QFontDatabase.applicationFontFamilies(nummer)
            cls.familien[art] = namen[0] if namen else "Arial"
        return cls.familien[art]

    @classmethod
    def schrift(cls, groesse, art):
        wahl = max(8, round(groesse)), art
        if wahl not in cls.schriften:
            font = QFont(cls.familie(art))
            font.setPixelSize(wahl[0])
            if cls.familien[art] == "Arial" and art != "text":
                font.setBold(True)
            font.setHintingPreference(QFont.PreferNoHinting)
            cls.schriften[wahl] = (font, QFontMetricsF(font))
        return cls.schriften[wahl]

    def breite(self, inhalt, groesse, art="text"):
        return self.schrift(groesse, art)[1].horizontalAdvance(
            self.uebersetze(inhalt))

    def text(self, x, y, inhalt, groesse, farbe, anker="l", art="text",
             alpha=1.0, schatten=False):
        inhalt = self.uebersetze(inhalt)
        font, masse = self.schrift(groesse, art)
        breite = masse.horizontalAdvance(inhalt)
        x -= {"l": 0, "m": breite / 2, "r": breite}[anker]
        grund = y + (masse.ascent() - masse.descent()) / 2
        self.p.setFont(font)
        if schatten:  # weicher Schatten aus vier zarten Kopien
            d = groesse / 22 + 1
            for dx, dy, deckung in ((0, 2 * d, 0.22), (-0.6 * d, d, 0.22),
                                    (0.6 * d, d, 0.22), (0, 0.8 * d, 0.4)):
                self.p.setPen(farbton("#000000", deckung * alpha * self.deck))
                self.p.drawText(QPointF(x + dx, grund + dy), inhalt)
        self.p.setPen(farbton(farbe, alpha * self.deck))
        self.p.drawText(QPointF(x, grund), inhalt)

    # ---------- Formen ----------
    def _stil(self, farbe, alpha, rand, breite):
        alpha *= self.deck
        self.p.setBrush(farbton(farbe, alpha) if farbe else Qt.NoBrush)
        self.p.setPen(QPen(farbton(rand, alpha), breite) if rand else Qt.NoPen)

    def rect(self, x, y, b, h, farbe, alpha=1.0, r=0, rand=None, breite=0):
        self._stil(farbe, alpha, rand, breite)
        self.p.drawRoundedRect(QRectF(x, y, b, h), r, r)

    def verlauf(self, x, y, b, h, farbe, zweite, r=0, alpha=1.0, ende=None,
                richtung="schraeg"):
        """Farbverlauf: "schraeg", "runter" oder "rechts". ende = Deckkraft."""
        ziel = {"runter": (x, y + h), "rechts": (x + b, y)}.get(
            richtung, (x + b, y + h))
        v = QLinearGradient(QPointF(x, y), QPointF(*ziel))
        v.setColorAt(0, farbton(farbe, alpha * self.deck))
        v.setColorAt(1, farbton(zweite, (alpha if ende is None else ende)
                                * self.deck))
        self.p.setPen(Qt.NoPen)
        self.p.setBrush(v)
        self.p.drawRoundedRect(QRectF(x, y, b, h), r, r)

    def schein(self, x, y, r, farbe, alpha=1.0):
        """Weicher Lichtfleck."""
        v = QRadialGradient(QPointF(x, y), max(1.0, r))
        for stelle, teil in ((0, 1.0), (0.5, 0.35), (1, 0.0)):
            v.setColorAt(stelle, farbton(farbe, alpha * teil * self.deck))
        self.p.setPen(Qt.NoPen)
        self.p.setBrush(v)
        self.p.drawEllipse(QPointF(x, y), r, r)

    def poly(self, punkte, farbe, alpha=1.0, rand=None, breite=0):
        self._stil(farbe, alpha, rand, breite)
        self.p.drawPolygon(vieleck(punkte))

    def kreis(self, x, y, r, farbe, alpha=1.0, rand=None, breite=0):
        self._stil(farbe, alpha, rand, breite)
        self.p.drawEllipse(QPointF(x, y), r, r)

    def linie(self, punkte, farbe, breite, alpha=1.0, rund=True):
        stift = QPen(farbton(farbe, alpha * self.deck), breite)
        stift.setCapStyle(Qt.RoundCap if rund else Qt.FlatCap)
        stift.setJoinStyle(Qt.RoundJoin if rund else Qt.MiterJoin)
        self.p.setBrush(Qt.NoBrush)
        self.p.setPen(stift)
        self.p.drawPolyline(vieleck(punkte))

    # ---------- Bilder ----------
    @classmethod
    def unschaerfe(cls, bild):
        """Bild vom Spiel klein und weich merken, siehe blick()."""
        cls.hintergrund = bild and bild.scaled(
            96, 54, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).scaled(
                32, 18, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).scaled(
                    480, 270, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

    def blick(self, x, y, b, h):
        """Unscharfes Spielbild zeichnen. False, wenn es keins gibt."""
        if not self.hintergrund:
            return False
        self._bild(self.hintergrund, x, y, b, h, 1.0)
        self.p.setOpacity(1.0)
        return True

    @classmethod
    def lade_bild(cls, name, breite, hoehe=None, farbe=None):
        """Bild in genau dieser Größe, weich verkleinert, eingefärbt, gemerkt."""
        if name not in cls.bilder:
            cls.bilder[name] = QPixmap(str(kurier_bilder.datei(name)))
        original = cls.bilder[name]
        if original.isNull():
            return None
        breite = max(1, breite)
        hoehe = max(1, hoehe or round(breite * original.height()
                                      / original.width()))
        wahl = name, breite, hoehe, farbe
        if wahl not in cls.bilder:
            if len(cls.bilder) > 700:  # z. B. nach vielen Größenänderungen
                cls.bilder = {n: b for n, b in cls.bilder.items()
                              if isinstance(n, str)}
            bild = original.scaled(breite, hoehe, Qt.IgnoreAspectRatio,
                                   Qt.SmoothTransformation)
            if farbe:
                p = QPainter(bild)
                p.setCompositionMode(QPainter.CompositionMode_SourceIn)
                p.fillRect(bild.rect(), QColor(farbe))
                p.end()
            cls.bilder[wahl] = bild
        return cls.bilder[wahl]

    def _bild(self, pixmap, x, y, b, h, alpha, dreh=0):
        self.p.setOpacity(max(0.0, min(1.0, alpha * self.deck)))
        if dreh:
            self.p.translate(x + b / 2, y + h / 2)
            self.p.rotate(dreh)
            x, y = -b / 2, -h / 2
        self.p.drawPixmap(QRectF(x, y, b, h), pixmap,
                          QRectF(0, 0, pixmap.width(), pixmap.height()))

    def dichte(self):
        return self.p.device().devicePixelRatioF()

    def bild(self, name, x, y, b, h=None, alpha=1.0, fenster=None, dreh=0):
        """Bild zeichnen. fenster = (x, y, b, h, Rundung) schneidet es zu."""
        d = self.dichte()
        pixmap = self.lade_bild(name, round(b * d), h and round(h * d))
        if pixmap is None:
            return
        self.p.save()
        if fenster:
            weg = QPainterPath()
            weg.addRoundedRect(QRectF(*fenster[:4]), fenster[4], fenster[4])
            self.p.setClipPath(weg, Qt.IntersectClip)
        self._bild(pixmap, x, y, b, h or b * pixmap.height() / pixmap.width(),
                   alpha, dreh)
        self.p.restore()

    def symbol(self, name, x, y, g, farbe, alpha=1.0, dreh=0, h=None):
        """Einfarbiges Symbol aus bilder/sym_*.png, (x, y) ist die Mitte."""
        d = self.dichte()
        pixmap = self.lade_bild("sym_" + name, round(g * d), h and round(h * d),
                                farbe)
        if pixmap is None:
            return
        h = h or g * pixmap.height() / pixmap.width()
        self.p.save()
        self._bild(pixmap, x - g / 2, y - h / 2, g, h, alpha, dreh)
        self.p.restore()

    def muster(self, name, x, y, b, h, g, farbe, alpha=1.0, versatz=(0, 0), r=0):
        """Fläche mit einem Muster füllen, g = Breite einer Wiederholung."""
        d = self.dichte()
        pixmap = self.lade_bild("muster_" + name, round(g * d), farbe=farbe)
        if pixmap is None:
            return
        pixmap.setDevicePixelRatio(d)
        self.p.save()
        if r:
            weg = QPainterPath()
            weg.addRoundedRect(QRectF(x, y, b, h), r, r)
            self.p.setClipPath(weg, Qt.IntersectClip)
        self.p.setOpacity(max(0.0, min(1.0, alpha * self.deck)))
        self.p.drawTiledPixmap(QRectF(x, y, b, h), pixmap, QPointF(*versatz))
        self.p.restore()

    def tapete(self, name, x, y, b, h, g, grund, farbe, alpha, versatz=(0, 0)):
        """Deckender Hintergrund mit Muster. Vorher gemischt, das ist schnell."""
        d = self.dichte()
        wahl = "tapete", name, round(g * d), grund, farbe, alpha
        if wahl not in self.bilder:
            kachel = self.lade_bild("muster_" + name, round(g * d), farbe=farbe)
            if kachel is None:
                return
            fertig = QPixmap(kachel.width(), kachel.height())
            fertig.fill(QColor(grund))
            p = QPainter(fertig)
            p.setOpacity(alpha)
            p.drawPixmap(QRectF(0, 0, kachel.width(), kachel.height()), kachel,
                         QRectF(0, 0, kachel.width(), kachel.height()))
            p.end()
            fertig.setDevicePixelRatio(d)
            self.bilder[wahl] = fertig
        self.p.setOpacity(self.deck)
        self.p.drawTiledPixmap(QRectF(x, y, b, h), self.bilder[wahl],
                               QPointF(*versatz))
        self.p.setOpacity(1.0)

    @contextmanager
    def ebene(self, x=0.0, y=0.0, faktor=1.0, dx=0.0, dy=0.0, alpha=1.0):
        """Alles darin um (x, y) vergrößern, verschieben oder ausblenden."""
        alt = self.deck
        self.deck *= max(0.0, min(1.0, alpha))
        self.p.save()
        self.p.translate(x + dx, y + dy)
        self.p.scale(faktor, faktor)
        self.p.translate(-x, -y)
        try:
            yield
        finally:
            self.p.restore()
            self.deck = alt


class Fenster(QWidget):
    """Durchsichtiges Fenster genau über dem Spiel."""

    def __init__(self, zeichner, klickbar, uebersetze):
        super().__init__()
        self.uebersetze = uebersetze
        self.zeichner = zeichner
        self.klickbar = klickbar
        art = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        if not klickbar:  # HUD: Maus und Tastatur gehen ans Spiel
            art |= Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
            self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlags(art)
        self.setAttribute(Qt.WA_TranslucentBackground)

    def resizeEvent(self, _):
        """Im Menü gibt es einen eigenen Mauszeiger, er wächst mit dem Bild."""
        bild = QPixmap(str(kurier_bilder.datei("zeiger")))
        if not self.klickbar or bild.isNull():
            return
        d, g = self.devicePixelRatioF(), max(24, round(self.height() * 0.03))
        bild = bild.scaled(round(g * d), round(g * d), Qt.KeepAspectRatio,
                           Qt.SmoothTransformation)
        bild.setDevicePixelRatio(d)
        self.setCursor(QCursor(bild, round(g * 0.09), round(g * 0.07)))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing
                         | QPainter.SmoothPixmapTransform)
        try:
            self.zeichner(Stift(p, self.uebersetze),
                          self.width(), self.height())
        finally:  # sonst reißt ein Zeichenfehler das ganze Fenster mit
            p.end()
