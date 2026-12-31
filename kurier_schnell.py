"""Schnellmenü im HUD: eine Taste öffnet es, zwei wählen, eine bestätigt."""
import math

import kurier_bilder
import kurier_handel as handel
import kurier_sprache as sprache

laden, leben, pro = handel.laden, handel.leben, handel.pro
SICHTBAR = 6  # so viele Zeilen passen ins Bild


def navi_bild(name, zusatz):
    """Symbol für ein Ziel in der Navigation."""
    if "ankstelle" in name:
        return "tank"
    if zusatz == "Freund" or name.startswith("Treffpunkt"):
        return "person"
    return {"Mechaniker": "werkstatt", "Verlorenes Paket": "kurier",
            "Schwarzmarkt": "schwarzmarkt"}.get(name) or {
                "Eigener Ort": "stern", "Dein Haus": "haus"}.get(zusatz, "ort")


class Eintrag:
    def __init__(self, text, aktion=None, unter="", rechts="", farbe=None,
                 seite=None, bleibt=False, symbol="weiter"):
        self.text, self.aktion, self.unter = text, aktion, unter
        self.rechts, self.farbe, self.seite = rechts, farbe, seite
        self.bleibt = bleibt  # Menü nach der Aktion offen lassen
        self.symbol = symbol  # Bild links, siehe bilder/sym_*.png


class Schnell:
    def __init__(self, spiel):
        self.spiel, self.stapel, self.wahl = spiel, [], 0

    # im Hauptprogramm mit kurier_ton.py verbunden
    @staticmethod
    def ton(name):
        pass

    @property
    def offen(self):
        return bool(self.stapel) or not self.spiel.starter

    # ---------- Tasten ----------
    def umschalten(self):
        """Öffnen, in einer Unterseite zurück, sonst schließen."""
        if not self.spiel.starter:
            return
        if self.stapel:
            self.stapel.pop()
        else:
            self.stapel = ["haupt"]
        self.wahl = 0
        self.ton("seite" if self.stapel == ["haupt"] else "zurueck")

    def schliessen(self):
        self.stapel, self.wahl = [], 0

    def bewegen(self, schritt):
        if self.offen:
            anzahl = len(self.inhalt()[1])
            self.wahl = (self.wahl + schritt) % anzahl if anzahl else 0
            self.ton("tick")

    def ok(self):
        if not self.offen:
            return
        eintraege = self.inhalt()[1]
        if not eintraege:
            return
        e = eintraege[min(self.wahl, len(eintraege) - 1)]
        self.ton("ok")
        if e.seite:
            if e.aktion:
                e.aktion()
            self.stapel.append(e.seite)
            self.wahl = 0
            return
        if not e.bleibt:
            self.schliessen()
        e.aktion()
        if e.bleibt and self.stapel and self.stapel[-1] == "jobs":
            self.wahl = 0  # gleich der erste neue Auftrag

    # ---------- Seiten ----------
    def inhalt(self):
        """(Titel, [Eintrag])"""
        if not self.spiel.starter:
            return "Dein Startauto", [
                Eintrag(n, lambda n=n: self.spiel.waehle(n), v, symbol="auto")
                for n, v in pro.v2.STARTER.items()]
        return {"haupt": self.haupt, "jobs": self.jobs, "navi": self.navi,
                "abbruch": self.abbruch, "freunde": self.freunde,
                "sprueche": self.sprueche, "orte": self.orte,
                "kaufen": self.kaufen, "verkaufen": self.verkaufen}[
                    self.stapel[-1] if self.stapel else "haupt"]()

    def neue_jobs(self):
        self.spiel.angebote = []
        self.spiel.boerse()

    def haupt(self):
        s, e = self.spiel, []
        hier = s.geschaeft_hier()
        if s.haken:
            e.append(Eintrag("Abschleppwagen abbestellen", s.wagen_rufen,
                             symbol="kreuz"))
        elif s.braucht_hilfe() and s.wagen_ziel() and not s.an_werkstatt():
            e.append(Eintrag("Zur Werkstatt abschleppen", s.wagen_rufen,
                             "Danach ist alles repariert",
                             f"{s.wagen_preis()} €", symbol="abschleppdienst"))
        if s.an_werkstatt() and not s.auftrag:
            kosten = sum(map(s.kosten_teil, leben.TEILE)) if s.auto else 0
            if kosten:
                e.append(Eintrag("Auto warten",
                                 lambda: s.warten(list(leben.TEILE)),
                                 "Alle Teile wie neu", f"{kosten} €",
                                 symbol="werkstatt"))
        if s.ereignis_geht():
            fund = s.ereignis["art"] == "fund"
            e.append(Eintrag("Verlorenes Paket suchen" if fund else
                             "Eilpaket annehmen", s.ereignis_annehmen,
                             "Route dorthin" if fund else "Doppelter Lohn",
                             f"{s.ereignis['geld']} €" if fund else "",
                             symbol="kurier" if fund else "express"))
        haendler = s.haendler_hier()
        if haendler:
            frei = s.platz() - s.geladen()
            e.append(Eintrag("Schwarzmarkt: kaufen", seite="kaufen",
                             unter=f"{frei} {'Platz' if frei == 1 else 'Plätze'} "
                             "frei", symbol="schwarzmarkt"))
            if s.geladen():
                e.append(Eintrag("Schwarzmarkt: verkaufen",
                                 unter=f"{s.geladen()} Teile dabei"
                                 if s.geladen() != 1 else "Ein Teil dabei",
                                 seite="verkaufen", symbol="muenzen"))
        if s.jagd and s.jagd["rolle"] == "raeuber":
            e.append(Eintrag("Jagd aufgeben", s.jagd_aufgeben, s.jagd["name"],
                             symbol="kreuz"))
        if s.auftrag:
            e.append(Eintrag("Auftrag abbrechen", unter=s.auftrag["typ"],
                             seite="abbruch", symbol="kreuz"))
        else:
            e.append(Eintrag("Jobbörse", self.neue_jobs, "Neue Aufträge ansehen"
                             if not s.pos or s.kette(1) else s.kein_ziel(),
                             seite="jobs", symbol="jobs"))
        if s.taxi or not s.taxi_grund():  # nur anbieten, was auch geht
            e.append(Eintrag("Taxischicht beenden" if s.taxi else
                             "Taxischicht starten", s.taxi_schicht,
                             "Ein Fahrgast nach dem anderen", symbol="taxi"))
        if s.navi and not s.schlepp:
            e.append(Eintrag("Route beenden", s.navi_beenden, s.navi[0],
                             symbol="kreuz"))
        e.append(Eintrag("Navigation", unter="Führ mich zu …", seite="navi",
                         symbol="navi"))
        if s.helfer or s.ruf_ende:
            e.append(Eintrag("Hilfe abbestellen", s.panne, symbol="kreuz"))
        elif s.braucht_hilfe() and not s.haken:
            e.append(Eintrag("Notreparatur vor Ort", s.panne,
                             "Hält nur bis zum Mechaniker", symbol="panne"))
        if s.kanister and s.tank <= 0.6 and s.opt["sprit"]:
            e.append(Eintrag("Kanister nutzen", s.kanister_nutzen, "+40 % Sprit",
                             f"{s.kanister}x", symbol="kanister"))
        if s.an_tankstelle() and s.kanister < 2 and s.opt["sprit"]:
            e.append(Eintrag("Kanister kaufen", s.kanister_kaufen,
                             f"{s.kanister} von 2 dabei",
                             f"{leben.KANISTER_PREIS} €", bleibt=True,
                             symbol="kanister"))
        if hier:
            art, ort = hier
            preis = f"{sprache.tausend(laden.GESCHAEFTE[art])} €"
            e.append(Eintrag("Tankstelle kaufen" if art == "Tankstelle"
                             else "Werkstatt kaufen",
                             lambda: s.geschaeft_kaufen(art, ort),
                             "Gratis tanken und Einnahmen" if art == "Tankstelle"
                             else "Halber Preis und Einnahmen", preis,
                             symbol="geschaeft"))
        if s.mp:
            e.append(Eintrag("Freunde", unter="Sprüche, Rennen, Hilfe",
                             seite="freunde", symbol="team"))
        elif s.solo and not s.auftrag:
            if s.rennziele():
                e.append(Eintrag("Rennen gegen Rivalen", s.solo_rennen,
                                 rechts=f"+{leben.RENN_PREIS} €",
                                 symbol="rennen"))
            if s.konvoi_geht():
                e.append(Eintrag("Konvoi mit LKW", s.konvoi_starten,
                                 "Bleib in seiner Nähe", "bis +60 %",
                                 symbol="konvoi"))
        if not s.auftrag and s.nacht_lage()[1]:
            e.append(Eintrag("Nachtschicht starten", s.nachtschicht,
                             "+25 % Lohn, bis es hell wird"
                             if s.opt["himmel"] == "auto"
                             else "20 Minuten +25 % Lohn", symbol="nacht"))
        if pro.v2.ENTWICKLER:
            e.append(Eintrag("Ort setzen", unter="Entwickler", seite="orte",
                             symbol="ort"))
        return "Schnellmenü", e

    def jobs(self):
        s = self.spiel

        def nehmen(i):
            s.wahl = i
            s.annehmen()

        e = [Eintrag(o["typ"], lambda i=i: nehmen(i),
                     f"{s.adresse(o['stationen'][-1])}, "
                     f"{s.einheit.strecke(o['strecke'])}",
                     f"{sprache.tausend(s.schaetzung(o))} €",
                     pro.JOBS[o["typ"]][0], symbol=kurier_bilder.JOBS[o["typ"]])
             for i, o in enumerate(s.angebote)]
        if not s.auftrag:
            e.append(Eintrag("Andere Aufträge", self.neue_jobs,
                             "" if e else s.meldung, bleibt=True,
                             symbol="wenden"))
        return "Jobbörse", e

    def navi(self):
        s = self.spiel
        return "Führ mich zu", [
            Eintrag(name, lambda n=name, o=ort, f=freund: s.navi_starten(n, o, f),
                    zusatz, s.einheit.strecke(math.dist(ort, s.pos))
                    if s.pos else "", symbol=navi_bild(name, zusatz))
            for name, zusatz, ort, freund in s.navi_ziele()]

    def abbruch(self):
        return "Wirklich abbrechen?", [
            Eintrag("Nein, weiterfahren", lambda: None),
            Eintrag("Ja, abbrechen", self.spiel.abbrechen,
                    "Deine Serie beginnt von vorn", symbol="kreuz")]

    def freunde(self):
        s, e = self.spiel, [Eintrag("Spruch senden", seite="sprueche",
                                    symbol="spruch")]
        if not s.mp:
            return "Freunde", []
        for i, (name, _) in s.schlepprufe.items():
            e.insert(0, Eintrag(f"{name} abschleppen",
                                lambda i=i: s.abschleppen(i), "Hat eine Panne",
                                symbol="abschleppdienst"))
        for i, (name, _) in s.hilferufe.items():
            e.insert(0, Eintrag(f"{name} Sprit geben",
                                lambda i=i: s.sprit_geben(i), "Braucht Sprit",
                                symbol="tank"))
        if s.schlepp:
            e.append(Eintrag("Abschleppen beenden", s.abbrechen,
                             symbol="kreuz"))
        elif not s.auftrag:
            e.append(Eintrag("Rennen starten", s.rennen_starten,
                             "Für alle im Umkreis von 300 m", symbol="rennen"))
            e.append(Eintrag("Konvoi starten", s.konvoi_starten,
                             "Zusammen fahren, mehr Lohn", symbol="konvoi"))
            e.append(Eintrag("Räuberjagd starten", s.jagd_starten,
                             "Du lieferst, sie jagen dich", symbol="jagd"))
            e.append(Eintrag("Abschlepper rufen", s.abschlepper_rufen,
                             symbol="abschleppdienst"))
        return "Freunde", e

    def sprueche(self):
        return "Spruch senden", [
            Eintrag(text, lambda i=i: self.spiel.phrase(i), symbol="spruch")
            for i, text in enumerate(leben.PHRASEN)]

    def kaufen(self):
        s, hier = self.spiel, self.spiel.haendler_hier()
        return "Kaufen, je 2 Stück", [
            Eintrag(w, lambda w=w: s.handeln(w, 2),
                    f"{s.ware.get(w, 0)} dabei",
                    f"{sprache.tausend(s.warenpreis(hier, w))} €", bleibt=True,
                    symbol="tasche")
            for w in handel.WAREN] if hier else []

    def verkaufen(self):
        s, hier = self.spiel, self.spiel.haendler_hier()
        return "Verkaufen, je Ware alles", [
            Eintrag(f"{n}x {w}", lambda w=w, n=n: s.handeln(w, -n),
                    f"bezahlt {s.einkauf.get(w, 0):.0f} € je Stück",
                    f"{sprache.tausend(s.warenpreis(hier, w, True))} €",
                    bleibt=True, symbol="muenzen")
            for w, n in s.ware.items() if n] if hier else []

    def orte(self):
        s = self.spiel
        return "Ort hier setzen", [
            Eintrag("Blitzer", s.blitzer_setzen, "Verschiebt, nochmal = Limit",
                    str(len(s.blitzer)), bleibt=True, symbol="blitzer"),
            Eintrag("Tankstelle", s.f1, "Verschiebt, nochmal = löschen",
                    str(len(s.stationen)), bleibt=True, symbol="tank"),
            Eintrag("Mechaniker", s.werkstatt_setzen,
                    "Verschiebt, nochmal = löschen",
                    str(len(s.werkstaetten)), bleibt=True, symbol="werkstatt"),
            Eintrag("Lieferziel", s.ziel_speichern, "Verschiebt eins in der Nähe",
                    str(len(s.ziele)),
                    bleibt=True, symbol="ziel"),
            Eintrag("Lieferziel löschen", s.ziel_loeschen, "Das nächste hier",
                    bleibt=True, symbol="kreuz")]
