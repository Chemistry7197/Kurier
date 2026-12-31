"""Aussehen von Kurier: setzt HUD, Menü und alle Seiten zusammen (ohne Qt).

horizon_basis      Fläche, Fokus, Kacheln, Knöpfe
horizon_figuren    Figuren, Aufkleber, PI-Plakette
horizon_menue      Rahmen vom Menü, Blättern, Maus und Tasten
horizon_hub        die Reiter mit ihren Kacheln
horizon_karriere, horizon_autos, horizon_firma, horizon_shop, horizon_online,
horizon_optionen   die Seiten dahinter
horizon_hud        alles, was du beim Fahren siehst
"""
import ctypes

import kurier_menu as km
import kurier_pfade
import kurier_schnell
from horizon_autos import Autos
from horizon_firma import Firma
from horizon_hub import Hub
from horizon_hud import Hud
from horizon_karriere import Karriere
from horizon_online import Online
from horizon_optionen import Optionen
from horizon_shop import Shop

glas, pro = km.glas, km.pro

# Name auf dem Schirm -> Funktion hub_...
REITER = {"Karriere": "karriere", "Autos": "autos", "Mein Kurier": "kurier",
          "Shop": "shop", "Online": "online"}
if pro.v2.ENTWICKLER:
    REITER["Orte"] = "orte"
# Seite -> (Funktion, Unterseiten)
SEITEN = {
    "Story": ("story", ()),
    "Jobbörse": ("jobs", ()),
    "Navigation": ("navi", ()),
    "Tagesaufgaben": ("aufgabenseite", ()),
    "Erfolge": ("erfolge", ()),
    "Statistik": ("statistik", ()),
    "Mein Auto": ("autoseite", ()),
    "Werkstatt": ("werkstatt", ()),
    "Sammlung": ("sammlung", ()),
    "Lizenzen": ("lizenzen", ()),
    "Firma": ("firma", ()),
    "Stammkunden": ("kunden", ()),
    "Gebiete": ("gebiete", ()),
    "Titel": ("titelseite", ()),
    "Häuser": ("haeuser", ()),
    "Geschäfte": ("geschaefte", ("In der Nähe", "Tankstellen", "Mechaniker",
                                 "Deine")),
    "Extras": ("extras", ()),
    "Upgrades": ("upgrades", ()),
    "Schwarzmarkt": ("schwarzmarkt", ()),
    "Kredit": ("kredit", ()),
    "Multiplayer": ("multiplayer", ()),
    "Einstellungen": ("einstellungen", ("Anzeige", "Spiel", "Design",
                                        "Einheiten", "Steuerung")),
}


class Design(Hud, Karriere, Autos, Firma, Shop, Online, Optionen, Hub):
    REITER, HUBS, SEITEN = list(REITER), list(REITER.values()), SEITEN
    version = kurier_pfade.VERSION

    def __init__(self, spiel):
        self.spiel = spiel
        self.schnell = kurier_schnell.Schnell(spiel)
        super().__init__()

    @staticmethod
    def gedrueckt(code):
        """Ist die Taste mit diesem Windows-Code gerade unten?"""
        return bool(ctypes.windll.user32.GetAsyncKeyState(code) & 0x8000)
