"""End-to-end-Prüfung mit Streamlits AppTest: Start, jeder Knopf, die Regler an ihren Grenzen, Adresszeile."""

import os

from streamlit.testing.v1 import AppTest

import lsz_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(**query) -> AppTest:
    at = AppTest.from_file(APP_PATH)
    for k, v in query.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    at = _fresh_app()
    assert len(at.metric) == 4 and len(at.get("plotly_chart")) == 3


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_regler_an_den_grenzen():
    for nr in (0, C.LAGER_MAX):
        for budget in (C.BUDGETS[0], C.BUDGETS[-1]):
            for nur in (False, True):
                at = _fresh_app()
                at.number_input(key="lager_input").set_value(nr)
                at.select_slider(key="budget_slider").set_value(budget)
                at.toggle(key="nur_zugwahl").set_value(nur)
                at.run(timeout=TIMEOUT)
                assert not at.exception, (nr, budget, nur, [str(e) for e in at.exception])
                assert at.select_slider(key="budget_slider").value == budget and at.toggle(key="nur_zugwahl").value == nur


def test_adresszeile_setzt_die_regler():
    at = _fresh_app(lager="7", budget="100", nur="1")
    assert at.number_input(key="lager_input").value == 7 and at.select_slider(key="budget_slider").value == 100
    assert at.toggle(key="nur_zugwahl").value is True
    at = _fresh_app(lager="999", budget="quatsch")
    assert at.number_input(key="lager_input").value == C.LAGER_MAX and at.select_slider(key="budget_slider").value == C.DEFAULT_BUDGET
