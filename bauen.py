"""Baut Kurier.exe und das fertige Paket zum Weitergeben. Nur unter Windows.

Start über "Exe bauen.bat". Ergebnis: Ordner "fertig" und das Symbol "Kurier"
auf dem Desktop.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import kurier_bilder
import kurier_pfade as pfade
import kurier_ton

HIER = Path(__file__).resolve().parent
BAU, FERTIG = HIER / "bau", HIER / "fertig"
# Große Teile von Qt, die Kurier nicht braucht
UNNOETIG = ["opengl32sw.dll", "Qt6Pdf.dll", "Qt6Qml*.dll", "Qt6Quick*.dll",
            "Qt6VirtualKeyboard.dll", "translations"]


def karte_sammeln():
    """Karte des Entwicklers prüfen und einpacken."""
    ziel = BAU / "karte"
    ziel.mkdir(parents=True)
    print("\nKarte:")
    for name in pfade.KARTE:
        try:
            daten = json.loads((HIER / name).read_text("utf-8"))
        except FileNotFoundError:
            daten = []
        except ValueError:
            sys.exit(f"{name} ist beschädigt. Starte einmal den Entwicklermodus, "
                     "dann wird die Sicherung geladen.")
        (ziel / name).write_text(json.dumps(daten, separators=(",", ":")), "utf-8")
        titel = name[7:-5].capitalize()
        print(f"  {titel:14} {len(daten):6}" + ("" if daten else "   <- noch leer!"))


def dateien_sammeln():
    """Nur was Kurier benutzt, Reste aus alten Versionen bleiben draußen."""
    schrift = [d.name for d in (HIER / "schrift").glob("Kurier*.otf")]
    for ordner, namen in (("bilder", [f"{n}.png" for n in kurier_bilder.alle()]),
                          ("schrift", [*schrift, "OFL.txt"]),
                          ("toene", kurier_ton.dateien())):
        (BAU / ordner).mkdir()
        for name in namen:
            shutil.copy(HIER / ordner / name, BAU / ordner / name)


def versionsdatei():
    zahlen = tuple(int(z) for z in re.findall(r"\d+", pfade.VERSION))
    zahlen = (zahlen + (0, 0, 0, 0))[:4]
    texte = {"CompanyName": "Kurier", "FileDescription": "Kurier für Forza Horizon 6",
             "FileVersion": pfade.VERSION, "InternalName": "Kurier",
             "OriginalFilename": "Kurier.exe", "ProductName": "Kurier",
             "ProductVersion": pfade.VERSION,
             "Comments": "Inoffizielles Fanprojekt, liest nur Data Out"}
    eintraege = ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in texte.items())
    datei = BAU / "version.txt"
    datei.write_text(
        f"VSVersionInfo(ffi=FixedFileInfo(filevers={zahlen}, prodvers={zahlen}, "
        "mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, "
        "date=(0, 0)), kids=[StringFileInfo([StringTable('040704B0', "
        f"[{eintraege}])]), VarFileInfo([VarStruct('Translation', [1031, 1200])])])",
        "utf-8")
    return datei


def befehl(version):
    teile = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
             "--onedir", "--windowed", "--noupx", "--name", "Kurier",
             "--icon", HIER / "kurier.ico", "--version-file", version,
             "--distpath", BAU / "dist", "--workpath", BAU / "arbeit",
             "--specpath", BAU]
    for datei in ("autos.json", "strassen.json", "kurier.ico", "README.txt",
                  "LIESMICH.txt", "LIZENZEN.txt", "CHANGELOG.txt"):
        teile += ["--add-data", f"{HIER / datei};."]
    teile += ["--add-data", f"{HIER / 'sprachen'};sprachen"]
    for ordner in ("bilder", "schrift", "toene"):
        teile += ["--add-data", f"{BAU / ordner};{ordner}"]
    teile += ["--add-data", f"{BAU / 'karte'};karte"]
    for name in ("tkinter", "unittest", "pydoc", "numpy", "PIL"):
        teile += ["--exclude-module", name]
    return [str(t) for t in [*teile, HIER / "kurier_horizon.py"]]


def abspecken(ordner):
    qt = ordner / "_internal" / "PySide6"
    for muster in UNNOETIG:
        for teil in list(qt.glob(muster)):
            shutil.rmtree(teil) if teil.is_dir() else teil.unlink()


def laeuft_schon():
    """Kurier belegt seinen Port, solange es läuft."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.bind(("0.0.0.0", 5607))
        except OSError:
            return True
    return False


# Die Pfade kommen über die Umgebung, so stören keine Sonderzeichen
VERKNUEPFUNG = """
$ordner = [Environment]::GetFolderPath('Desktop')
$link = (New-Object -ComObject WScript.Shell).CreateShortcut(
    (Join-Path $ordner 'Kurier.lnk'))
$link.TargetPath = $env:KURIER_ZIEL
$link.Arguments = $env:KURIER_ARGUMENTE
$link.WorkingDirectory = $env:KURIER_ORDNER
$link.IconLocation = $env:KURIER_SYMBOL
$link.Description = 'Kurier'
$link.Save()
"""


def desktop_symbol(ziel, argumente="", ordner=HIER):
    """Symbol "Kurier" auf den Desktop legen oder umstellen."""
    umgebung = {**os.environ, "KURIER_ZIEL": str(ziel),
                "KURIER_ARGUMENTE": argumente, "KURIER_ORDNER": str(ordner),
                "KURIER_SYMBOL": f"{HIER / 'kurier.ico'},0"}
    try:
        lauf = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-Command", "$ErrorActionPreference = 'Stop'\n" + VERKNUEPFUNG],
            env=umgebung, capture_output=True, timeout=60)
        return lauf.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def main():
    if sys.platform != "win32":
        sys.exit("Eine EXE für Windows lässt sich nur unter Windows bauen.")
    if laeuft_schon():
        sys.exit("Kurier läuft noch. Beende es mit F10 und starte noch einmal.")
    # Bis die EXE fertig ist, startet das Symbol die Python-Version ohne Fenster
    fensterlos = Path(sys.executable).with_name("pythonw.exe")
    if fensterlos.exists() and desktop_symbol(
            fensterlos, f'"{HIER / "kurier_horizon.py"}" --dev'):
        print('Auf dem Desktop liegt jetzt "Kurier". Das geht auch, falls beim '
              "Bauen etwas schiefgeht.")
    shutil.rmtree(BAU, ignore_errors=True)
    BAU.mkdir()
    karte_sammeln()
    dateien_sammeln()
    print(f"\nKurier {pfade.VERSION} wird gebaut, das dauert ein paar Minuten ...")
    lauf = subprocess.run(befehl(versionsdatei()), capture_output=True, text=True,
                          errors="replace")
    (HIER / "bau_protokoll.txt").write_text(lauf.stdout + lauf.stderr, "utf-8")
    if lauf.returncode:
        print(lauf.stderr[-1500:])
        sys.exit("Bauen ging schief. Schick mir die Datei bau_protokoll.txt.")
    programm = BAU / "dist" / "Kurier"
    abspecken(programm)

    print("Selbsttest ...")
    try:
        test = subprocess.run([str(programm / "Kurier.exe"), "--pruefen"],
                              timeout=90).returncode
    except (OSError, subprocess.TimeoutExpired) as fehler:
        test = fehler
    if test != 0:
        sys.exit(f"Die EXE startet nicht richtig ({test}). Schick mir "
                 r"%LOCALAPPDATA%\Kurier\kurier_fehler.txt und bau_protokoll.txt.")

    for datei in ("README.txt", "LIESMICH.txt", "LIZENZEN.txt",
                  "CHANGELOG.txt"):
        shutil.copy2(HIER / datei, programm / datei)
    shutil.rmtree(FERTIG, ignore_errors=True)
    FERTIG.mkdir()
    shutil.move(str(programm), str(FERTIG / "Kurier"))
    paket = shutil.make_archive(str(FERTIG / f"Kurier-{pfade.VERSION}"), "zip",
                                FERTIG, "Kurier")
    # Erst nach dem Packen: Nur deine EXE darf Orte setzen
    meine = FERTIG / "Kurier"
    (meine / pfade.ZETTEL).write_text(str(HIER), "utf-8")
    symbol = desktop_symbol(meine / "Kurier.exe", ordner=meine)
    shutil.rmtree(BAU, ignore_errors=True)
    groesse = Path(paket).stat().st_size / 1e6
    print("\nFertig und getestet.\n  Starten:     "
          + ('Symbol "Kurier" auf dem Desktop' if symbol
             else str(meine / "Kurier.exe"))
          + f"\n  Weitergeben: {paket}  ({groesse:.0f} MB)")


if __name__ == "__main__":
    main()
