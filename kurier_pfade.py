"""Wo liegt was? Als EXE: Programm und Spielstand getrennt.

Python-Version: alles im selben Ordner wie bisher.
EXE:            Spielstand in %LOCALAPPDATA%\\Kurier, Karte fest im Programm.
Deine EXE:      Neben ihr liegt "entwickler.txt" mit deinem Projektordner. Dann
                gelten Spielstand und Karte von dort und du kannst Orte setzen.
"""
import os
import shutil
import sys
from pathlib import Path

VERSION = "0.16.0"
EXE = bool(getattr(sys, "frozen", False))
ZETTEL = "entwickler.txt"


def projektordner():
    """Ordner aus entwickler.txt neben der EXE, bei Spielern None."""
    if not EXE:
        return None
    try:
        text = (Path(sys.executable).parent / ZETTEL).read_text("utf-8").strip()
    except (OSError, ValueError):
        return None
    ordner = Path(text)
    return ordner if text and (ordner / "kurier_horizon.py").exists() else None


PROJEKT = projektordner()
# Orte setzen geht nie in der EXE für Spieler
ENTWICKLER = bool(PROJEKT) if EXE else "--dev" in sys.argv

PROGRAMM = Path(sys._MEIPASS if EXE else Path(__file__).parent)
DATEN = PROJEKT or (Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Kurier"
                    if EXE else PROGRAMM)

# Diese Dateien machst du als Entwickler, Spieler bekommen sie fertig dazu
KARTE = ("kurier_ziele.json", "kurier_tankstellen.json",
         "kurier_werkstaetten.json", "kurier_blitzer.json",
         "kurier_ortsnamen.json")


def karte(name):
    """Ort einer Kartendatei."""
    return PROGRAMM / "karte" / name if EXE and not PROJEKT else DATEN / name


def umziehen(quellen=None):
    """Erster Start der EXE: Spielstand der Python-Version übernehmen."""
    if not EXE or PROJEKT:
        return None
    DATEN.mkdir(parents=True, exist_ok=True)
    if any(DATEN.glob("kurier_*.json")):
        return None
    hier = Path(sys.executable).parent
    for quelle in quellen or (hier, *list(hier.parents)[:3],
                              Path("C:/fh6-kurier")):
        if not (quelle / "kurier_karriere.json").exists():
            continue
        for datei in quelle.glob("kurier_*.json"):
            if datei.name not in KARTE:
                shutil.copy2(datei, DATEN / datei.name)
        return quelle
    return None
