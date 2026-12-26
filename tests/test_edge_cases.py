"""Randfälle: schon gelöst, kein Budget, keine Lösung."""

import lsu_suche as S
from lsu_netz import Netz, Orakel
from lsu_welt import INF, Lager, Lagerwelt


def test_start_ist_schon_geloest(mini):
    welt, _ = mini
    for e in (S.astar(welt, (3, (4,))), S.gierig(welt, (3, (4,))), S.politiksuche(welt, (3, (4,)))):
        assert e.geloest and e.laenge == 0 and e.expansionen == 0 and e.weg == []


def test_ohne_budget_wird_nichts_geloest(mini):
    welt, start = mini
    for e in (S.astar(welt, start, max_exp=0), S.gierig(welt, start, max_exp=0), S.politiksuche(welt, start, max_exp=0)):
        assert not e.geloest and e.laenge == -1 and e.weg == []


def test_budget_ist_inklusive(mini):
    welt, start = mini
    voll = S.astar(welt, start)
    assert S.astar(welt, start, max_exp=voll.expansionen).geloest
    assert not S.astar(welt, start, max_exp=voll.expansionen - 1).geloest


def test_ohne_loesung_endet_die_suche():
    welt = Lagerwelt(Lager(1, 4, (), (3,)), 1)
    start = (2, (0,))                                       # Palette liegt links vom Roboter, ziehen geht nicht
    assert welt.h_hand(start) == INF
    assert not S.astar(welt, start).geloest
    assert not S.gierig(welt, start).geloest


def test_orakel_fragt_jede_stellung_nur_einmal(mini):
    import lsz_daten as D

    welt, start = mini
    orakel = Orakel(D.netz("suche", 1), welt)
    a = orakel.holen([start, start])
    b = orakel.holen([start])
    assert a[0] == a[1] == b[0] and len(orakel.cache) == 1
    h, p = a[0]
    assert 0.0 <= h <= 80.0 and abs(sum(p) - 1.0) < 1e-3
    assert isinstance(D.netz("suche", 1), Netz)
