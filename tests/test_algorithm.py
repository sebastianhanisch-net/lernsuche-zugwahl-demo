"""Kern gegen Handrechnung (Mini-Lager aus conftest)."""

import lsu_suche as S
from lsu_welt import INF


def test_nachfolger_schieben_und_nicht_ziehen(mini):
    welt, start = mini
    assert welt.nachfolger(start) == [(3, (1, (2,)))]                      # nur nach rechts
    assert welt.nachfolger((1, (2,))) == [(2, (0, (2,))), (3, (2, (3,)))]  # zurück (Palette bleibt stehen) oder schieben


def test_handschaetzung_von_hand_nachgerechnet(mini):
    welt, start = mini
    assert welt.h_hand(start) == 3
    assert welt.h_hand((3, (4,))) == 0
    assert welt.h_hand((2, (1,))) == 3                                     # Schubweg 3, Roboter steht neben der Palette


def test_palette_an_der_falschen_wand_ist_eine_sackgasse(mini):
    welt, _ = mini
    assert welt.h_hand((2, (0,))) == INF                                   # Palette auf Feld 0 kann niemand nach rechts schieben


def test_alle_suchverfahren_finden_die_drei_schritte(mini):
    welt, start = mini
    for e in (S.astar(welt, start), S.astar(welt, start, gewicht=3.0), S.gierig(welt, start),
              S.politiksuche(welt, start, h_quelle="hand"), S.politiksuche(welt, start, art="levin")):
        assert e.geloest and e.laenge == 3, e
        assert [a for _, a in e.weg] == [3, 3, 3]
        assert e.netz == 0


def test_kurve_liegt_im_sichtbaren_bereich():
    """Die Budget-Beschriftung steht auf der logarithmischen Achse in Zehnerpotenzen; sonst wird die Achse bis 10^Budget gedehnt."""
    import lsz_visualization as V

    for budget in (25, 5000):
        fig = V.build_kurve("6x6_3", budget, "phs_hand")
        assert all(1 <= a.x <= 4 for a in fig.layout.annotations)
        assert [s.x0 for s in fig.layout.shapes] == [budget]

