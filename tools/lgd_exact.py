"""Exakte Durchlaufzeit über eine Markow-Kette (nur für das Vorrechenwerkzeug und die Tests, braucht scipy).

Zustand: Y = Zahl der Teile, die beim Start eines Loses an der Station zurückbleiben. Zwischen zwei Losstarts kommen
A Teile an (A: Poisson-Ankünfte während der Losbelegung; bei exponentieller Rüstzeit Poisson während der Q Teile plus
geometrisch während des Rüstens), und es gilt Y' = max(Y + A - Q, 0). Die Teile, die während der Wartezeit eines Loses
ankommen, sind genau Y; mit dem Gesetz von Little folgt E[Wartezeit des Loses] = E[Y] / lam und
W = (Q - 1) / (2 lam) + E[Y] / lam + s + Q p.

Die stationäre Verteilung wird auf 0 .. n - 1 abgeschnitten gelöst; n wird verdoppelt, bis Rest der Gleichung und
Masse am Rand des Zustandsraums klein sind."""

import math

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.stats import poisson

TAIL_TOL = 1e-12
RES_TOL = 1e-10


def ankuenfte_pmf(q: int, lam: float, s: float, p: float, setup: str) -> tuple[int, np.ndarray]:
    """Verteilung der Teile-Ankünfte während einer Losbelegung: (kleinster Wert, Wahrscheinlichkeiten)."""
    mu = lam * (q * p + (s if setup == "fest" else 0.0))
    lo = max(0, int(mu - 10.0 * math.sqrt(mu) - 10))                       # außerhalb liegt weniger als 1e-15
    hi = int(mu + 12.0 * math.sqrt(mu) + 30)
    pm = poisson.pmf(np.arange(lo, hi + 1), mu)
    if setup == "exponentiell" and s > 0:
        r = lam * s / (1.0 + lam * s)                                      # P(G = k) = (1 - r) r^k
        kmax = int(math.ceil(math.log(1e-17) / math.log(r))) + 1
        geo = (1.0 - r) * r ** np.arange(kmax + 1)
        pm = np.convolve(pm, geo)
    return lo, pm / pm.sum()


def _abklingrate(q: int, lam: float, s: float, p: float, setup: str) -> float:
    """ln z0 für die Nullstelle z0 > 1 von z^Q = E[z^A]: so schnell fällt die Verteilung von Y ab."""
    def f(z):
        if setup == "exponentiell":
            return lam * q * p * (z - 1.0) - math.log(1.0 - lam * s * (z - 1.0)) - q * math.log(z)
        return lam * (s + q * p) * (z - 1.0) - q * math.log(z)

    hi_max = 1.0 + 1.0 / (lam * s) - 1e-12 if (setup == "exponentiell" and s > 0) else float("inf")
    lo, hi = 1.0 + 1e-9, min(1.5, hi_max)
    while f(hi) < 0 and hi < hi_max:
        hi = min(1.0 + 2.0 * (hi - 1.0), hi_max)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return math.log(lo)


def stationaer(q: int, lo: int, pm: np.ndarray, n: int) -> np.ndarray:
    """Stationäre Verteilung von Y auf 0 .. n - 1 (Masse jenseits des Rands liegt auf n - 1)."""
    k = len(pm)
    rows = np.repeat(np.arange(n), k)
    cols = np.clip(np.arange(n)[:, None] + (lo + np.arange(k))[None, :] - q, 0, n - 1).ravel()
    trans = sp.csr_matrix((np.tile(pm, n), (rows, cols)), shape=(n, n))
    a = (trans.T - sp.identity(n)).tocsr()
    first = sp.csr_matrix(([1.0], ([0], [0])), shape=(1, n))
    a = sp.vstack([first, a[1:]]).tocsc()
    rhs = np.zeros(n)
    rhs[0] = 1.0
    pi = spsolve(a, rhs)
    pi = np.clip(pi, 0.0, None)
    pi /= pi.sum()
    res = float(np.abs(trans.T @ pi - pi).max())
    if res > RES_TOL:
        raise RuntimeError(f"Kette: Rest {res:.1e} bei Q = {q}")
    return pi


def kette_w(q: int, lam: float, s: float, p: float = 1.0, setup: str = "fest") -> float:
    """Exakte Durchlaufzeit je Teil (ganzes Los); inf ab Auslastung 1."""
    q = int(q)
    b = s + q * p
    if lam * b >= q:
        return float("inf")
    lo, pm = ankuenfte_pmf(q, lam, s, p, setup)
    rate = _abklingrate(q, lam, s, p, setup)
    n = int(max(60, 32.0 / rate + 20))
    while True:
        pi = stationaer(q, lo, pm, n)
        tail = float(pi[-max(5, n // 20):].sum())
        if tail <= TAIL_TOL * max(1.0, n / 1000.0):
            break
        if n > 400_000:
            raise RuntimeError(f"Kette: Zustandsraum zu groß bei Q = {q}")
        n *= 2
    ey = float(pi @ np.arange(n))
    return (q - 1) / (2.0 * lam) + ey / lam + b
