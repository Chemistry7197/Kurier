"""Frei wählbare Tasten. Gespeichert in kurier_tasten.json."""
import ctypes

import kurier_pro as pro

DATEI = pro.KALIB.with_name("kurier_tasten.json")

# Aktion: (Name im Menü, Standardtaste, nur für Entwickler)
AKTIONEN = {
    "schnell": ("Schnellmenü", 0x76, False),
    "hoch": ("Schnellmenü hoch", 0x21, False),
    "runter": ("Schnellmenü runter", 0x22, False),
    "ok": ("Schnellmenü bestätigen", 0x74, False),
    "menue": ("Menü", 0x2D, False),
    "hud": ("HUD aus und an", 0x72, False),
    "beenden": ("Kurier beenden", 0x79, False),
    "bremse": ("Bremse in Forza", 0x53, False),
}
HILFE = {
    "schnell": "Öffnen, eine Ebene zurück und schließen",
    "hoch": "Eine Zeile nach oben",
    "runter": "Eine Zeile nach unten",
    "ok": "Gewählte Zeile ausführen",
    "menue": "Dieses Menü öffnen und schließen",
    "hud": "Alles beim Fahren aus- und einblenden",
    "beenden": "Speichert und schließt Kurier",
    "bremse": "Deine Bremstaste auf der Tastatur, für Schäden",
}
NAMEN = {
    0x04: "Maus 3", 0x05: "Maus 4", 0x06: "Maus 5", 0x08: "Rück", 0x09: "Tab",
    0x0D: "Enter", 0x10: "Umschalt", 0x11: "Strg", 0x12: "Alt", 0x13: "Pause",
    0x14: "Feststell", 0x20: "Leer", 0x21: "Bild auf", 0x22: "Bild ab",
    0x23: "Ende", 0x24: "Pos1", 0x25: "Links", 0x26: "Hoch", 0x27: "Rechts",
    0x28: "Runter", 0x2C: "Druck", 0x2D: "Einfg", 0x2E: "Entf", 0x6A: "Num *",
    0x6B: "Num +", 0x6D: "Num -", 0x6E: "Num ,", 0x6F: "Num /",
    0x90: "Num", 0x91: "Rollen",
    **{0x60 + i: f"Num {i}" for i in range(10)},
    **{0x6F + i: f"F{i}" for i in range(1, 25)},
}
ESC = 0x1B
MENUE_TASTEN = {0x0D, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28}  # steuern das Menü
# Maus links/rechts, Windows-Tasten und doppelt gemeldete Tasten auslassen
NICHT = {0x01, 0x02, 0x03, 0x07, 0x5B, 0x5C, *range(0xA0, 0xA6), 0xE7, 0xFF}


def tastenname(code):
    if code in NAMEN:
        return NAMEN[code]
    if 0x30 <= code <= 0x39 or 0x41 <= code <= 0x5A:
        return chr(code)
    # Sonderzeichen hängen vom Tastaturlayout ab, deshalb Windows fragen
    zeichen = ctypes.windll.user32.MapVirtualKeyW(code, 2) & 0x7FFF
    return chr(zeichen).upper() if zeichen > 32 else f"Taste {code}"


class Tasten:
    def __init__(self):
        self.code = {a: w[1] for a, w in AKTIONEN.items()}
        for aktion, code in pro.lies(DATEI, {}).items():
            if (aktion in self.code and type(code) is int and 3 < code < 255
                    and code not in NICHT and code != ESC):
                self.code[aktion] = code
        self.fange = None  # Aktion, die gerade eine neue Taste bekommt
        self.unten = set()
        self.meldung = ""

    def name(self, aktion):
        return tastenname(self.code[aktion])

    def kappe(self, aktion):
        """Für Texte: Was in ⟦ ⟧ steht, erscheint als gezeichnete Taste."""
        return f"⟦{self.name(aktion)}⟧"

    def sichtbar(self):
        return [a for a, w in AKTIONEN.items()
                if pro.v2.ENTWICKLER or not w[2]]

    def aendern(self, aktion, gedrueckt):
        """Ab jetzt auf die neue Taste warten (gedrueckt = Tastenabfrage)."""
        self.fange, self.meldung = aktion, ""
        self.unten = {c for c in range(4, 255) if gedrueckt(c)}

    def pruefen(self, gedrueckt):
        """Neue Taste übernehmen. Gibt ihren Code zurück, sonst None."""
        for code in range(4, 255):
            if code in NICHT:
                continue
            if not gedrueckt(code):
                self.unten.discard(code)
            elif code not in self.unten:
                aktion, self.fange = self.fange, None
                if code != ESC:
                    self.setzen(aktion, code)
                return code
        return None

    def setzen(self, aktion, code):
        alt = self.code[aktion]
        andere = [a for a, c in self.code.items() if c == code and a != aktion]
        if andere and "bremse" in (aktion, andere[0]):  # gehört Forza, nie tauschen
            self.meldung = f"{tastenname(code)} ist schon belegt"
            return
        neu = {aktion: code, **{a: alt for a in andere}}
        if any(neu.get(a) in MENUE_TASTEN for a in ("menue", "beenden")):
            self.meldung = "Diese Taste steuert schon das Menü"
            return
        self.code.update(neu)  # doppelte Belegung: beide tauschen
        self.meldung = f"{AKTIONEN[aktion][0]}: {tastenname(code)}"
        if andere:
            self.meldung += (f"   ·   {AKTIONEN[andere[0]][0]} jetzt "
                             f"{tastenname(alt)}")
        pro.schreibe(DATEI, self.code)

    def zuruecksetzen(self):
        self.fange = None
        self.code = {a: w[1] for a, w in AKTIONEN.items()}
        self.meldung = "Alle Tasten wie am Anfang"
        pro.schreibe(DATEI, self.code)
