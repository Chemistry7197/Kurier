"""Einheiten: rechnet nur die Anzeige um, gespeichert wird immer metrisch."""
import re

import kurier_sprache as sprache

MEILE, YARD = 1609.344, 0.9144
TANK = {"liter": 60.0, "gallonen": 60.0 / 3.785}  # Größe des Tanks

# Schlüssel: (Name, Werte, Anzeigetexte)
OPTIONEN = {
    "e_strecke": ("Strecke", ["km", "mi"], ["Kilometer, Meter",
                                            "Meilen, Yards"]),
    "e_tempo": ("Tempo", ["kmh", "mph"], ["km/h", "mph"]),
    "e_tank": ("Sprit", ["prozent", "liter", "gallonen"],
               ["Prozent", "Liter", "US-Gallonen"]),
    "e_geld": ("Währungszeichen", ["€", "$", "£", "¥", "CR"],
               ["Euro €", "Dollar $", "Pfund £", "Yen ¥", "Credits CR"]),
}
METRISCH = {"e_strecke": "km", "e_tempo": "kmh", "e_tank": "liter"}
IMPERIAL = {"e_strecke": "mi", "e_tempo": "mph", "e_tank": "gallonen"}


def komma(text):
    """4,3 oder 4.3, je nach Sprache"""
    return sprache.dezimal(text)


class Einheiten:
    def __init__(self, opt):
        self.opt = opt

    def km(self, wert):
        """Kilometer als Zahl in der gewählten Einheit."""
        return wert * 1000 / MEILE if self.opt["e_strecke"] == "mi" else wert

    @property
    def weit(self):
        return self.opt["e_strecke"]  # "km" oder "mi"

    def strecke(self, meter):
        """Kurze Wege in m oder yd, lange in km oder mi."""
        if self.weit == "mi":
            if meter < 0.25 * MEILE:
                return f"{meter / YARD:.0f} yd"
            return komma(f"{meter / MEILE:.1f} mi")
        return (komma(f"{meter / 1000:.1f} km") if meter >= 1000
                else f"{meter:.0f} m")

    def tempo(self, kmh, einheit=True):
        mph = self.opt["e_tempo"] == "mph"
        zahl = f"{kmh * 1000 / MEILE if mph else kmh:.0f}"
        return f"{zahl} {'mph' if mph else 'km/h'}" if einheit else zahl

    def leistung(self, watt):
        if self.opt["e_tempo"] == "mph":
            return f"{watt / 745.7:.0f} hp"
        return f"{watt / 735.5:.0f} PS"

    def drehmoment(self, nm):
        if self.opt["e_tempo"] == "mph":
            return f"{nm * 0.737562:.0f} lb-ft"
        return f"{nm:.0f} Nm"

    def druck(self, bar):
        if self.opt["e_tempo"] == "mph":
            return f"{bar / 0.0689476:.0f} psi"
        return komma(f"{bar:.1f} bar")

    def sprint(self, werte):
        """(Beschriftung, Zeit) für 0 auf 100 km/h oder 0 auf 60 mph."""
        mph = self.opt["e_tempo"] == "mph"
        zeit = werte.get("t60" if mph else "t100")
        return ("0 auf 60 mph" if mph else "0 auf 100 km/h",
                komma(f"{zeit:.1f} s") if zeit else "–")

    def tank(self, anteil):
        art = self.opt["e_tank"]
        if art in TANK:
            return komma(f"{anteil * TANK[art]:.1f} "
                         f"{'l' if art == 'liter' else 'gal'}")
        return f"{anteil * 100:.0f} %"

    def spritpreis(self, je_prozent):
        if not je_prozent:
            return "gratis"
        art = self.opt["e_tank"]
        if art in TANK:
            return komma(f"{je_prozent * 100 / TANK[art]:.2f} € je "
                         f"{'Liter' if art == 'liter' else 'Gallone'}")
        return komma(f"{je_prozent:.2f} € je %")

    def zaehler(self, name, wert, ziel):
        """Fortschritt "wert/ziel", bei Kilometern umgerechnet."""
        if name == "km" and self.weit == "mi":
            return komma(f"{self.km(wert):.1f}/{self.km(ziel):.1f}")
        return f"{int(wert)}/{ziel}"

    def aufgabe(self, text, name, ziel):
        if name == "km" and self.weit == "mi":
            return text.format(komma(f"{self.km(ziel):.1f}")).replace("km", "mi")
        return text.format(ziel)

    def geld(self, text):
        """In jedem angezeigten Text: 5000 € wird 5.000 €, dann das Zeichen."""
        if "€" not in text:
            return text
        text = re.sub(r"(?<![\d.,])\d{4,}(?= €)",
                      lambda m: sprache.tausend(m[0]), text)
        text = re.sub(r"(?<!\w)-(?=[\d.,\u00a0]+ €)", "−", text)  # richtiges Minus
        return text.replace("€", self.opt["e_geld"])
