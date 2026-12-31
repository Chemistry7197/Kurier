"""Languages. / Sprachen.

The game logic works with the German texts; they are only translated when drawn.
sprachen/xx.json maps German -> translation, {} stands for a value.
Die Spiellogik arbeitet mit den deutschen Texten, übersetzt wird erst beim Zeichnen.
"""
import ctypes
import json
import locale
import os
import re

import kurier_pfade

ORDNER = kurier_pfade.PROGRAMM / "sprachen"
SPRACHEN = {"en": "English", "de": "Deutsch", "es": "Español", "fr": "Français",
            "pt": "Português"}
# Tausender- und Dezimalzeichen
ZEICHEN = {"en": (",", "."), "fr": ("\u00a0", ",")}
WINDOWS = {0x07: "de", 0x09: "en", 0x0A: "es", 0x0C: "fr", 0x16: "pt"}
TRENNER = re.compile(r"(  ·  | · | {2,}|\. |: |, )")
MERKEN = 4000  # so viele Ergebnisse, dann von vorn


class Fertig(str):
    """Schon übersetzt, nicht noch einmal anfassen."""


aktiv, tausender, komma = "de", ".", ","
texte, muster, gemerkt = {}, [], {}


def vom_system():
    """Sprache von Windows, sonst Englisch. KURIER_SPRACHE=fr zum Ausprobieren."""
    if os.environ.get("KURIER_SPRACHE") in SPRACHEN:
        return os.environ["KURIER_SPRACHE"]
    try:
        return WINDOWS.get(
            ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")
    except (AttributeError, OSError):
        kurz = (locale.getlocale()[0] or "")[:2].lower()
        return kurz if kurz in SPRACHEN else "en"


def setzen(wahl):
    """"auto" oder ein Schlüssel aus SPRACHEN."""
    global aktiv, tausender, komma, texte, muster, gemerkt
    neu = wahl if wahl in SPRACHEN else vom_system()
    woerter = {}
    if neu != "de":
        try:
            woerter = json.loads((ORDNER / f"{neu}.json").read_text("utf-8"))
        except (OSError, ValueError):
            neu = "de"
    aktiv = neu
    tausender, komma = ZEICHEN.get(neu, (".", ","))
    texte, gemerkt, muster = woerter, {}, []
    for deutsch, fremd in woerter.items():
        # "Kaputt: " und ", dann " bekommen im Spiel noch etwas angehängt
        if deutsch[0] in ", ":
            deutsch, fremd = "{}" + deutsch, "{}" + fremd
        if deutsch[-1] == " ":
            deutsch, fremd = deutsch + "{}", fremd + "{}"
        if "{}" in deutsch:
            fest = deutsch.replace("{}", "")
            regel = "(.+?)".join(map(re.escape, deutsch.split("{}")))
            muster.append((len(fest), max(deutsch.split("{}"), key=len),
                           re.compile(regel, re.DOTALL), fremd))
    # Erst Sätze mit festem Anfang, dann die mit dem meisten Text
    muster.sort(key=lambda m: (m[2].pattern.startswith("("), -m[0]))


def t(text):
    """Text in der gewählten Sprache. Unbekanntes bleibt, wie es ist."""
    if not texte or isinstance(text, Fertig) or not text:
        return text
    if text not in gemerkt:
        if len(gemerkt) > MERKEN:
            gemerkt.clear()
        gemerkt[text] = Fertig(uebersetzen(text))
    return gemerkt[text]


def uebersetzen(text):
    if text in texte:
        return texte[text]
    if not re.search(r"[^\W\d_]", text):  # nur Zahlen und Zeichen
        return text
    for _, anker, regel, fremd in muster:
        treffer = anker in text and regel.fullmatch(text)
        if treffer:
            werte = [t(wert) for wert in treffer.groups()]
            teile = fremd.split("{}")
            return "".join(a + b for a, b in zip(teile, [*werte, ""]))
    if text.isupper() and text.capitalize() in texte:
        return texte[text.capitalize()].upper()
    if text[-1] == "." and text[:-1] in texte:
        return texte[text[:-1]] + "."
    kern = text.strip()
    if kern != text and kern:
        return text.replace(kern, t(kern), 1)
    teile = TRENNER.split(text)  # zusammengesetzte Zeilen
    if len(teile) > 1:
        satz = [teil if i % 2 else t(teil + "." if zeichen(teile, i) else teil)
                for i, teil in enumerate(teile)]
        return "".join(
            s[:-1] if not i % 2 and zeichen(teile, i) and s.endswith(".") else s
            for i, s in enumerate(satz))
    return text


def zeichen(teile, i):
    """Gehört hinter diesen Teil ein Punkt? Der steckt noch im Trenner."""
    return i + 1 < len(teile) and teile[i + 1] == ". "


def tausend(wert):
    """12.345 oder 12,345, je nach Sprache."""
    return f"{int(wert):,}".replace(",", tausender)


def dezimal(text):
    """Komma statt Punkt, wo man das so schreibt."""
    return text.replace(".", komma)
