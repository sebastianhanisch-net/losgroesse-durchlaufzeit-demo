"""Orakel: die Größen aus den Annahmen auf anderen Wegen neu bestimmt.

(a) ereignisweise Simulation je Teil mit eigener Ereignisschleife und eigenem Zufall (random.Random), Little über die Fläche;
(b) Kette gegen geschlossene Warteschlangenformeln (M/D/1, M/M/1, E2/M/1);
(c) geschlossene Minima der Auftragslose gegen volle ganzzahlige Aufzählung;
(d) eine hier neu geschriebene dichte Kette (Zustand: wartende Teile nach Losende, Flächen je Zyklus) gegen die eingefrorenen Werte;
(e) Kingman-Q* durch volle Aufzählung in Brüchen;
dazu die Wurzelrechnung der Demo gegen jeden eingefrorenen Wert (zwei verschiedene Rechenwege)."""

import heapq
import math
import random
from fractions import Fraction as F

import numpy as np
import pytest

import lgd_constants as C
import lgd_daten as D
import lgd_exact as X
import lgd_model as M

ZELLEN = [(r, s) for r in C.RHO_PCT for s in C.S_VALUES]


# --- (a) Ereignisse je Teil -----------------------------------------------------------------------------------------------------

def ereignis_simulation(lam, s, p, q, parts, seed, exp_setup=False, item_wise=False, world="teile"):
    """Heap aus (Zeit, Art). Rückgabe: (mittlere Durchlaufzeit je Teil, Fläche unter der Teilezahl / Zahl der Teile)."""
    rng = random.Random(seed)
    events = [(rng.expovariate(lam if world == "teile" else lam / q), 0)]
    waiting_parts: list[float] = []
    lots: list[list[float]] = []
    busy = None
    left = []
    n_system, area, last_t, arrived = 0, 0.0, 0.0, 0
    finishing = []                                   # bei einzelner Weitergabe: Abgangszeiten der Teile des laufenden Loses
    while events:
        t, kind = heapq.heappop(events)
        area += n_system * (t - last_t)
        last_t = t
        if kind == 0:                                # Ankunft (Teil oder Auftragslos)
            new = [t] if world == "teile" else [t] * q
            arrived += len(new)
            n_system += len(new)
            waiting_parts.extend(new)
            if len(waiting_parts) >= q:
                lots.append(waiting_parts[:q])
                del waiting_parts[:q]
            if arrived < parts:
                heapq.heappush(events, (t + rng.expovariate(lam if world == "teile" else lam / q), 0))
        elif kind == 1:                              # Los fertig
            if not item_wise:
                for a in busy:
                    left.append(t - a)
                n_system -= len(busy)
            busy = None
        elif kind == 2:                              # ein Teil verlässt die Station einzeln
            left.append(t - finishing.pop(0))
            n_system -= 1
        if busy is None and lots and not finishing:
            busy = lots.pop(0)
            setup = rng.expovariate(1.0 / s) if exp_setup else s
            done = t + setup + q * p
            if item_wise:
                finishing = list(busy)
                for j in range(1, q + 1):
                    heapq.heappush(events, (t + setup + j * p, 2))
            heapq.heappush(events, (done, 1))
    area -= sum(last_t - a for a in waiting_parts)      # Teile eines unvollständigen Loses gehen nie ab
    return sum(left) / len(left), area / len(left)


@pytest.mark.parametrize("rho_p, s, q, setup, hand", [
    (80, 10, 55, "fest", "los"), (50, 10, 13, "fest", "los"), (80, 10, 100, "exponentiell", "los"), (80, 10, 61, "fest", "teil")])
def test_ereignissimulation_je_teil_trifft_die_eingefrorenen_werte(rho_p, s, q, setup, hand):
    lam = rho_p / 100
    runs = [ereignis_simulation(lam, s, 1.0, q, 150_000, seed, setup == "exponentiell", hand == "teil") for seed in (11, 12, 13, 14)]
    means = np.array([r[0] for r in runs])
    se = means.std(ddof=1) / 2
    exact = D.kurve(rho_p, s, setup, "teile", hand).wert(q)
    assert abs(means.mean() - exact) < 4 * se + 0.006 * exact, (means.mean(), exact, se)
    for mean, little in runs:                         # Gesetz von Little je Lauf: die Flächensumme ist dieselbe
        assert little == pytest.approx(mean, rel=1e-6)


def test_auftragslose_ereignissimulation_trifft_pollaczek_khinchine():
    runs = [ereignis_simulation(0.5, 10, 1.0, 22, 300_000, seed, world="lose")[0] for seed in (3, 4, 5, 6)]
    means = np.array(runs)
    exact = D.kurve(50, 10, world="lose").wert(22)
    assert abs(means.mean() - exact) < 4 * means.std(ddof=1) / 2 + 0.01 * exact, (means.mean(), exact)


def test_ereignissimulation_am_pfad_von_hand(pfad_von_hand):
    """Der Ereignisweg selbst an der Mini-Instanz: dieselben sechs Ankünfte, Mittel 49/12 (hier als eigener kleiner Nachbau)."""
    h = pfad_von_hand
    free, total = F(0), F(0)
    queue = []
    for a in h["ankunft"]:
        queue.append(a)
        if len(queue) == 2:
            free = max(a, free) + 3
            total += sum(free - x for x in queue)
            queue = []
    assert total / 6 == F(49, 12)


# --- (b) Kette gegen geschlossene Formeln ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("lam", [0.3, 0.6, 0.9])
def test_kette_gegen_md1(lam):
    assert X.kette_w(1, lam, 0.0, 1.0) == pytest.approx(1 + lam / (2 * (1 - lam)), rel=1e-10)


@pytest.mark.parametrize("lam", [0.3, 0.6, 0.9])
def test_kette_gegen_mm1(lam):
    """Q = 1, p = 0, exponentielle Rüstzeit mit Mittel 1: W = 1 / (1 - lam)."""
    assert X.kette_w(1, lam, 1.0, 0.0, "exponentiell") == pytest.approx(1 / (1 - lam), rel=1e-10)


@pytest.mark.parametrize("lam", [0.5, 1.2, 1.8])
def test_kette_gegen_e2m1(lam):
    """Q = 2, p = 0, exponentielle Bearbeitung mit Mittel 1: Losabstände Erlang-2 (Rate lam je Teil), also E2/M/1.
    Wartezeit sigma / (1 - sigma) mit sigma = Wurzel von sigma = (lam / (lam + 1 - sigma))^2 in (0, 1)."""
    sigma = 0.5
    for _ in range(2000):
        sigma = (lam / (lam + 1 - sigma)) ** 2
    expected = (2 - 1) / (2 * lam) + sigma / (1 - sigma) + 1.0
    assert X.kette_w(2, lam, 1.0, 0.0, "exponentiell") == pytest.approx(expected, rel=1e-9)


# --- (c) geschlossene Minima ----------------------------------------------------------------------------------------------------------

def test_geschlossene_minima_gegen_aufzaehlung_in_allen_zellen():
    for rho_p, s in ZELLEN:
        lam = rho_p / 100
        first = M.erste_ausfuehrbare(rho_p, s)
        q = np.arange(first, 8 * first + 200)

        def t_fix(v):                                  # eigene Fassung: M/D/1 mit Losen als Kunden
            rho = lam * (s + v) / v
            return (lam / v) * (s + v) ** 2 / (2 * (1 - rho)) + (s + v)

        def t_exp(v):                                  # M/M/1
            return (s + v) / (1 - lam * (s + v) / v)

        for fn, closed in ((t_fix, M.qstern_auftragslose), (t_exp, M.qstern_exponentiell)):
            best = int(q[np.argmin(fn(q.astype(float)))])
            real = float(closed(lam, s))
            if real > first:                           # das reelle Minimum liegt im zulässigen Bereich
                assert abs(best - real) < 1, (rho_p, s, best, real)


# --- (d) eigene dichte Kette ----------------------------------------------------------------------------------------------------

def dichte_kette(lam, s, p, q, n, exp_setup=False):
    """x = wartende Teile nach Losende; nächster Start bei x >= q sofort, sonst nach q - x Ankünften. Flächen je Zyklus."""
    b = s + q * p
    mu = lam * (q * p if exp_setup else b)
    pmf = np.array([math.exp(k * math.log(mu) - mu - math.lgamma(k + 1)) for k in range(n)])
    if exp_setup:
        theta = lam * s
        geo = (1 / (1 + theta)) * (theta / (1 + theta)) ** np.arange(n)
        pmf = np.convolve(pmf, geo)[:n]
    pm = np.zeros((n, n))
    for x in range(n):
        base = max(x - q, 0)
        pm[x, base:] = pmf[: n - base]
        pm[x, n - 1] += 1 - pm[x].sum()
    a = pm.T - np.eye(n)
    a[-1] = 1.0
    rhs = np.zeros(n)
    rhs[-1] = 1.0
    pi = np.linalg.solve(a, rhs)
    x = np.arange(n)
    y = np.maximum(x, q)
    idle_area = np.where(x < q, (q * (q - 1) - x * (x - 1)) / 2 / lam, 0.0)
    m2 = b * b + (s * s if exp_setup else 0.0)         # E[Belegung^2]
    area = idle_area + y * b + lam * m2 / 2
    time = np.maximum(q - x, 0) / lam + b
    return float(pi @ area / (pi @ time) / lam)


@pytest.mark.parametrize("rho_p, s, q, setup, n", [
    (30, 1, 1, "fest", 300), (30, 5, 4, "fest", 300), (50, 10, 13, "fest", 400), (50, 10, 20, "fest", 400),
    (50, 2, 5, "fest", 300), (30, 10, 8, "exponentiell", 600), (50, 10, 20, "exponentiell", 900), (70, 5, 24, "fest", 600)])
def test_dichte_kette_gegen_eingefrorene_werte(rho_p, s, q, setup, n):
    value = dichte_kette(rho_p / 100, s, 1.0, q, n, setup == "exponentiell")
    assert value == pytest.approx(D.kurve(rho_p, s, setup).wert(q), rel=1e-7)


def test_wurzelrechnung_gegen_alle_eingefrorenen_werte():
    """Jeder Wert in data/lgd_exakt.json (beide Rüstzeit-Arten) auf dem zweiten Weg der Demo, den Nullstellen."""
    count = 0
    for rho_p, s in ZELLEN:
        lam = rho_p / 100
        for setup in C.SETUPS:
            k = D.kurve(rho_p, s, setup)
            for q, w in zip(k.q, k.w):
                assert M.exakt_wurzeln(int(q), lam, s, 1.0, setup) == pytest.approx(float(w), rel=1e-7), (rho_p, s, setup, q)
                count += 1
    assert count == sum(len(v) for c in D.exakt_daten()["zellen"].values() for v in c["werte"].values())


# --- (e) Kingman-Q* in Brüchen ------------------------------------------------------------------------------------------------------

def kingman_bruch(q, lam: F, s: int) -> F:
    b = F(s + q)
    rho = lam * b / q
    return F(q - 1, 2) / lam + rho / (1 - rho) * F(1, 2 * q) * b + b


@pytest.mark.parametrize("rho_p, s", ZELLEN)
def test_kingman_q_stern_durch_aufzaehlung_in_bruechen(rho_p, s):
    lam = F(rho_p, 100)
    k = D.kurve(rho_p, s)
    first = M.erste_ausfuehrbare(rho_p, s)
    values = {q: kingman_bruch(q, lam, s) for q in range(first, int(k.q[-1]) + 1)}
    best = min(values, key=values.get)
    row = next(r for r in __import__("lgd_evaluation").karte("fest") if r["rho"] == rho_p and r["s"] == s)
    assert row["q_kingman"] == best


# --- Definition der Durchlaufzeit und Kosten -------------------------------------------------------------------------------------

def test_zwei_definitionen_der_durchlaufzeit_sind_gleich():
    """Mittel je Teil = Los-Durchlaufzeit (vollzählig bis fertig) + Wartezeit auf die Losbildung, auf einem zufälligen Pfad."""
    rng = random.Random(7)
    t, arrivals = 0.0, []
    for _ in range(4000):
        t += rng.expovariate(0.8)
        arrivals.append(t)
    q, s = 50, 10
    free, per_part, lot_flow, formation = 0.0, 0.0, 0.0, 0.0
    for i in range(len(arrivals) // q):
        lot = arrivals[i * q:(i + 1) * q]
        free = max(lot[-1], free) + s + q
        per_part += sum(free - a for a in lot)
        lot_flow += q * (free - lot[-1])
        formation += sum(lot[-1] - a for a in lot)
    assert per_part == pytest.approx(lot_flow + formation, rel=1e-12)


def test_kosten_gegen_ausgeschriebene_formel():
    import lgd_cost as K
    lam, s, gamma = 0.8, 10, 300
    e = K.eoq_analyse(80, s, gamma, 1)
    k = D.kurve(80, s)
    own = [gamma * s * lam / q + lam * w for q, w in zip(k.q.tolist(), k.w.tolist())]
    assert e.q_kosten == int(k.q[int(np.argmin(own))])
    assert e.kosten_verhaeltnis == pytest.approx((gamma * s * lam / e.q_eoq + lam * k.wert(e.q_eoq)) / min(own))
    own2 = [v + (q - 1) / 2 for v, q in zip(own, k.q.tolist())]
    e2 = K.eoq_analyse(80, s, gamma, 2)
    assert e2.q_kosten == int(k.q[int(np.argmin(own2))])
