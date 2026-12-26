"""Gegenrechnung auf anderem Weg: eigene Schrittregel und Breitensuche in reinem Python gegen Tabelle, Handschätzung und Suche;
das Netz gegen eine Auswertung mit ausgeschriebenen Schleifen."""

from collections import deque
from itertools import combinations

import numpy as np
import pytest

import lsz_daten as D
import lsu_suche as S
from lsu_netz import H_SKALA
from lsu_tabelle import erzeuge
from lsu_welt import INF, Lagerwelt


def _schritt(lager, zustand, a):
    rob, pal = zustand
    dz, ds = ((-1, 0), (1, 0), (0, -1), (0, 1))[a]

    def ziel(f):
        z, s = f // lager.w + dz, f % lager.w + ds
        if 0 <= z < lager.h and 0 <= s < lager.w and z * lager.w + s not in lager.regale:
            return z * lager.w + s
        return None

    f = ziel(rob)
    if f is None:
        return zustand
    if f not in pal:
        return f, pal
    g = ziel(f)
    if g is None or g in pal:
        return zustand
    return f, tuple(sorted((set(pal) - {f}) | {g}))


def _abstaende(lager, k):
    """Kürzeste Schritte zum Ziel je lösbarem Zustand: Rückwärts-Breitensuche über alle Zustände."""
    alle = [(r, p) for p in combinations(lager.frei, k) for r in lager.frei if r not in p]
    vorgaenger = {z: [] for z in alle}
    for z in alle:
        for a in range(4):
            y = _schritt(lager, z, a)
            if y != z:
                vorgaenger[y].append(z)
    d = {z: 0 for z in alle if z[1] == lager.ziele}
    rand = deque(d)
    while rand:
        y = rand.popleft()
        for z in vorgaenger[y]:
            if z not in d:
                d[z] = d[y] + 1
                rand.append(z)
    return alle, d


@pytest.mark.parametrize("nummer", [3, 8, 21])
def test_tabelle_handschaetzung_und_suche_gegen_breitensuche(nummer):
    tab, start, opt = erzeuge(nummer, h=5, w=5, k=2, n_regale=3)
    lager = tab.lager
    welt = Lagerwelt(lager, 2)
    alle, d = _abstaende(lager, 2)
    assert d[start] == opt
    for z in alle:
        assert [y for _, y in welt.nachfolger(z)] == [y for y in (_schritt(lager, z, a) for a in range(4)) if y != z]
        h = welt.h_hand(z)
        if z in d:
            assert h <= d[z], (z, h, d[z])                  # überschätzt nie, auch nie "Sackgasse" bei lösbarem Zustand
    assert S.astar(welt, start).laenge == opt
    for w in (1.5, 3.0):
        assert opt <= S.astar(welt, start, gewicht=w).laenge <= w * opt
    for e in (S.gierig(welt, start), S.politiksuche(welt, start, h_quelle="hand", max_exp=20000)):
        z = start
        for von, a in e.weg:
            assert von == z
            z = _schritt(lager, z, a)
        assert e.geloest and z[1] == lager.ziele and e.laenge >= opt


def _netz_in_schleifen(p, L, x, rob, h, w):
    """x [N, 4] -> (4 Logits, Restschätzung roh)."""
    N = h * w
    nachbarn = []
    for f in range(N):
        z, s = divmod(f, w)
        orte = []
        for dz, ds in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
            orte.append((z + dz) * w + s + ds if 0 <= z + dz < h and 0 <= s + ds < w else None)
        nachbarn.append(orte)
    A = [list(map(float, x[f])) for f in range(N)]
    for l in range(L):
        W, b = p[f"W{l}"].astype(np.float64), p[f"b{l}"].astype(np.float64)
        c = len(A[0])
        neu = []
        for f in range(N):
            eingang = []
            for o in nachbarn[f]:
                eingang.extend(A[o] if o is not None else [0.0] * c)
            zeile = np.maximum(np.array(eingang) @ W + b, 0.0)
            neu.append(list(zeile + np.array(A[f]) if c == len(zeile) else zeile))
        A = neu
    C = len(A[0])
    lokal = []
    for o in nachbarn[rob]:
        lokal.extend(A[o] if o is not None else [0.0] * C)
    mittel = [sum(A[f][i] for f in range(N)) / N for i in range(C)]
    groesste = [max(A[f][i] for f in range(N)) for i in range(C)]
    e = np.array(lokal + mittel + groesste)
    a1 = np.maximum(e @ p["Wh"].astype(np.float64) + p["bh"], 0.0)
    o = a1 @ p["Wo"].astype(np.float64) + p["bo"]
    return o[:4], o[4]


@pytest.mark.parametrize("art", ["suche", "tabelle"])
def test_netz_gegen_auswertung_in_schleifen(art):
    netz = D.netz(art, 1)
    welt, start, _ = D.lager("7x7_3", 0)                    # andere Brettgröße als beim Training
    zustaende = [start] + [y for _, y in welt.nachfolger(start)]
    X, rob = welt.eingaben(zustaende)
    logit, roh = netz.vor(X, rob, welt.h, welt.w)
    for i in range(len(zustaende)):
        l, r = _netz_in_schleifen(netz.p, netz.L, X[i], int(rob[i]), welt.h, welt.w)
        assert np.allclose(logit[i], l, atol=1e-3)
        assert abs(roh[i] - r) * H_SKALA < 1e-2
