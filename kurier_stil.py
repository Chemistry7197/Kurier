"""Grundlagen vom Aussehen: feste Farben, Bewegung und kleine Texthelfer.

Die Farben vom Menü (hell, dunkel ...) stehen in kurier_thema.py.
"""
import math
import re

import kurier_sprache as sprache

SCHWARZ, WEISS = "#0a0a0c", "#ffffff"
LIMETTE, PINK, GELB = "#d0f531", "#ff2d87", "#ffd200"  # die drei Signalfarben
BLAU, ROT, GRUEN = "#35d6ff", "#ff3b3b", "#1fbf62"
NEBEL = "#c9ced8"  # leiser Text auf Schwarz
RAND = 72  # Abstand vom Bildrand im HUD, bei 1080p


# ---------- Bewegung ----------
def begrenzt(wert, unten=0.0, oben=1.0):
    return max(unten, min(oben, wert))


def sanft(x):
    """Schnell los, weich ankommen. x läuft von 0 bis 1."""
    return 1 - (1 - begrenzt(x)) ** 3


def federnd(x):
    """Schießt kurz übers Ziel hinaus, z. B. für Sterne und Stempel."""
    x = begrenzt(x)
    return max(0.0, 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2)


def ablauf(jetzt, start, dauer):
    """Wie weit ist eine Bewegung, die bei start begonnen hat? 0 bis 1."""
    return begrenzt((jetzt - start) / dauer) if dauer else 1.0


def rein_raus(jetzt, seit, bis, dauer=0.25):
    """1, solange etwas da ist, am Anfang und am Ende weich."""
    return sanft((jetzt - seit) / dauer) * sanft((bis - jetzt) / dauer)


# ---------- Farben ----------
def auf(farbe):
    """Schwarze oder weiße Schrift, je nachdem was auf der Farbe lesbar ist."""
    r, g, b = (int(farbe[i:i + 2], 16) for i in (1, 3, 5))
    return SCHWARZ if 0.299 * r + 0.587 * g + 0.114 * b > 150 else WEISS


# ---------- Texte ----------
def euro(wert):
    """Tausenderpunkte. Das € tauscht der Stift gegen die gewählte Währung."""
    return f"{sprache.tausend(wert)} €"


def zahl(wert):
    return sprache.tausend(wert)


def uhr(sekunden):
    sekunden = max(0, int(sekunden))
    return f"{sekunden // 60}:{sekunden % 60:02d}"


def gross(text):
    """GROSSBUCHSTABEN, dabei wird aus ß ein ẞ statt SS."""
    return sprache.Fertig(sprache.t(text).replace("ß", "ẞ").upper())


def umbruch(t, text, groesse, breite, art="text"):
    """Text in Zeilen teilen, die in die Breite passen. t misst die Breite."""
    zeilen = [""]
    for wort in re.findall(r"(?:⟦[^⟧]*⟧|[^ \n])+", sprache.t(text)):  # Tasten nie trennen
        neu = sprache.Fertig(f"{zeilen[-1]} {wort}".strip())
        if zeilen[-1] and t.breite(neu, groesse, art) > breite:
            zeilen.append(wort)
        else:
            zeilen[-1] = neu
    return [sprache.Fertig(zeile) for zeile in zeilen]


def passend(t, text, groesse, breite, art="fett", kleinste=0.0):
    """Schriftgröße, bei der die Zeile in die Breite passt."""
    noetig = t.breite(text, groesse, art)
    return max(kleinste, groesse * min(1.0, breite / max(1.0, noetig)))


def kuerzen(t, text, groesse, breite, art="fett"):
    """Zu langen Text mit … abschneiden."""
    text = sprache.t(text)
    if t.breite(text, groesse, art) <= breite:
        return text
    while len(text) > 1 and t.breite(
            sprache.Fertig(text + "…"), groesse, art) > breite:
        text = text[:-1].rstrip()
    return sprache.Fertig(re.sub("⟦[^⟧]*$", "", text).rstrip() + "…")  # keine halbe Taste


# ---------- Formen als Punkte ----------
def stern(x, y, g, innen=0.46):
    return [(x + math.sin(i * math.pi / 5) * g * (innen if i % 2 else 1),
             y - math.cos(i * math.pi / 5) * g * (innen if i % 2 else 1))
            for i in range(10)]


def bogen(x, y, r, von, bis, schritte=24):
    """Punkte auf einem Kreisbogen. 0 Grad = oben, im Uhrzeigersinn."""
    winkel = (math.radians(von + (bis - von) * i / schritte)
              for i in range(schritte + 1))
    return [(x + math.sin(w) * r, y - math.cos(w) * r) for w in winkel]


def ringstueck(x, y, innen, aussen, von, bis, schritte=8):
    """Gefülltes Stück eines Rings, z. B. ein Segment der Tankuhr."""
    return (bogen(x, y, aussen, von, bis, schritte)
            + bogen(x, y, innen, bis, von, schritte))


def dreh(punkte, x, y, winkel):
    """Punkte um (x, y) drehen, winkel im Bogenmaß."""
    c, s = math.cos(winkel), math.sin(winkel)
    return [(x + px * c - py * s, y + px * s + py * c) for px, py in punkte]
