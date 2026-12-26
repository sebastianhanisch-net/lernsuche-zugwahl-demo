"""Vollständige Zustandstabelle eines Lagers (exakter Abstand zum Ziel) und die Lager-Erzeugung.

`erzeuge(nummer, ...)` liefert für jede Nummer ein Lager mit lösbarem Startzustand. Die Tabelle nummeriert alle Zustände und rechnet den
kürzesten Weg zum Ziel durch eine Rückwärts-Breitensuche (Kosten = Schritte). Bei 6x6 mit 3 Paletten sind das rund 125 000 Zustände."""

from functools import lru_cache
from itertools import combinations

import numpy as np

import lsu_rng
from lsu_welt import Lager, nachbar

SEED = 20261222                                             # fester Zufalls-Seed der Lagerfamilie
STROM_REGAL, STROM_ZIEL, STROM_START = 101, 102, 103


@lru_cache(maxsize=8)
def _kombinationen(F: int, k: int):
    c = np.array(list(combinations(range(F), k)), dtype=np.int64)
    code = (c * (F ** np.arange(k - 1, -1, -1))).sum(1)
    tab = np.full(F ** k, -1, dtype=np.int64)
    tab[code] = np.arange(len(c))
    maske = np.ones((len(c), F), dtype=bool)
    maske[np.arange(len(c))[:, None], c] = False
    m_idx, r_idx = np.nonzero(maske)
    ids = np.full((len(c), F), -1, dtype=np.int64)
    ids[m_idx, r_idx] = np.arange(len(m_idx))
    return c, tab, ids, m_idx, r_idx


class Tabelle:
    """Alle Zustände eines Lagers. Felder intern als Index in die freien Felder (0..F-1)."""

    def __init__(self, lager: Lager, k: int):
        self.lager, self.k = lager, k
        N = lager.h * lager.w
        frei = np.array(lager.frei, dtype=np.int64)
        F = len(frei)
        self.frei, self.F = frei, F
        zu = np.full(N, -1, dtype=np.int64)
        zu[frei] = np.arange(F)
        nbr = np.full((F, 4), -1, dtype=np.int64)
        for i, f in enumerate(frei):
            for a in range(4):
                g = nachbar(lager, int(f), a)
                if g >= 0:
                    nbr[i, a] = zu[g]
        ziele = np.array(sorted(zu[list(lager.ziele)]), dtype=np.int64)
        c, tab, ids, m_idx, r_idx = _kombinationen(F, k)
        self.S = len(m_idx)
        self.rob = r_idx
        self.pal = c[m_idx]
        nach = np.empty((self.S, 4), dtype=np.int64)
        eigen = np.arange(self.S)
        pot = F ** np.arange(k - 1, -1, -1)
        for a in range(4):
            f = nbr[self.rob, a]
            treffer = self.pal == f[:, None]
            schiebt = treffer.any(1) & (f >= 0)
            g = np.where(f >= 0, nbr[np.maximum(f, 0), a], -1)
            blockiert = (g < 0) | (self.pal == g[:, None]).any(1)
            neu = eigen.copy()
            geht = (f >= 0) & ~schiebt
            neu[geht] = ids[m_idx[geht], f[geht]]
            s = schiebt & ~blockiert
            P = np.where(treffer[s], g[s][:, None], self.pal[s])
            P.sort(axis=1)
            neu[s] = ids[tab[(P * pot).sum(1)], f[s]]
            nach[:, a] = neu
        self.nach = nach
        self.geloest = (self.pal == ziele[None, :]).all(1)
        self.abstand = self._rechne_abstand()

    def _rechne_abstand(self):
        ziel = self.nach.ravel()
        ordnung = np.argsort(ziel, kind="stable")
        start = np.searchsorted(ziel[ordnung], np.arange(self.S + 1))
        vorgaenger = ordnung >> 2
        abstand = np.where(self.geloest, 0, -1)
        rand = np.flatnonzero(self.geloest)
        d = 0
        while rand.size:
            lo, hi = start[rand], start[rand + 1]
            n = hi - lo
            pos = np.repeat(lo - np.cumsum(n) + n, n) + np.arange(n.sum())
            v = vorgaenger[pos]
            v = v[abstand[v] < 0]
            if not v.size:
                break
            d += 1
            abstand[v] = d
            rand = np.flatnonzero(abstand == d) if v.size > self.S // 16 else np.unique(v)
        return abstand

    def zustand(self, s: int):
        """Zustand Nummer s als (Roboterfeld, Palettenfelder)."""
        return int(self.frei[self.rob[s]]), tuple(int(self.frei[p]) for p in self.pal[s])


def erzeuge(nummer: int, h: int = 6, w: int = 6, k: int = 3, n_regale: int = 5, dmin: int = 8, versuche: int = 200, seed: int = SEED):
    """Lager Nummer `nummer`: (Tabelle, Startzustand, kürzeste Weglänge). Der Start wird unter den lösbaren Zuständen mit Abstand
    >= max(dmin, größter Abstand // 2) gezogen; gibt es keinen, wird das Lager neu gezogen."""
    felder = np.arange(h * w)
    for v in range(versuche):
        lauf = (nummer * 251 + v) % 65536
        regale = tuple(int(x) for x in lsu_rng.rang_auswahl(seed, STROM_REGAL, lauf, felder, n_regale))
        frei = np.array([f for f in felder if f not in regale])
        ziele = tuple(int(x) for x in lsu_rng.rang_auswahl(seed, STROM_ZIEL, lauf, frei, k))
        tab = Tabelle(Lager(h, w, regale, ziele), k)
        schwelle = max(dmin, int(tab.abstand.max()) // 2)
        kandidaten = np.flatnonzero(tab.abstand >= schwelle)
        if kandidaten.size:
            s = int(kandidaten[lsu_rng.ganzzahl(seed, STROM_START, lauf, 0, len(kandidaten))])
            return tab, tab.zustand(s), int(tab.abstand[s])
    raise ValueError("kein lösbares Lager gefunden")
