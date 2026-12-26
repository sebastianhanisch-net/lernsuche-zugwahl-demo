"""Schreibt die Befundtabellen der README aus daten/messung.json. Aufruf: python tools/befunde.py
tests/test_claims.py prüft, dass die README genau diesen Block enthält: Jede Zahl darin ist nachgerechnet."""

import os
import sys

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)

import lsz_daten as D  # noqa: E402
from lsz_evaluation import kennzahl, naechste_hand, verhaeltnis, zahl  # noqa: E402

ANFANG, ENDE = "<!-- BEFUNDE:ANFANG -->", "<!-- BEFUNDE:ENDE -->"


def _zeile(satz, art, verfahren, hand):
    m, lo, hi = verhaeltnis(satz, art, verfahren, hand)
    g, h = kennzahl(satz, art, verfahren), kennzahl(satz, None, hand)
    herkunft = "" if art == "suche" else " (Netz aus Tabellen)"
    return (f"| {D.SATZ_NAMEN[satz]} | {D.GELERNT[verfahren]}{herkunft} | {D.HAND[hand]} | {zahl(m)} ({zahl(lo)} bis {zahl(hi)}) | "
            f"{zahl(g.weg)} / {zahl(h.weg)} | {zahl(g.geloest, 0)} % / {zahl(h.geloest, 0)} % |")


def block() -> str:
    kopf = ["| Lager | gelernt | von Hand | Expansionen gelernt : Hand (95 %) | Weg/kürzester | gelöst |", "|---|---|---|---|---|---|"]
    z = [ANFANG, "", "**Bei möglichst gleicher Weglänge** (Handverfahren mit dem nächstliegenden Weg/kürzester):", ""] + kopf
    for satz in D.SAETZE:
        z += [_zeile(satz, "suche", v, naechste_hand(satz, "suche", v)) for v in D.GELERNT]
    z += ["", "**Gegen die sparsamste Handsuche** (gierig) **und gegen A\\* mit w = 5:**", ""] + kopf
    for satz in D.SAETZE:
        z += [_zeile(satz, "suche", v, h) for v in D.GELERNT for h in ("gierig", "w5")]
    z += ["", "**Netz aus vollständigen Zustandstabellen** statt aus eigenen Wegen:", ""] + kopf
    for satz in D.SAETZE:
        z.append(_zeile(satz, "tabelle", "phs_hand", naechste_hand(satz, "tabelle", "phs_hand")))
    z += ["", ENDE]
    return "\n".join(z)


def main():
    pfad = os.path.join(WURZEL, "README.md")
    with open(pfad, encoding="utf-8") as f:
        t = f.read()
    a, b = t.index(ANFANG), t.index(ENDE) + len(ENDE)
    with open(pfad, "w", encoding="utf-8", newline="\n") as f:
        f.write(t[:a] + block() + t[b:])
    print("README aktualisiert")


if __name__ == "__main__":
    main()
