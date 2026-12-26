"""Prüflager, Verfahren und die vorberechnete Messung (daten/messung.json, erzeugt von tools/messung.py)."""

import json
import os
from functools import lru_cache

import lsu_suche as S
from lsu_netz import Netz, Orakel
from lsu_tabelle import erzeuge
from lsu_welt import Lagerwelt

WURZEL = os.path.dirname(os.path.abspath(__file__))
PFAD = os.path.join(WURZEL, "daten", "messung.json")
BUDGET = 5000
ERSTES_PRUEFLAGER = 10000
# Satz -> (Kantenlänge, Paletten, Regale, Zahl der Lager). Trainiert wurde nur auf 6x6 mit 2 und 3 Paletten.
SAETZE = {"6x6_3": (6, 3, 5, 100), "7x7_3": (7, 3, 7, 50), "6x6_4": (6, 4, 5, 40)}
SATZ_NAMEN = {"6x6_3": "6×6, 3 Paletten", "7x7_3": "7×7, 3 Paletten (nie trainiert)", "6x6_4": "6×6, 4 Paletten (nie trainiert)"}
SEEDS = (1, 2, 3)
# Verfahren ohne Netz
HAND = {"gierig": "gierige Suche", "w1": "A* mit w = 1", "w3": "A* mit w = 3", "w5": "A* mit w = 5", "phs_ohne": "PHS* ohne Vorliebe"}
# Verfahren mit Netz
GELERNT = {"phs_hand": "Zugwahl gelernt, Schätzung von Hand", "phs_netz": "Zugwahl und Schätzung gelernt",
           "levin": "nur die gelernte Zugwahl (LevinTS)"}


@lru_cache(maxsize=8)
def netz(art: str, seed: int) -> Netz:
    """art 'suche': aus den Wegen der eigenen Suche gelernt; 'tabelle': aus vollständigen Zustandstabellen."""
    return Netz.lade(os.path.join(WURZEL, "netze", f"{art}_s{seed}.npz"))


def lager(satz: str, i: int):
    """(Lagerwelt, Start, kürzeste Weglänge) für Prüflager i des Satzes."""
    h, k, regale, _ = SAETZE[satz]
    tab, start, opt = erzeuge(ERSTES_PRUEFLAGER + i, h, h, k, regale)
    return Lagerwelt(tab.lager, k), start, opt


def suche(welt, start, verfahren: str, art: str = "suche", seed: int = 1, budget: int = BUDGET) -> S.Ergebnis:
    """Ein Verfahren aus HAND oder GELERNT auf einem Lager (Orakel je Aufruf neu, damit die Zählung stimmt)."""
    if verfahren == "gierig":
        return S.gierig(welt, start, max_exp=budget)
    if verfahren in ("w1", "w3", "w5"):
        return S.astar(welt, start, gewicht=float(verfahren[1:]), max_exp=budget)
    if verfahren == "phs_ohne":
        return S.politiksuche(welt, start, h_quelle="hand", max_exp=budget)
    orakel = Orakel(netz(art, seed), welt)
    if verfahren == "levin":
        return S.politiksuche(welt, start, orakel=orakel, art="levin", max_exp=budget)
    return S.politiksuche(welt, start, orakel=orakel, h_quelle="hand" if verfahren == "phs_hand" else "netz", max_exp=budget)


def messnamen(art: str | None, verfahren: str):
    """Messnamen eines Verfahrens; Netzverfahren über alle Seeds."""
    if verfahren in HAND:
        return [verfahren]
    return [f"{art}{s}_{verfahren}" for s in SEEDS]


def als_zeile(e: S.Ergebnis):
    return [int(e.geloest), e.laenge, e.expansionen, e.netz]


def messe_lager(satz: str, i: int):
    welt, start, opt = lager(satz, i)
    werte = {v: als_zeile(suche(welt, start, v)) for v in HAND}
    for seed in SEEDS:
        for v in GELERNT:
            werte[f"suche{seed}_{v}"] = als_zeile(suche(welt, start, v, "suche", seed))
        werte[f"tabelle{seed}_phs_hand"] = als_zeile(suche(welt, start, "phs_hand", "tabelle", seed))
    return opt, werte


@lru_cache(maxsize=1)
def messung() -> dict:
    with open(PFAD, encoding="utf-8") as f:
        return json.load(f)
