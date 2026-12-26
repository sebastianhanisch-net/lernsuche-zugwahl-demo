"""Suchverfahren über einem Lager. Ohne Netz (orakel None) gilt die Handschätzung; erkannte Sackgassen verwerfen alle Verfahren.

Zählgrößen: expansionen = Stellungen, deren Nachfolger erzeugt wurden; netz = verschiedene Stellungen, die das Netz gesehen hat;
laenge = Schritte der gefundenen Lösung (-1 = im Budget nicht gelöst)."""

import heapq
import math
from dataclasses import dataclass, field

from lsu_welt import INF

EPS_GLEICHVERTEILT = 0.01       # Anteil gleichverteilter Zugwahl, der der Netz-Vorliebe beigemischt wird


@dataclass
class Ergebnis:
    geloest: bool
    laenge: int
    expansionen: int
    netz: int
    weg: list = field(default_factory=list)      # [(Zustand, Zug), ...] vom Start zum Ziel


def _weg(eltern, start, ende):
    weg = []
    z = ende
    while z != start:
        vorher, a = eltern[z]
        weg.append((vorher, a))
        z = vorher
    weg.reverse()
    return weg


def _netzzahl(orakel):
    return 0 if orakel is None else len(orakel.cache)


def astar(welt, start, orakel=None, gewicht=1.0, max_exp=5000) -> Ergebnis:
    """Gewichtetes A*: f = g + gewicht * h. h = Handschätzung oder Netz. Bei kürzerem Weg wird ein Zustand wieder geöffnet; das Ziel wird
    beim Entnehmen erkannt. Mit der Handschätzung ist die Lösung höchstens gewicht-mal so lang wie die kürzeste."""
    if welt.geloest(start):
        return Ergebnis(True, 0, 0, 0)

    def schaetze(zs):
        if orakel is None:
            return [welt.h_hand(z) for z in zs]
        return [0.0 if welt.geloest(z) else h for z, (h, _) in zip(zs, orakel.holen(zs))]

    g = {start: 0}
    eltern = {}
    h0 = schaetze([start])[0]
    haufen = [(gewicht * h0, h0, 0, 0, start)]
    nr = exp = 0
    zu = {}
    while haufen:
        _, _, _, gs, s = heapq.heappop(haufen)
        if gs > g[s] or zu.get(s, INF) <= gs:
            continue
        if welt.geloest(s):
            return Ergebnis(True, gs, exp, _netzzahl(orakel), _weg(eltern, start, s))
        if exp >= max_exp:                       # Budget verbraucht; ein entnommenes Ziel zählt noch
            break
        zu[s] = gs
        exp += 1
        neue = []
        for a, y in welt.nachfolger(s):
            if gs + 1 >= g.get(y, INF) or welt.h_hand(y) >= INF:
                continue
            g[y] = gs + 1
            eltern[y] = (s, a)
            neue.append(y)
        if neue:
            for y, h in zip(neue, schaetze(neue)):
                nr += 1
                heapq.heappush(haufen, (g[y] + gewicht * h, h, nr, g[y], y))
    return Ergebnis(False, -1, exp, _netzzahl(orakel))


def gierig(welt, start, orakel=None, max_exp=5000) -> Ergebnis:
    """Gierige Bestensuche: immer die Stellung mit der kleinsten Restschätzung (Gleichstand: kürzerer Weg)."""
    if welt.geloest(start):
        return Ergebnis(True, 0, 0, 0)
    g = {start: 0}
    eltern = {}
    haufen = [(0.0, 0, 0, start)]
    nr = exp = 0
    while haufen and exp < max_exp:
        _, gs, _, s = heapq.heappop(haufen)
        exp += 1
        neue = []
        for a, y in welt.nachfolger(s):
            if y in g:
                continue
            g[y] = gs + 1
            eltern[y] = (s, a)
            if welt.geloest(y):
                return Ergebnis(True, gs + 1, exp, _netzzahl(orakel), _weg(eltern, start, y))
            if welt.h_hand(y) < INF:
                neue.append(y)
        if neue:
            werte = [welt.h_hand(y) for y in neue] if orakel is None else [h for h, _ in orakel.holen(neue)]
            for y, h in zip(neue, werte):
                nr += 1
                heapq.heappush(haufen, (h, g[y], nr, y))
    return Ergebnis(False, -1, exp, _netzzahl(orakel))


def politiksuche(welt, start, orakel=None, art="phs", h_quelle="netz", max_exp=5000) -> Ergebnis:
    """Bestensuche mit Zugvorliebe (Orseau, Lelis 2021). Expandiert wird der offene Knoten mit dem kleinsten phi (hier logarithmiert);
    g zählt die Knoten auf dem Pfad (Wurzel 1), pi ist das Produkt der Zugwahrscheinlichkeiten:
      art 'levin': g / pi          art 'phs' (PHS*): (g + h) / pi^(1 + h/g)
    h_quelle 'netz' oder 'hand'. orakel None: jeder Zug 1/4. Zielprüfung und Verwerfen besuchter Zustände beim Entnehmen."""
    if welt.geloest(start):
        return Ergebnis(True, 0, 0, 0)
    knoten = [(start, -1, -1, 0.0)]            # (Zustand, Elternknoten, Zug, log pi)
    haufen = [(0.0, -1, 0)]                    # (log phi, -g, Knoten)
    besucht = set()
    exp = 0
    while haufen:
        _, mg, i = heapq.heappop(haufen)
        s, _, _, lp = knoten[i]
        if s in besucht:
            continue
        besucht.add(s)
        g = -mg
        if welt.geloest(s):
            weg, j = [], i
            while knoten[j][1] >= 0:
                weg.append((knoten[knoten[j][1]][0], knoten[j][2]))
                j = knoten[j][1]
            weg.reverse()
            return Ergebnis(True, g - 1, exp, _netzzahl(orakel), weg)
        if exp >= max_exp:
            break
        exp += 1
        kinder = [(a, y) for a, y in welt.nachfolger(s) if y not in besucht and welt.h_hand(y) < INF]
        if not kinder:
            continue
        if orakel is None:
            p = [0.25] * 4
        else:
            p = [(1.0 - EPS_GLEICHVERTEILT) * q + EPS_GLEICHVERTEILT / 4.0 for q in orakel.holen([s])[0][1]]
        if art == "levin":
            h = [0.0] * len(kinder)
        elif h_quelle == "hand":
            h = [float(welt.h_hand(y)) for _, y in kinder]
        else:
            h = [0.0 if welt.geloest(y) else v for (_, y), (v, _) in zip(kinder, orakel.holen([y for _, y in kinder]))]
        d = g + 1
        for (a, y), hy in zip(kinder, h):
            lq = lp + math.log(p[a])
            phi = math.log(d) - lq if art == "levin" else math.log(d + hy) - (1.0 + hy / d) * lq
            knoten.append((y, i, a, lq))
            heapq.heappush(haufen, (phi, -d, len(knoten) - 1))
    return Ergebnis(False, -1, exp, _netzzahl(orakel))
