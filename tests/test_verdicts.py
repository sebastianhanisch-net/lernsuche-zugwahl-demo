"""Verdikte an handgesetzten Werten: Schwellen und jede Zahl im Text."""

import pytest

import lsu_suche as S
import lsz_daten as D
import lsz_evaluation as ev


def _e(geloest, laenge, exp):
    return S.Ergebnis(geloest, laenge, exp, 0)


def test_verdikt_je_lager():
    art, text = ev.verdict_lager(_e(True, 20, 300), _e(True, 24, 100), 20, 500)
    assert art == "success" and "100 Expansionen und 24 Schritte" in text and "300 Expansionen und 20 Schritte" in text
    art, text = ev.verdict_lager(_e(True, 20, 50), _e(True, 22, 60), 20, 500)
    assert art == "info" and "mehr" in text
    art, text = ev.verdict_lager(_e(False, -1, 25), _e(True, 22, 20), 20, 25)
    assert art == "warning" and "25 Expansionen" in text and "die gierige Suche von Hand" in text


def _messung(gelernt_exp):
    """Zwei Lager, Optimum 10. Die gierige Suche liegt in der Weglänge (1,2) am nächsten bei der gelernten."""
    werte = {"gierig": [[1, 12, 200, 0], [1, 12, 200, 0]], "w1": [[1, 10, 900, 0], [1, 10, 900, 0]],
             "w3": [[1, 11, 400, 0], [1, 11, 400, 0]], "w5": [[1, 14, 300, 0], [1, 14, 300, 0]],
             "phs_ohne": [[1, 15, 700, 0], [0, -1, 5000, 0]]}
    for s in D.SEEDS:
        werte[f"suche{s}_phs_hand"] = [[1, 12, gelernt_exp, 9], [1, 12, gelernt_exp, 9]]
    return {"6x6_3": {"optimum": [10, 10], "verfahren": werte}}


@pytest.mark.parametrize("exp,art,faktor", [(100, "success", "0,50"), (200, "info", "1,00"), (400, "warning", "2,00")])
def test_verdikt_vergleicht_bei_naechster_weglaenge(monkeypatch, exp, art, faktor):
    daten = _messung(exp)
    monkeypatch.setattr(D, "messung", lambda: daten)
    assert ev.naechste_hand("6x6_3", "suche", "phs_hand") == "gierig"
    ergebnis, text = ev.verdict_gesamt("6x6_3", "suche", "phs_hand")
    assert ergebnis == art and f"**{faktor}-mal**" in text and "gierige Suche" in text and "1,20 gegen 1,20" in text


def test_gelost_haengt_vom_budget_ab_und_ungeloest_zaehlt_mit_dem_groessten(monkeypatch):
    daten = _messung(100)
    monkeypatch.setattr(D, "messung", lambda: daten)
    assert ev.kennzahl("6x6_3", None, "phs_ohne", 1000).geloest == 50.0
    assert ev.kennzahl("6x6_3", None, "phs_ohne", 100).geloest == 0.0
    k = ev.kennzahl("6x6_3", None, "phs_ohne")
    assert k.expansionen == (700 + 5000) / 2 and k.weg == pytest.approx(1.5)
    assert ev.kurve("6x6_3", None, "gierig") == [0.0, 0.0, 0.0, 0.0, 0.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0]
