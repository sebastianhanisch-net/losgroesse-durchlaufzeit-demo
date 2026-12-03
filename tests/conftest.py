"""Gemeinsame Pfade und die Mini-Instanz von Hand (6 Teile, Q = 2, s = 1, p = 1)."""

import sys
from fractions import Fraction as F
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


@pytest.fixture
def pfad_von_hand():
    """Ankünfte 0; 1/2; 3/2; 2; 5; 11/2, Q = 2, s = 1, p = 1: Lose fertig bei 7/2, 13/2, 19/2, Mittel der Durchlaufzeiten 49/12."""
    return {"ankunft": [F(0), F(1, 2), F(3, 2), F(2), F(5), F(11, 2)], "q": 2, "s": 1, "p": 1,
            "fertig": [F(7, 2), F(13, 2), F(19, 2)], "durchlauf": [F(7, 2), F(3), F(5), F(9, 2), F(9, 2), F(4)]}
