"""Navigation: Straßennetz, Route und Ansagen.

strassen.json enthält Wege von Kreuzung zu Kreuzung. Eine Brücke hat keine
Verbindung zur Straße darunter, abbiegen geht dort also nicht.
"""
import heapq
import json
import math
from bisect import bisect_left
from collections import defaultdict

import kurier_pfade
from kurier_orte import zur_linie

DATEI = kurier_pfade.PROGRAMM / "strassen.json"
KASTEN = 80  # Meter, Suchraster für nahe Straßen
STRASSE_NAH = 24  # Meter, so weit neben der Linie fährst du noch auf ihr
EBENE = 4.0  # Meter Höhe, ab da ist es eine andere Straße
# Umwege in Metern, die Kurier in Kauf nimmt, um das hier zu vermeiden
WENDEN, ABBIEGEN, SPITZKEHRE = 350, 25, 200
MITTELSTREIFEN = 900  # Lücke zwischen den Fahrbahnen, nur im Notfall
FELDWEG, GEGENVERKEHR = 1.7, 4.0  # so viel länger zählen diese Meter
ANKUNFT = 90  # Meter vor dem Ziel, manche Ziele liegen neben der Straße
BLICK = 30  # Meter vor und hinter der Kreuzung, aus denen der Winkel kommt


def kurs(a, b):
    """Himmelsrichtung von a nach b in Grad, 0 = Norden, 90 = Osten."""
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))


def drehung(von, nach):
    """Wie weit du drehen musst: rechts positiv, -180 bis 180 Grad."""
    return (nach - von + 180) % 360 - 180


class Linie:
    """Punkte mit Metern ab Start."""

    def __init__(self, punkte):
        self.punkte, self.meter = punkte, [0.0]
        for a, b in zip(punkte, punkte[1:]):
            self.meter.append(self.meter[-1] + math.dist(a, b))
        self.lang = self.meter[-1]

    def punkt(self, meter):
        meter, m = max(0.0, min(self.lang, meter)), self.meter
        i = max(1, min(len(m) - 1, bisect_left(m, meter)))
        stueck = m[i] - m[i - 1]
        t = (meter - m[i - 1]) / stueck if stueck else 0.0
        (x1, z1), (x2, z2) = self.punkte[i - 1], self.punkte[i]
        return x1 + (x2 - x1) * t, z1 + (z2 - z1) * t

    def richtung(self, meter, weit=8):
        return kurs(self.punkt(meter - weit), self.punkt(meter + weit))


class Weg(Linie):
    def __init__(self, von, bis, art, punkte):
        super().__init__(punkte)
        self.von, self.bis = von, bis
        self.einbahn, self.feld = bool(art & 1), bool(art & 2)
        self.extra = MITTELSTREIFEN if art & 4 else 0

    def ende(self, vor):
        """Kreuzung, an der du ankommst, wenn du vorwärts (oder nicht) fährst."""
        return self.bis if vor else self.von

    def ab_anfang(self, meter, vor):
        """Punkt nach so vielen Metern Fahrt in dieser Richtung."""
        return self.punkt(meter if vor else self.lang - meter)

    def kosten(self, vor):
        return (FELDWEG if self.feld else 1.0) * (
            GEGENVERKEHR if self.einbahn and not vor else 1.0)


class Netz:
    def __init__(self, wege):
        self.wege = wege
        self.ab = defaultdict(list)  # Kreuzung -> [(Weg, vorwärts)]
        self.raster, self.knicke = defaultdict(set), {}
        for nr, w in enumerate(wege):
            self.ab[w.von].append((nr, True))
            self.ab[w.bis].append((nr, False))
            for i, (a, b) in enumerate(zip(w.punkte, w.punkte[1:])):
                for x in range(int(min(a[0], b[0]) // KASTEN),
                               int(max(a[0], b[0]) // KASTEN) + 1):
                    for z in range(int(min(a[1], b[1]) // KASTEN),
                                   int(max(a[1], b[1]) // KASTEN) + 1):
                        self.raster[x, z].add((nr, i))

    @classmethod
    def laden(cls, datei=DATEI):
        try:
            daten = json.loads(datei.read_text("utf-8"))["wege"]
        except (OSError, ValueError, KeyError):
            return cls([])
        wege = []
        for von, bis, art, *zahlen in daten:  # halbe Meter, ab dem 2. Punkt Schritte
            x = z = 0
            punkte = []
            for dx, dz in zip(zahlen[::2], zahlen[1::2]):
                x, z = x + dx, z + dz
                punkte.append((x / 2, z / 2))
            wege.append(Weg(von, bis, art, punkte))
        return cls(wege)

    def nahe(self, ort, weit):
        """Je Weg die nächste Stelle: [(Abstand, Weg, Meter)], nah zuerst."""
        beste, n = {}, math.ceil(weit / KASTEN)
        cx, cz = int(ort[0] // KASTEN), int(ort[1] // KASTEN)
        for x in range(cx - n, cx + n + 1):
            for z in range(cz - n, cz + n + 1):
                for nr, i in self.raster.get((x, z), ()):
                    w = self.wege[nr]
                    d, t = zur_linie(ort, w.punkte[i], w.punkte[i + 1])
                    if d <= weit and (nr not in beste or d < beste[nr][0]):
                        m = w.meter[i] + t * (w.meter[i + 1] - w.meter[i])
                        beste[nr] = d, nr, m
        return sorted(beste.values())

    def verbunden(self, a, b, weit):
        """Kommt man auf der Straße in so wenigen Metern von a nach b?"""
        (wa, ma), (wb, mb) = a, b
        if wa == wb:
            return abs(ma - mb) <= weit
        w, ziel = self.wege[wa], self.wege[wb]
        offen, fertig = [(ma, w.von), (w.lang - ma, w.bis)], set()
        heapq.heapify(offen)
        while offen:
            m, n = heapq.heappop(offen)
            if m > weit:
                return False
            if n in fertig:
                continue
            fertig.add(n)
            if (n == ziel.von and m + mb <= weit) or (
                    n == ziel.bis and m + ziel.lang - mb <= weit):
                return True
            for nr, vor in self.ab[n]:
                heapq.heappush(offen, (m + self.wege[nr].lang,
                                       self.wege[nr].ende(vor)))
        return False

    # ---------- Route ----------
    def knick(self, a, b):
        """Grad zwischen zwei Wegen [(Weg, vorwärts)] an ihrer Kreuzung."""
        if (a, b) not in self.knicke:
            (wa, va), (wb, vb) = a, b
            wa, wb = self.wege[wa], self.wege[wb]
            vorher = wa.ab_anfang(max(0, wa.lang - BLICK), va)
            mitte = wb.ab_anfang(0, vb)
            self.knicke[a, b] = drehung(kurs(vorher, mitte), kurs(
                mitte, wb.ab_anfang(BLICK, vb)))
        return self.knicke[a, b]

    def route(self, start, ziel, ort):
        """Bester Weg (A*). start: [(Kosten, Weg, Meter, vorwärts)],
        ziel: [(Kosten, Weg, Meter)], ort: Luftlinienziel.
        Gibt eine Route zurück oder None."""
        ziele = {nr: (k, m) for k, nr, m in reversed(ziel)}
        offen, woher, z = [], {}, 0

        def dazu(kosten, zustand, vor, ab=0.0):
            """Weg betreten, ab = schon gefahrene Meter darauf."""
            nonlocal z
            nr, richtung = zustand
            w = self.wege[nr]
            f = w.kosten(richtung)
            kosten += w.extra
            if nr in ziele:
                k, m = ziele[nr]
                m = m if richtung else w.lang - m
                if m >= ab:
                    z += 1
                    heapq.heappush(offen, (kosten + (m - ab) * f + k, z,
                                           kosten, "da", zustand, vor, ab))
            if zustand not in woher:
                z += 1
                heapq.heappush(offen, (kosten + math.dist(
                    w.ab_anfang(ab, richtung), ort), z, kosten, "", zustand,
                    vor, ab))

        for kosten, nr, meter, vor in start:
            w = self.wege[nr]
            dazu(kosten, (nr, vor), None, meter if vor else w.lang - meter)
        while offen:
            _, _, kosten, da, zustand, vor, ab = heapq.heappop(offen)
            if da:
                teile = [zustand]
                while vor:
                    teile.append(vor)
                    vor = woher[vor][0]
                teile.reverse()
                anfang = woher[teile[0]][1] if len(teile) > 1 else ab
                return Route(self, teile, anfang, ziele[zustand[0]][1])
            if zustand in woher:
                continue
            woher[zustand] = vor, ab
            nr, richtung = zustand
            w = self.wege[nr]
            kosten += (w.lang - ab) * w.kosten(richtung)
            wege = self.ab[w.ende(richtung)]
            for neu in wege:
                if neu in woher and neu[0] not in ziele:
                    continue
                if neu[0] == nr and w.von != w.bis:
                    if len(wege) == 1:  # Sackgasse, hier geht nur zurück
                        dazu(kosten + WENDEN, neu, zustand)
                    continue
                grad = abs(self.knick(zustand, neu))
                dazu(kosten + (SPITZKEHRE if grad > 140 else
                               ABBIEGEN if grad > 45 else 0), neu, zustand)
        return None


class Route(Linie):
    """Eine fertige Route mit allen Stellen, an denen du abbiegst."""

    def __init__(self, netz, teile, anfang, ende):
        self.netz, self.teile = netz, teile  # [(Weg, vorwärts)]
        punkte, self.knoten = [], []  # Kreuzungen: (Meter, Nummer im Weg)
        meter, stellen = 0.0, []
        for i, (nr, vor) in enumerate(teile):
            w = netz.wege[nr]
            letzter = ende if vor else w.lang - ende
            von, bis = anfang if i == 0 else 0.0, letzter if (
                i == len(teile) - 1) else w.lang
            m = w.meter if vor else [w.lang - x for x in reversed(w.meter)]
            p = w.punkte if vor else w.punkte[::-1]
            stueck = [w.ab_anfang(von, vor),
                      *(q for q, x in zip(p, m) if von < x < bis),
                      w.ab_anfang(bis, vor)]
            punkte += stueck if not punkte else stueck[1:]
            meter += sum(math.dist(a, b) for a, b in zip(stueck, stueck[1:]))
            stellen.append(meter)
        super().__init__(punkte)
        self.stellen = stellen[:-1]  # Meter jeder Kreuzung auf der Route
        self.kurven = self.finde_kurven()

    def finde_kurven(self):
        """[(Meter, Grad, Art)], Art: "ab" für abbiegen, "halten", "wenden"."""
        kurven, i = [], 0
        while i < len(self.stellen):
            j = i  # dicht beieinander liegende Kreuzungen sind eine
            while (j + 1 < len(self.stellen)
                   and self.stellen[j + 1] - self.stellen[j] < 26
                   and self.stellen[j + 1] - self.stellen[i] < 70):
                j += 1
            kurve = self.kurve(i, j)
            if kurve:
                kurven.append(kurve)
            i = j + 1
        return kurven

    def kurve(self, i, j):
        von, bis = self.stellen[i], self.stellen[j]
        rein = kurs(self.punkt(von - BLICK), self.punkt(von - 3))
        raus = kurs(self.punkt(bis + 3), self.punkt(bis + BLICK))
        grad = drehung(rein, raus)
        if abs(grad) > 145:
            return von, 180.0, "wenden"
        andere = [drehung(rein, a) for a in self.andere_wege(i, j)]
        andere = [a for a in andere if abs(a) < 150 and abs(a - grad) > 12]
        if not andere:  # nur eine Kurve, keine Kreuzung
            return None
        geradeaus = min(andere, key=abs)
        if abs(grad) < 45:
            if abs(geradeaus) > abs(grad) + 25:  # die Straße macht nur einen Bogen
                return None
            nah = min(andere, key=lambda a: abs(a - grad))
            if abs(grad) < 25 and abs(nah - grad) > 40:
                return None
            return von, grad if abs(grad) > 8 else math.copysign(
                9, grad - nah), "halten"
        return von, grad, "ab"

    def andere_wege(self, i, j):
        """Richtungen, in die du hier auch fahren könntest."""
        netz, eigene = self.netz, {nr for nr, _ in self.teile[i:j + 2]}
        winkel, gesehen = [], set(eigene)
        for k in range(i, j + 1):
            nr, vor = self.teile[k]
            knoten = netz.wege[nr].ende(vor)
            start = netz.wege[nr].ab_anfang(netz.wege[nr].lang, vor)
            offen = [(knoten, 0.0)]
            while offen:
                n, weit = offen.pop()
                for neu, v in netz.ab[n]:
                    w = netz.wege[neu]
                    if neu in gesehen or (w.einbahn and not v):
                        continue
                    gesehen.add(neu)
                    if weit + w.lang < BLICK:  # kurzes Stück, dahinter weitersehen
                        offen.append((w.ende(v), weit + w.lang))
                        continue
                    punkt = w.ab_anfang(BLICK - weit, v)
                    if self.abseits(punkt, i, j):
                        winkel.append(kurs(start, punkt))
        return winkel

    def abseits(self, punkt, i, j):
        """Liegt der Punkt wirklich neben der Route?"""
        von = self.stellen[i] - 2 * BLICK
        teil = [self.punkt(von + 6 * k) for k in range(
            int((self.stellen[j] - von + 2 * BLICK) // 6) + 1)]
        return all(math.dist(punkt, p) > 11 for p in teil)

    def naechste(self, ort, ab, weit):
        """(Abstand, Meter) der nächsten Stelle zwischen ab und ab + weit."""
        beste = 1e9, ab
        for k in range(len(self.punkte) - 1):
            if self.meter[k + 1] < ab or self.meter[k] > ab + weit:
                continue
            d, t = zur_linie(ort, self.punkte[k], self.punkte[k + 1])
            if d < beste[0]:
                beste = d, self.meter[k] + t * (self.meter[k + 1] - self.meter[k])
        return beste


class Navi:
    """Weiß, auf welcher Straße du bist, plant die Route und sagt an."""

    def __init__(self, netz=None, hoehen=None):
        self.netz = netz or Netz.laden()
        # Höhe der Straße, gelernt wo zwei übereinander liegen: "Weg:Stück" -> m
        self.hoehen, self.neues = hoehen or {}, False
        self.stelle, self.sicher = None, False  # (Weg, Meter) unter dem Auto
        self.ort, self.ort_zeit = None, 0.0
        self.weg()

    def weg(self):
        """Führung beenden."""
        self.ziel = self.route = None
        self.meter, self.plan_zeit = 0.0, 0.0
        self.falsch_seit = None  # seit wann neben der Route oder falsch herum
        self.anfahrt = self.wenden = False
        self.quer = False  # Straße zu Ende, der Rest geht querfeldein

    # ---------- Wo bin ich? ----------
    def orten(self, ort, hoehe, grad, tempo):
        """Straße unter dem Auto finden. Brücken und die Straße darunter hält
        sie auseinander, weil man nur über Kreuzungen wechseln kann."""
        weit = math.dist(ort, self.ort) if self.ort else 0.0
        if weit > 200:
            self.stelle = None
        self.ort = ort
        wahl = []
        for d, nr, m in self.netz.nahe(ort, STRASSE_NAH):
            kosten = d
            if grad is not None and tempo > 3:
                quer = abs(math.sin(math.radians(
                    grad - self.netz.wege[nr].richtung(m))))
                kosten += 16 * quer
            if self.stelle and not self.netz.verbunden(self.stelle, (nr, m),
                                                       weit * 1.3 + 35):
                kosten += 15
            bekannt = self.hoehen.get(f"{nr}:{m // 25:.0f}")
            if bekannt is not None and abs(bekannt - hoehe) > EBENE:
                kosten += 40
            wahl.append((kosten, nr, m))
        if not wahl or min(wahl)[0] > 45:
            self.stelle, self.sicher = None, False
            return
        _, nr, m = min(wahl)
        neu = nr, m
        if self.stelle and not self.netz.verbunden(self.stelle, neu,
                                                   weit * 1.3 + 35):
            self.sicher = False
        self.stelle = neu
        if all(self.netz.verbunden(neu, (n, x), 120) for _, n, x in wahl):
            self.sicher = True  # hier gibt es nur diese eine Straße
        elif self.sicher:
            stueck = f"{nr}:{m // 25:.0f}"
            self.neues = self.neues or stueck not in self.hoehen
            self.hoehen[stueck] = round(hoehe, 1)

    # ---------- Planen ----------
    def plane(self, ort, grad, tempo, ziel):
        """Route neu berechnen, bevorzugt in Fahrtrichtung."""
        self.route, self.meter, self.falsch_seit = None, 0.0, None
        self.wenden, self.quer, start = False, False, []
        if self.stelle:
            nr, m = self.stelle
            vorne = grad is None or abs(drehung(
                grad, self.netz.wege[nr].richtung(m))) < 90
            zurueck = 0 if grad is None else WENDEN if tempo > 3 else WENDEN / 3
            start = [(0, nr, m, vorne), (zurueck, nr, m, not vorne)]
        self.anfahrt = not start
        if not start:
            nah = self.netz.nahe(ort, 80) or self.netz.nahe(ort, 600)
            start = [(2.5 * d, nr, m, v) for d, nr, m in nah[:6]
                     for v in (True, False)]
        enden = self.netz.nahe(ziel, 80) or self.netz.nahe(ziel, 500)
        enden = [(3 * d, nr, m) for d, nr, m in enden[:5]
                 if d < enden[0][0] + 15]
        if start and enden:
            self.route = self.netz.route(start, enden, ziel)
        if self.route and self.stelle and grad is not None:
            self.wenden = self.route.teile[0] == (nr, not vorne)
        if self.route and self.anfahrt and math.dist(ort, ziel) <= (
                math.dist(ort, self.route.punkte[0])
                + math.dist(self.route.punkte[-1], ziel)):
            self.route = None  # der direkte Weg ist kürzer als der zur Straße
            self.anfahrt = False

    def fuehren(self, jetzt, ort, hoehe, grad, tempo, ziel):
        """Läuft ständig mit. ziel None beendet die Führung."""
        ort, ziel = tuple(ort[:2]), ziel and tuple(ziel[:2])
        if not 0 <= jetzt - self.ort_zeit < 0.2 or (ziel and ziel != self.ziel):
            self.ort_zeit = jetzt
            self.orten(ort, hoehe, grad, tempo)
        if not ziel:
            if self.ziel:
                self.weg()
            return
        if ziel != self.ziel:
            self.ziel, self.plan_zeit = ziel, jetzt
            self.plane(ort, grad, tempo, ziel)
            return
        pause = jetzt - self.plan_zeit
        if not self.route:
            neu = pause > 4
        else:
            neu = self.folgen(jetzt, ort, grad, tempo) and pause > 1.5
        if neu:
            self.plan_zeit = jetzt
            self.plane(ort, grad, tempo, ziel)

    def folgen(self, jetzt, ort, grad, tempo):
        """Vorankommen auf der Route. True heißt: Es braucht eine neue."""
        ende = math.dist(self.route.punkte[-1], self.ziel)
        if self.quer:  # neu planen nur, wenn du dich wieder entfernst
            return math.dist(ort, self.ziel) > ende + 80
        abstand, meter = self.route.naechste(ort, self.meter - 40,
                                             200 + 3 * tempo)
        if math.dist(ort, self.ziel) < ANKUNFT and self.route.lang - meter < (
                2 * ANKUNFT):
            self.meter, self.anfahrt = max(self.meter, meter), False
            self.wenden, self.falsch_seit = False, None
            return False  # auf den letzten Metern stört keine neue Route
        if abstand > STRASSE_NAH:
            if self.anfahrt:  # noch auf dem Weg zur Straße
                return jetzt - self.plan_zeit > 4
            self.falsch_seit = self.falsch_seit or jetzt
            return jetzt - self.falsch_seit > 1
        self.anfahrt, self.meter = False, meter
        if ende > STRASSE_NAH and self.route.lang - meter < 20:
            self.quer, self.wenden, self.falsch_seit = True, False, None
            return False
        if grad is not None and tempo > 3:
            weg = abs(drehung(grad, self.route.richtung(meter)))
            self.wenden = weg > (75 if self.wenden else 125)
        if not self.wenden:
            self.falsch_seit = None
            return False
        self.falsch_seit = self.falsch_seit or jetzt
        return tempo > 3 and jetzt - self.falsch_seit > 3

    # ---------- Auskunft ----------
    def rest(self):
        """Meter bis zum Ziel."""
        if self.quer:
            return math.dist(self.ort, self.ziel)
        ende = math.dist(self.route.punkte[-1], self.ziel)
        hin = math.dist(self.ort, self.route.punkte[0]) if self.anfahrt else 0.0
        return hin + self.route.lang - self.meter + ende

    def punkt_voraus(self, meter):
        if self.quer:
            return self.ziel
        if self.anfahrt:
            return self.route.punkte[0]
        ziel = self.meter + meter
        return self.ziel if ziel >= self.route.lang else self.route.punkt(ziel)

    def rest_punkte(self):
        r = self.route
        return [p for p, m in zip(r.punkte, r.meter) if m > self.meter]

    def ansage(self):
        """(Meter, Grad, Art, danach) der nächsten Stelle.

        Art: "ab", "halten", "wenden", "strasse" (erst zur Straße fahren),
        "quer" (von der Straße zum Ziel) oder "ziel". danach ist der Winkel, wenn gleich noch eine Stelle folgt.
        """
        if not self.route:
            return None
        if self.anfahrt:
            return math.dist(self.ort, self.route.punkte[0]), 0.0, "strasse", None
        if self.quer:
            return self.rest(), 0.0, "quer", None
        if self.wenden:
            return 0.0, 180.0, "wenden", None
        vorne = [k for k in self.route.kurven if k[0] > self.meter + 5]
        if vorne:
            meter, grad, art = vorne[0]
            danach = (vorne[1][1] if len(vorne) > 1
                      and vorne[1][0] - meter < 130 else None)
            return meter - self.meter, grad, art, danach
        r = self.route
        seite = 0.0
        if math.dist(r.punkte[-1], self.ziel) > 9:
            seite = drehung(r.richtung(r.lang, 6), kurs(r.punkte[-1], self.ziel))
        return self.rest(), seite, "ziel", None
