"""Farbthemen fürs Menü: hell, dunkel, Glas oder eigene Farben."""
import colorsys
import random
from functools import lru_cache

# Rollen, die jede Seite benutzt. (Farbe, Deckkraft) oder nur eine Farbe.
#   hg      zwei Farben für den Hintergrund        muster  Pakete darauf
#   auf     Schrift direkt auf dem Hintergrund     leiste  Streifen ganz oben
#   kachel  feld  leise   Flächen von wichtig bis leise
#   tinte   grau  matt    Schrift von wichtig bis leise
HELL = {"hg": ("#d0f531", "#c4ef1e"), "muster": ("#9cc400", 0.32),
        "auf": "#0a0a0c", "auf_leise": "#3f4d00", "leiste": ("#ffffff", 1.0),
        "kachel": ("#ffffff", 1.0), "feld": ("#eff1f4", 1.0),
        "leise": ("#dfe2e8", 1.0), "tinte": "#0a0a0c", "grau": "#5b606a",
        "matt": "#a1a6b0", "knopf": "#0a0a0c", "knopftext": "#ffffff",
        "rot": "#d8162f", "gruen": "#0f8a43", "gold": "#ffb800"}
DUNKEL = {"hg": ("#0b0c0f", "#101217"), "muster": ("#2a2d36", 0.62),
          "auf": "#ffffff", "auf_leise": "#a9afbb", "leiste": ("#000000", 1.0),
          "kachel": ("#22252e", 1.0), "feld": ("#30343f", 1.0),
          "leise": ("#434856", 1.0), "tinte": "#ffffff", "grau": "#abb1bd",
          "matt": "#6d7382", "knopf": "#ffffff", "knopftext": "#0a0a0c",
          "rot": "#ff6b7a", "gruen": "#4bd68a", "gold": "#ffd200"}
# Unscharfes Spielbild als Hintergrund, die Kacheln sind durchsichtig
GLAS = {**DUNKEL, "muster": ("#ffffff", 0.05), "leiste": ("#000000", 0.62),
        "kachel": ("#07080a", 0.66), "feld": ("#ffffff", 0.10),
        "leise": ("#ffffff", 0.20), "grau": "#cfd4dd", "matt": "#9299a6",
        "auf_leise": "#d5dae2"}
FERTIG = {"hell": HELL, "dunkel": DUNKEL, "glas": GLAS}
EIGEN = {"farben": ["#5b2be0", "#e0357f", "#ff9f43"], "dunkel": True,
         "staerke": 0.7}

# Vorlagen: Name -> (Farbe 1, Farbe 2, Akzent, dunkel)
VORLAGEN = {
    "Neon": ("#3a1c8f", "#d6246e", "#ff5fa2", True),
    "Ozean": ("#0b3d6e", "#0fa3a3", "#35c5ff", True),
    "Lava": ("#4a0d12", "#d9480f", "#ff7a3d", True),
    "Wald": ("#12352b", "#4f8a3c", "#8fd14f", True),
    "Nacht": ("#0d1030", "#3d2c7a", "#8f7bff", True),
    "Kirschblüte": ("#ffc2d9", "#ffe6c9", "#f0508c", False),
    "Himmel": ("#a9d4ff", "#e3d6ff", "#4d7dff", False),
    "Minze": ("#bff0d8", "#f4f3c4", "#12a37a", False),
}


def rgb(farbe):
    return tuple(int(farbe[i:i + 2], 16) for i in (1, 3, 5))


def hexfarbe(werte):
    return "#" + "".join(f"{max(0, min(255, round(w))):02x}" for w in werte)


def mischen(a, b, anteil):
    """anteil 0 = a, 1 = b"""
    return hexfarbe(x + (y - x) * anteil for x, y in zip(rgb(a), rgb(b)))


def zu_hsv(farbe):
    return colorsys.rgb_to_hsv(*(w / 255 for w in rgb(farbe)))


def von_hsv(h, s, v):
    return hexfarbe(w * 255 for w in colorsys.hsv_to_rgb(h, s, v))


def helligkeit(farbe):
    r, g, b = (w / 255 / 12.92 if w / 255 <= 0.03928
               else ((w / 255 + 0.055) / 1.055) ** 2.4 for w in rgb(farbe))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontrast(a, b):
    x, y = sorted((helligkeit(a), helligkeit(b)))
    return (y + 0.05) / (x + 0.05)


@lru_cache(maxsize=500)
def lesbar(farbe, schrift, richtung, ziel):
    """Farbe so weit Richtung Schwarz/Weiß schieben, bis Text lesbar ist."""
    for i in range(41):
        neu = mischen(farbe, richtung, i / 40)
        if kontrast(neu, schrift) >= ziel:
            return neu
    return richtung


def sauber(eigen):
    """Gespeichertes eigenes Design prüfen, Kaputtes durch Standard ersetzen."""
    neu = {**EIGEN, "farben": list(EIGEN["farben"])}
    if not isinstance(eigen, dict):
        return neu
    farben = eigen.get("farben")
    if isinstance(farben, list) and len(farben) == 3:
        for i, f in enumerate(farben):
            try:
                if len(f) == 7 and f[0] == "#":
                    neu["farben"][i] = hexfarbe(rgb(f))
            except (TypeError, ValueError):
                pass
    neu["dunkel"] = bool(eigen.get("dunkel", True))
    if isinstance(eigen.get("staerke"), (int, float)):
        neu["staerke"] = max(0.0, min(1.0, float(eigen["staerke"])))
    return neu


def eigenes(eigen):
    """Aus den gewählten Farben ein vollständiges, lesbares Thema bauen."""
    dunkel = eigen["dunkel"]
    basis, schrift, rand = (("#0d0e12", "#ffffff", "#000000") if dunkel
                            else ("#f1f2f5", "#0a0a0c", "#ffffff"))
    grau = "#d3d7df" if dunkel else "#3a3f4b"
    hg = tuple(lesbar(mischen(basis, f, eigen["staerke"]), grau, rand, 5.2)
               for f in eigen["farben"][:2])
    if dunkel:
        return {**DUNKEL, "hg": hg, "muster": ("#ffffff", 0.07),
                "auf_leise": grau, "leiste": ("#000000", 0.45),
                "kachel": ("#000000", 0.40), "feld": ("#ffffff", 0.10),
                "leise": ("#ffffff", 0.20), "grau": grau, "matt": "#a4aab7",
                "rot": "#ffa3ac", "gruen": "#7ff0b0"}
    return {**HELL, "hg": hg, "muster": ("#0a0a0c", 0.05), "auf_leise": grau,
            "leiste": ("#ffffff", 0.80), "kachel": ("#ffffff", 0.74),
            "feld": ("#ffffff", 0.75), "leise": ("#0a0a0c", 0.14),
            "grau": grau, "matt": "#767c89", "rot": "#b8001c",
            "gruen": "#0a6b36"}


def akzent(eigen):
    """Akzentfarbe, auf der weiße Schrift noch gut zu lesen ist."""
    return lesbar(eigen["farben"][2], "#ffffff", "#000000", 2.8)


def zufall():
    h = random.random()
    dunkel = random.random() < 0.65
    s, v = (0.75, 0.6) if dunkel else (0.3, 1.0)
    farben = [von_hsv(h, s, v),
              von_hsv((h + random.uniform(0.08, 0.3)) % 1, s, v),
              von_hsv((h + random.uniform(0.35, 0.65)) % 1, 0.75, 0.95)]
    return {"farben": farben, "dunkel": dunkel,
            "staerke": round(random.uniform(0.7, 1.0), 2)}
