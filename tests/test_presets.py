"""Presets: Vollständigkeit, gültige Werte, erstes Preset = Standardeinstellungen."""

import lsz_constants as C
import lsz_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for preset in C.PRESETS.values():
        assert 0 <= preset["lager"] <= C.LAGER_MAX and preset["budget"] in C.BUDGETS and preset["nur_zugwahl"] in (False, True)


def test_default_preset_equals_the_default_settings():
    erstes = next(iter(C.PRESETS.values()))
    assert erstes == {"lager": C.DEFAULT_LAGER, "budget": C.DEFAULT_BUDGET, "nur_zugwahl": False}


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_adresszeile_wird_auf_gueltige_werte_begrenzt():
    s = P.SETTING_SPECS
    assert P.begrenze(s["budget_slider"], "130") == 100 and P.begrenze(s["budget_slider"], "99999") == 5000
    assert P.begrenze(s["nur_zugwahl"], "1") is True and P.begrenze(s["nur_zugwahl"], "0") is False
    assert P.begrenze(s["nur_zugwahl"], "ja") is None and P.begrenze(s["lager_input"], "500") == 99
