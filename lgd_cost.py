"""EOQ als Maßstab. Das Kostenmodell ist eine Annahme.

Rüstkosten je Los K = c s (c Maschinenkostensatz je Minute), Lagerkosten h je Teil und Minute, gamma = c / h.
Kosten je Minute in Einheiten von h:
  Definition 1:  gamma s lam / Q + lam W(Q)                 (alle Teile an der Station werden mit h bewertet)
  Definition 2:  Definition 1 + (Q - 1) / 2                 (zusätzlich fertige Teile, die gleichmäßig abfließen)
EOQ = sqrt(2 lam gamma s), kaufmännisch gerundet, mindestens 1.
W ist die exakte Durchlaufzeit für gesammelte Teile, feste Rüstzeit, Weitergabe des ganzen Loses, p = 1."""

import math
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from statistics import median

import numpy as np

import lgd_constants as C
import lgd_daten as D
import lgd_model as M


def eoq(lam: float, s: float, gamma: float) -> int:
    return max(1, int(math.floor(math.sqrt(2.0 * lam * gamma * s) + 0.5)))


def kosten(q, w, lam: float, s: float, gamma: float, definition: int = 1):
    """Kosten je Minute in Einheiten von h; q und w als Zahl oder Array."""
    q = np.asarray(q, dtype=float)
    value = gamma * s * lam / q + lam * np.asarray(w, dtype=float)
    if definition == 2:
        value = value + (q - 1.0) / 2.0
    return float(value) if np.ndim(value) == 0 else value


@dataclass(frozen=True)
class EoqErgebnis:
    rho_pct: int
    s: int
    gamma: int
    definition: int
    q_eoq: int
    last_eoq: float                 # Auslastung bei der EOQ-Menge
    ausfuehrbar: bool               # Auslastung unter 1
    gerechnet: bool                 # exakter Wert vorhanden (Auslastung höchstens 99,9 %)
    q_kosten: int                   # kostenoptimale Losgröße
    q_durchlauf: int                # Losgröße der kleinsten Durchlaufzeit
    kosten_verhaeltnis: float | None
    durchlauf_verhaeltnis: float | None


@lru_cache(maxsize=None)
def eoq_analyse(rho_pct: int, s: int, gamma: int, definition: int = 1) -> EoqErgebnis:
    lam = M.lam_from_pct(rho_pct)
    k = D.kurve(rho_pct, s)
    costs = kosten(k.q, k.w, lam, s, gamma, definition)
    i = int(np.argmin(costs))
    qe = eoq(lam, s, gamma)
    ok = M.ausfuehrbar(qe, rho_pct, s)
    w_e = k.wert(qe)
    cost_ratio = flow_ratio = None
    if ok and w_e is not None:
        cost_ratio = kosten(qe, w_e, lam, s, gamma, definition) / float(costs[i])
        flow_ratio = w_e / k.wstern
    return EoqErgebnis(rho_pct, s, gamma, definition, qe, float(M.auslastung(qe, lam, s)), ok, ok and w_e is not None,
                       int(k.q[i]), k.qstern, cost_ratio, flow_ratio)


@lru_cache(maxsize=None)
def zaehlung(definition: int = 1) -> dict:
    """Zählung über die 96 Zellen des Rasters (rho_p 0,5 bis 0,9, s 2 bis 20, gamma 3 bis 1000)."""
    rows = [eoq_analyse(r, s, g, definition) for r in C.EOQ_GRID_RHO for s in C.EOQ_GRID_S for g in C.GAMMAS]
    feas = [x for x in rows if x.gerechnet]
    cost = [x.kosten_verhaeltnis for x in feas]
    flow = [x.durchlauf_verhaeltnis for x in feas]
    lage = {}
    for g in C.GAMMAS:
        sub = [x for x in rows if x.gamma == g]
        up = sum(x.q_kosten > x.q_eoq for x in sub)
        down = sum(x.q_kosten < x.q_eoq for x in sub)
        lage[g] = (up, down, len(sub) - up - down)
    return {"zellen": len(rows), "nicht_ausfuehrbar": sum(not x.ausfuehrbar for x in rows), "gerechnet": len(feas),
            "kosten_median": median(cost), "kosten_max": max(cost), "kosten_ueber_5": sum(c > 1.05 for c in cost),
            "durchlauf_median": median(flow), "durchlauf_max": max(flow), "lage": lage,
            "klein_ueber": sum(lage[g][0] for g in C.GAMMAS if g <= 30), "klein_zellen": sum(sum(lage[g]) for g in C.GAMMAS if g <= 30),
            "gross_unter": sum(lage[g][1] for g in C.GAMMAS if g >= 300), "gross_zellen": sum(sum(lage[g]) for g in C.GAMMAS if g >= 300)}


def kapazitaet(n: int, rho_pct: int, s: int, gamma: int) -> tuple[int, Fraction]:
    """Jedes von n gleichen Produkten (je lam / n) in seiner eigenen EOQ-Menge: (EOQ-Menge, Auslastung als Bruch).

    Deterministisch, nur Kapazität (ohne Losreihenfolge). Auslastung = lam p + Summe lam_i s / Q_i."""
    lam = M.lam_from_pct(rho_pct)
    q = eoq(lam / n, s, gamma)
    lam_f = Fraction(rho_pct, 100)
    return q, lam_f + lam_f * s / q
