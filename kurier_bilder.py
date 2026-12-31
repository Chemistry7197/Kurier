"""Welches Bild gehört zu wem? Eigene Zeichnungen im Ordner "bilder".

Neue Figur: PNG als bilder/figur_name.png speichern und unten eintragen.
"""
import kurier_pfade

ORDNER = kurier_pfade.PROGRAMM / "bilder"
FIGUR_HOCH = 998 / 840  # Höhe geteilt durch Breite, bei allen Figuren gleich

# Name im Spiel: (Datei, Hintergrund: tag, abend, nacht, kirsche, werkstatt)
FIGUREN = {
    "Oma Sato": ("oma_sato", "kirsche"),
    "Koch Daichi": ("koch_daichi", "abend"),
    "DJ Mika": ("dj_mika", "tag"),
    "Dr. Hayashi": ("dr_hayashi", "tag"),
    "Tuner Kenji": ("tuner_kenji", "werkstatt"),
    "Frau Mori": ("frau_mori", "kirsche"),
    "Chefin Rin": ("chefin_rin", "abend"),
    "Unbekannt": ("unbekannt", "nacht"),
    "Zentrale": ("zentrale", "tag"),
    "Goro": ("goro", "werkstatt"),
    "Mechaniker": ("mechaniker", "werkstatt"),
    "Polizei": ("polizei", "nacht"),
    "Chauffeur": ("chauffeur", "tag"),
    "Bank": ("bank", "tag"),
    "Radio": ("radio", "nacht"),
    "Räuber": ("raeuber", "nacht"),
    "Trucker Bo": ("trucker_bo", "abend"),
    "Trucker Aiko": ("trucker_aiko", "tag"),
    "Trucker Gin": ("trucker_gin", "abend"),
    "Taro": ("taro", "abend"),
    "Hana": ("hana", "tag"),
    "Blitz-Kaito": ("blitz_kaito", "tag"),
    "Mio": ("mio", "abend"),
    "Der Schatten": ("der_schatten", "nacht"),
    "Yuki": ("yuki", "kirsche"),
    "Ren": ("ren", "tag"),
    "Aoi": ("aoi", "tag"),
    "Haru": ("haru", "abend"),
    "Sora": ("sora", "kirsche"),
    "Nao": ("nao", "tag"),
    "Riku": ("riku", "nacht"),
    "Emi": ("emi", "kirsche"),
    "Mei": ("mei", "kirsche"),
    "Kenta": ("kenta", "tag"),
    "Lina": ("lina", "tag"),
    "Tom": ("tom", "tag"),
    "Daiki": ("daiki", "abend"),
    "Nora": ("nora", "tag"),
    "Shun": ("shun", "tag"),
    "Ella": ("ella", "abend"),
    "Ryo": ("ryo", "werkstatt"),
    "Finn": ("finn", "tag"),
    "Kana": ("kana", "abend"),
    "Ben": ("ben", "werkstatt"),
    "Yumi": ("yumi", "tag"),
    "Herr Ota": ("herr_ota", "abend"),
    "Emma": ("emma", "kirsche"),
    "Kazu": ("kazu", "nacht"),
    "Frau Ishii": ("frau_ishii", "tag"),
    "Leo": ("leo", "abend"),
    "Nana": ("nana", "kirsche"),
    "Toshi": ("toshi", "tag"),
    "Mia": ("mia", "abend"),
    "Professor Abe": ("professor_abe", "kirsche"),
    "Jin": ("jin", "nacht"),
    "Sakura": ("sakura", "kirsche"),
    "Star": ("star", "nacht"),
    "Sanitäter": ("sanitaeter", "tag"),
    "Konditorin": ("konditorin", "kirsche"),
    "Pannenfahrer": ("pannenfahrer", "abend"),
    "Besitzer": ("besitzer", "abend"),
    "Fan": ("fan", "nacht"),
}
# Diese Sprecher benutzen das Bild von jemand anderem
GLEICH = {
    "Abschlepper Goro": "Goro", "Polizeifunk": "Polizei", "Versicherung": "Bank",
    "Praxis": "Dr. Hayashi", "Konditorei": "Konditorin", "Küche": "Koch Daichi",
    "Pannenauto": "Pannenfahrer", "Fans": "Fan",
}
# Sprecher ohne Gesicht bekommen ein Symbol
SPRECHER = {"Bordcomputer": "auto"}
# Alle Aufkleber: bilder/ding_name.png
AUFKLEBER = (
    "abschleppen", "auto", "blitzer", "bremsen", "designer_uhren", "eil",
    "fahrwerk", "flagge", "funk", "geldtransport", "glueck", "handy", "haus",
    "herzbrief", "kameras", "karte", "kasko", "klemmbrett", "krone", "lizenz",
    "lkw", "maske", "mechaniker", "medaille", "mond", "oel", "paket", "pokal",
    "ramen", "reifen", "retro_konsolen", "sammelkarten", "schluessel", "schutz",
    "sneaker", "spartank", "sparschwein", "stapel", "stoppschild", "tankstelle",
    "torii", "trinkgeld", "tuningteile", "villa", "werkzeug", "zahnrad",
    "zeitpuffer")
# Name im Spiel -> Aufkleber
DINGE = {
    "Reifen": "reifen", "Öl": "oel", "Bremsen": "bremsen",
    "Fahrwerk": "fahrwerk", "Trinkgeld": "trinkgeld",
    "Spartank": "spartank", "Zeitpuffer": "zeitpuffer", "Lizenz": "lizenz",
    "Sammelkarten": "sammelkarten", "Retro-Konsolen": "retro_konsolen",
    "Tuningteile": "tuningteile", "Sneaker": "sneaker", "Kameras": "kameras",
    "Designer-Uhren": "designer_uhren", "Tankstelle": "tankstelle",
    "Mechaniker": "mechaniker", "Haus": "haus", "Villa": "villa",
    "Geldtransport": "geldtransport"}
# Job -> Symbol
JOBS = {
    "Kurier": "kurier", "Express": "express", "Torte": "torte", "Taxi": "taxi",
    "Tour": "tour", "Überführung": "ueberfuehrung", "Heiße Ware": "heisse_ware",
    "Nachtlieferung": "nachtlieferung", "Krankentransport": "krankentransport",
    "Fernfahrt": "fernfahrt", "Abschleppdienst": "abschleppdienst",
    "Rennen": "rennen", "Geldtransport": "geldtransport",
    "Bergpost": "bergpost", "Driftshow": "driftshow",
    "Klassikfahrt": "klassikfahrt", "VIP-Shuttle": "vip", "Konvoi": "konvoi",
    "Räuberjagd": "jagd"}
# Job -> Aufkleber, wenn kein Kunde zu sehen ist
JOBDING = {
    "Kurier": "paket", "Express": "eil", "Torte": "herzbrief", "Taxi": "handy",
    "Tour": "stapel", "Überführung": "schluessel", "Heiße Ware": "maske",
    "Nachtlieferung": "ramen", "Krankentransport": "schutz", "Fernfahrt": "lkw",
    "Abschleppdienst": "abschleppen", "Rennen": "flagge",
    "Geldtransport": "geldtransport", "Bergpost": "torii", "Driftshow": "reifen",
    "Klassikfahrt": "auto", "VIP-Shuttle": "krone", "Konvoi": "lkw",
    "Räuberjagd": "maske"}
# Gebiet -> (Stempel, Farbe der Stempeltinte)
STEMPEL = {
    "Hokubu": ("stempel_hokubu", "#1c7fe0"), "Ito": ("stempel_ito", "#1c5fe0"),
    "Legend Island": ("stempel_legend_island", "#ff2d87"),
    "Minamino": ("stempel_minamino", "#19944b"),
    "Nangan": ("stempel_nangan", "#0f8f9c"),
    "Ohtani": ("stempel_ohtani", "#ff6a2b"),
    "Shimanoyama": ("stempel_shimanoyama", "#19944b"),
    "Sotoyama": ("stempel_sotoyama", "#7a3fe0"),
    "Takashiro": ("stempel_takashiro", "#e8232f"),
    "Tokyo City": ("stempel_tokyo_city", "#e8232f")}
# Erfolg -> Symbol
ERFOLGE = {"fahrten": "kurier", "km": "tempo", "sauber": "haken_kreis",
           "beste_serie": "feuerwerk", "note_s": "drift", "flucht": "jagd"}
# Teil -> Warnlampe am Tacho
LAMPEN = {"Reifen": "drift", "Öl": "motor", "Bremsen": "bremse",
          "Fahrwerk": "feder"}
# Symbole, die der Code sonst noch benutzt
SYMBOLE = (
    "aufgaben", "auto", "blitzer", "bremse", "crash", "drift",
    "einstellungen", "erfolge", "extras", "feder", "feld", "feuerwerk",
    "firma", "flamme_level", "funk", "gebiete", "geliefert", "geschaeft",
    "geschenk", "glueck", "haken", "haken_kreis", "haus", "herz", "hoch",
    "info", "internet", "jobs", "kalender", "kanister", "karte", "kopieren",
    "kredit", "kreuz", "kunden", "kurve", "links", "lizenz", "maus", "mond",
    "motor", "muenzen", "nacht", "navi", "neu", "note", "online", "ort",
    "panne", "person", "pinsel", "plus", "pokal", "polizei", "radio",
    "rechts", "runter", "sammlung", "schild", "schloss", "schwarzmarkt",
    "sonne", "sprit", "spruch", "stern", "stoppuhr", "story", "tank",
    "tasche", "team", "tempo", "titel", "ton", "tuer", "turbo", "uhr",
    "upgrade", "warnung", "weiter", "wellen", "wenden", "werkstatt",
    "werkzeug", "wlan", "ziel", "zurueck")
MUSTER = ("paket", "pfeile", "punkte", "streifen", "wellen")
LOGOS = ("logo_hell", "logo_dunkel", "logo_zeichen", "zeiger")


def figur(name):
    """(Bild der Figur, Bild vom Hintergrund) oder None ohne Figur."""
    eintrag = FIGUREN.get(GLEICH.get(name, name))
    return ("figur_" + eintrag[0], "ort_" + eintrag[1]) if eintrag else None


def ding(name):
    return "ding_" + DINGE.get(name, name)


def datei(bild):
    return ORDNER / f"{bild}.png"


def alle():
    """Namen aller Bilder, die Kurier benutzt."""
    namen = ["figur_" + b for b, _ in FIGUREN.values()]
    namen += ["ort_" + o for _, o in FIGUREN.values()]
    namen += ["ding_" + d for d in {*AUFKLEBER, *DINGE.values()}] + list(LOGOS)
    namen += ["muster_" + m for m in MUSTER]
    namen += ["sym_" + s for s in (*SYMBOLE, *JOBS.values(),
                                   *(s for s, _ in STEMPEL.values()))]
    return sorted(set(namen))


def fehlende():
    return [n for n in alle() if not datei(n).exists()]
