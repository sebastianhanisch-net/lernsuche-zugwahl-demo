"""Gemeinsame Fixtures: das Mini-Lager, an dem jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lsu_welt import Lager, Lagerwelt  # noqa: E402


@pytest.fixture
def mini():
    """Gang 1 x 5 mit einem Stellplatz auf Feld 4. Start: Roboter auf 0, Palette auf 2.

    Handrechnung: ein Schritt rechts (Roboter 1), zwei Schübe nach rechts (Palette 3, dann 4) = 3 Schritte.
    Handschätzung: Schubweg 2 (Feld 2 -> 4) plus Laufweg zur Palette 2 minus 1 = 3."""
    welt = Lagerwelt(Lager(1, 5, (), (4,)), 1)
    return welt, (0, (2,))
