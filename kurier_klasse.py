"""Leistungsindex (PI) und Klassen wie in Forza Horizon 6.

Klassen werden nur aus dem PI berechnet: Die Klassen-Nummer in der Telemetrie
unterscheidet R und X nicht.
"""

# (Name, höchster PI, Farbe, Schrift auf der Farbe)
KLASSEN = [("D", 400, "#35b4ea", "#fdfdfe"), ("C", 500, "#f5c021", "#101217"),
           ("B", 600, "#ff6a2b", "#fdfdfe"), ("A", 700, "#f4283f", "#fdfdfe"),
           ("S1", 800, "#a94fe0", "#fdfdfe"), ("S2", 900, "#1c5fe0", "#fdfdfe"),
           ("R", 998, "#ff4fa8", "#fdfdfe"), ("X", 999, "#2fb457", "#fdfdfe")]


def klasse(pi):
    """(Name, höchster PI, Farbe, Schriftfarbe) zu einem PI."""
    return next((k for k in KLASSEN if pi <= k[1]), KLASSEN[-1])


def zwischen(werte, stufen, pi):
    """Wert zu einem PI, zwischen zwei Stufen gleichmäßig verteilt."""
    if pi <= stufen[0]:
        return werte[0]
    for i in range(1, len(stufen)):
        if pi <= stufen[i]:
            teil = (pi - stufen[i - 1]) / (stufen[i] - stufen[i - 1])
            return werte[i - 1] + teil * (werte[i] - werte[i - 1])
    return werte[-1]
