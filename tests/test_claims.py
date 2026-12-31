"""Die Befundtabellen der README stammen aus derselben Auswertung wie die App: neu rechnen und vergleichen.
Dazu eine Stichprobe der Messung selbst: zwei Prüflager werden live nachgerechnet."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import befunde  # noqa: E402
import lsz_daten as D  # noqa: E402


def test_readme_enthaelt_genau_die_nachgerechneten_tabellen():
    assert befunde.block() in (ROOT / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("satz,i", [("6x6_3", 0), ("7x7_3", 1)])
def test_gespeicherte_messung_stimmt_mit_neuer_rechnung(satz, i):
    """Kleine Unterschiede der Rechenbibliotheken dürfen die Netzsuche nur wenig verschieben; die Handverfahren müssen exakt stimmen."""
    optimum, werte = D.messe_lager(satz, i)
    gespeichert = D.messung()[satz]
    assert optimum == gespeichert["optimum"][i]
    assert set(werte) == set(gespeichert["verfahren"])
    for name, zeile in werte.items():
        alt = gespeichert["verfahren"][name][i]
        if name.startswith(("hand", "gierig", "w", "phs_ohne")):
            assert zeile == alt, name
        else:
            assert zeile[0] == alt[0], name
            assert abs(zeile[2] - alt[2]) <= max(3, 0.1 * alt[2]), (name, zeile, alt)


def test_kurz_gesagt():
    from lsz_evaluation import kennzahl, verhaeltnis, zahl

    text = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    for verfahren, hoechstens_eins in (("phs_hand", True), ("phs_netz", True), ("levin", False)):
        werte = [verhaeltnis(s, "suche", verfahren, "gierig") for s in D.SAETZE]
        assert f"{zahl(min(m for m, _, _ in werte))}- bis {zahl(max(m for m, _, _ in werte))}-mal" in text, verfahren
        if hoechstens_eins:
            assert all(hi < 1 for _, _, hi in werte)
        else:
            assert all(m > 1 for m, _, _ in werte)
            assert all(kennzahl(s, "suche", verfahren).weg < kennzahl(s, None, "gierig").weg for s in D.SAETZE)
    for s in D.SAETZE:
        eigen, tab = kennzahl(s, "suche", "phs_hand"), kennzahl(s, "tabelle", "phs_hand")
        assert eigen.expansionen < tab.expansionen and tab.weg < eigen.weg
        assert eigen.weg <= kennzahl(s, None, "gierig").weg + 0.02          # „etwa gleich lang oder kürzer"


def test_die_ausgesuchten_presets_zeigen_was_ihre_namen_sagen():
    import lsz_constants as C

    def lauf(name):
        p = C.PRESETS[name]
        welt, start, _ = D.lager("6x6_3", p["lager"])
        verfahren = "levin" if p["nur_zugwahl"] else "phs_hand"
        return D.suche(welt, start, "gierig", budget=p["budget"]), D.suche(welt, start, verfahren, budget=p["budget"])

    hand, gelernt = lauf("Knappes Budget")
    assert not hand.geloest and gelernt.geloest
    hand, gelernt = lauf("Netz liegt daneben")
    assert hand.geloest and not gelernt.geloest
    hand, gelernt = lauf("Nur die Zugwahl")
    assert gelernt.geloest and gelernt.expansionen < hand.expansionen and gelernt.laenge < hand.laenge


def test_netzgroesse_der_readme():
    """8 Schichten, 32 Kanäle, 51 461 Gewichte: an allen sechs ausgelieferten Netzen abgelesen."""
    for art in ("suche", "tabelle"):
        for seed in D.SEEDS:
            netz = D.netz(art, seed)
            assert (netz.L, netz.C) == (8, 32)
            assert sum(v.size for k, v in netz.p.items() if k != "meta") == 51461
