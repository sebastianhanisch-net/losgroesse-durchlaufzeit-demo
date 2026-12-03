"""Zugriff auf die vorgerechneten Werte (data/lgd_exakt.json, data/lgd_varianten.json) und die Kurven der App.

Exakt heißt: die eingefrorene Kette für gesammelte Teile; für Auftragslose die geschlossene Formel nach
Pollaczek-Khinchine (dort exakt, wird live gerechnet)."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import lgd_constants as C
import lgd_model as M

DATA = Path(__file__).resolve().parent / "data"


@lru_cache(maxsize=None)
def exakt_daten() -> dict:
    return json.loads((DATA / "lgd_exakt.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def varianten_daten() -> dict:
    return json.loads((DATA / "lgd_varianten.json").read_text(encoding="utf-8"))


def zelle(rho_pct: int, s: int) -> dict:
    return exakt_daten()["zellen"][f"{rho_pct}_{s}"]


def q_grenzen(rho_pct: int, s: int) -> tuple[int, int]:
    """(kleinste berechnete Losgröße, Reglergrenze) der Zelle."""
    c = zelle(rho_pct, s)
    return c["q_lo"], c["q_hi"]


@dataclass(frozen=True)
class Kurve:
    """Durchlaufzeit über allen berechneten Losgrößen einer Zelle, in einer Welt, mit Rüstzeit-Art und Weitergabe."""

    q: np.ndarray
    w: np.ndarray
    qstern: int
    wstern: float

    def wert(self, q: int) -> float | None:
        """Durchlaufzeit bei Losgröße q; None, wenn q nicht berechnet ist."""
        i = int(q) - int(self.q[0])
        return float(self.w[i]) if 0 <= i < len(self.q) else None


def kurve(rho_pct: int, s: int, setup: str = "fest", world: str = "teile", hand: str = "los") -> Kurve:
    c = zelle(rho_pct, s)
    q = np.arange(c["q_lo"], c["q_hi"] + 1)
    lam = M.lam_from_pct(rho_pct)
    if world == "teile":
        w = np.array(c["werte"][setup], dtype=float)
        if hand == "teil":
            w = w - M.teilweise_abzug(q, C.P_MIN)
    else:
        w = np.asarray(M.auftragslose_w(q, lam, s, C.P_MIN, setup, hand), dtype=float)
    i = int(np.argmin(w))
    return Kurve(q, w, int(q[i]), float(w[i]))
