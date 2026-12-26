"""Kennzahlen aus der Messung und die Verdikte (reine Funktionen)."""

from dataclasses import dataclass

import numpy as np

import lsz_daten as D

KURVE_N = (25, 40, 60, 100, 150, 250, 400, 600, 1000, 1500, 2500, 5000)


@dataclass(frozen=True)
class Kennzahl:
    geloest: float          # Anteil innerhalb des Budgets gelöst, in Prozent
    expansionen: float      # Median über alle Lager (ungelöst zählt mit 5000)
    weg: float              # Mittel Weglänge / kürzeste (nur gelöste)


def _werte(satz, name):
    return np.array(D.messung()[satz]["verfahren"][name], dtype=float)


def _kosten(w):
    return np.where(w[:, 0] > 0, w[:, 2], D.BUDGET)


def kennzahl(satz: str, art: str | None, verfahren: str, budget: int = D.BUDGET) -> Kennzahl:
    opt = np.array(D.messung()[satz]["optimum"], dtype=float)
    tabellen = [_werte(satz, n) for n in D.messnamen(art, verfahren)]
    geloest = 100.0 * np.mean([((t[:, 0] > 0) & (t[:, 2] <= budget)).mean() for t in tabellen])
    exp = float(np.mean([np.median(_kosten(t)) for t in tabellen]))
    weg = float(np.mean([np.mean(t[t[:, 0] > 0, 1] / opt[t[:, 0] > 0]) for t in tabellen]))
    return Kennzahl(float(geloest), exp, weg)


def kurve(satz: str, art: str | None, verfahren: str):
    """Anteil gelöst (Prozent) innerhalb von N Expansionen, für die N aus KURVE_N."""
    return [kennzahl(satz, art, verfahren, n).geloest for n in KURVE_N]


def verhaeltnis(satz: str, art: str, verfahren: str, hand: str):
    """Expansionen gelernt / Hand je Lager: geometrisches Mittel mit 95-%-Bereich über die Lager (Seeds je Lager gemittelt)."""
    basis = np.log(np.maximum(_kosten(_werte(satz, hand)), 1.0))
    d = np.mean([np.log(np.maximum(_kosten(_werte(satz, n)), 1.0)) - basis for n in D.messnamen(art, verfahren)], axis=0)
    se = d.std(ddof=1) / np.sqrt(len(d))
    return float(np.exp(d.mean())), float(np.exp(d.mean() - 2 * se)), float(np.exp(d.mean() + 2 * se))


def naechste_hand(satz: str, art: str, verfahren: str) -> str:
    """Verfahren ohne Netz, dessen Weglänge der des gelernten am nächsten kommt."""
    ziel = kennzahl(satz, art, verfahren).weg
    return min(D.HAND, key=lambda h: abs(kennzahl(satz, None, h).weg - ziel))


def zahl(x: float, stellen: int = 2) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def verdict_gesamt(satz: str, art: str, verfahren: str):
    """(Art, Text): Vergleich mit dem Handverfahren, das dem gelernten in der Weglänge am nächsten kommt."""
    hand = naechste_hand(satz, art, verfahren)
    m, lo, hi = verhaeltnis(satz, art, verfahren, hand)
    g, h = kennzahl(satz, art, verfahren), kennzahl(satz, None, hand)
    text = (f"Über die {D.SAETZE[satz][3]} Prüflager untersucht die Suche ({D.GELERNT[verfahren]}) **{zahl(m)}-mal** so viele Stellungen "
            f"wie mit der Handschätzung ({D.HAND[hand]}; 95 %: {zahl(lo)} bis {zahl(hi)}), bei Weg/kürzester {zahl(g.weg)} gegen "
            f"{zahl(h.weg)}.")
    if hi < 1:
        return "success", text
    if lo > 1:
        return "warning", text + " Hier ist die Handschätzung die bessere Wahl."
    return "info", text + " Ein Unterschied ist so nicht gesichert."


def verdict_lager(hand, gelernt, opt: int, budget: int):
    """(Art, Text) für das angezeigte Lager; hand und gelernt sind Suchergebnisse."""
    if not (hand.geloest and gelernt.geloest):
        welche = " und ".join(n for n, e in (("die gierige Suche von Hand", hand), ("die Suche mit gelernter Zugwahl", gelernt))
                              if not e.geloest)
        return "warning", f"Mit einem Budget von {budget} Expansionen findet {welche} hier keine Lösung."
    text = (f"In diesem Lager: gelernt {gelernt.expansionen} Expansionen und {gelernt.laenge} Schritte, "
            f"von Hand {hand.expansionen} Expansionen und {hand.laenge} Schritte (kürzester Weg: {opt}).")
    if gelernt.expansionen < hand.expansionen:
        return "success", text
    if gelernt.expansionen > hand.expansionen:
        return "info", text + " Hier braucht die gelernte Zugwahl mehr."
    return "info", text
