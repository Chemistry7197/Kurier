"""Release notes from CHANGELOG.txt, English first, then German."""
import hashlib
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
from kurier_pfade import VERSION  # noqa: E402

START = {
    "English": """Unofficial fan project for Forza Horizon 6 on PC. Kurier only reads Forza's own Data Out telemetry.

1. Download the ZIP below, unpack it anywhere and start **Kurier.exe**.
2. In Forza under "HUD and Gameplay": Data Out **On**, IP `127.0.0.1`, port `5607`.
3. Windows may show a warning because the program is not signed: "More info", "Run anyway".

Updating: quit Kurier with F10 and replace the program folder. Your progress is stored separately.""",
    "Deutsch": """Inoffizielles Fanprojekt für Forza Horizon 6 auf dem PC. Kurier liest nur die Telemetrie, die Forza selbst über Data Out sendet.

1. ZIP unten herunterladen, irgendwo entpacken und **Kurier.exe** starten.
2. In Forza unter „HUD und Gameplay“: Data Out **An**, IP `127.0.0.1`, Port `5607`.
3. Windows warnt vielleicht, weil das Programm keine Signatur hat: „Weitere Informationen“, „Trotzdem ausführen“.

Update: Kurier mit F10 beenden und den Programmordner ersetzen. Dein Spielstand liegt getrennt davon.""",
}


def abschnitt(text):
    block = text.split(f"\n{VERSION} (")[1].split("\n", 1)[1]
    block = re.split(r"\n\d+\.\d+\.\d+ \(|\n=====|\nOlder versions", block)[0].strip()
    block = re.sub(r"\n  (?=\S)", " ", block)
    return re.sub(r"(?m)^([A-Z]\w+)$", r"\n**\1**\n", block).strip()


log = (WURZEL / "CHANGELOG.txt").read_text("utf-8-sig").replace("\r", "")
englisch, deutsch = log.split("==================== DEUTSCH")
print("\n\n---\n\n".join(
    f"## {name}\n\n{START[name]}\n\n### {VERSION}\n\n{abschnitt(teil)}"
    for name, teil in (("English", englisch), ("Deutsch", deutsch))))
for paket in (WURZEL / "fertig").glob("Kurier-*.zip"):
    print(f"\nSHA-256 `{hashlib.sha256(paket.read_bytes()).hexdigest()}`")
