"""Einstellungen und ihre Standardwerte.

Welche Werte es zur Auswahl gibt, steht in horizon_optionen.py.
"""
import kurier_grind as grind
import kurier_sprache as sprache

glas, pro = grind.glas, grind.pro
DATEI = pro.KALIB.with_name("kurier_einstellungen.json")
FASSUNG = 13  # seit Version 0.13 mit Credits und wählbarer Lautstärke

STANDARD = {"sprache": "auto", "groesse": 1.0, "deckkraft": 0.96, "farbe": "#ff2d87",
            "aufgaben": True, "ton": "normal", "sprit": True, "fassung": FASSUNG}


class Spiel(grind.Spiel):
    def __init__(self):
        super().__init__()
        gespeichert = pro.lies(DATEI, {})
        if gespeichert and gespeichert.get("fassung") != FASSUNG:
            gespeichert.update(e_geld="CR", fassung=FASSUNG, ton="normal"
                               if gespeichert.get("ton", True) else "aus")
        self.opt = {k: gespeichert.get(k, v) for k, v in STANDARD.items()}
        sprache.setzen(self.opt["sprache"])

    def ohne_sprit(self, funktion, *werte):
        """Ist der Verbrauch aus, gibt es kurz keine Tankstellen."""
        if self.opt["sprit"]:
            return funktion(*werte)
        stationen, self.stationen = self.stationen, []
        try:
            return funktion(*werte)
        finally:
            self.stationen = stationen

    def paket(self, daten):
        self.ohne_sprit(super().paket, daten)

    def lohn(self):
        return self.ohne_sprit(super().lohn)
