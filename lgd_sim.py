"""Simulation der Station (vektorisiert): ankommende Teile oder Auftragslose, eine Station, FIFO.

Fertigstellung der Lose nach der Lindley-Rekursion frei_k = max(bereit_k, frei_{k-1}) + Belegung_k, geschrieben als
frei_k = C_k + max_{j <= k} (bereit_j - C_{j-1}) mit C = Summe der Belegungen (numpy.maximum.accumulate).
Die ersten 5 Prozent der Lose zählen nicht (Einschwingen, leerer Start)."""

import numpy as np

import lgd_constants as C
import lgd_rng as R

ZWECK_ANKUNFT, ZWECK_RUESTEN, ZWECK_PRODUKT = 1, 2, 3


def fertigstellungen(bereit: np.ndarray, belegung: np.ndarray) -> np.ndarray:
    """Fertigstellungszeiten bei einer Station und FIFO; `bereit` aufsteigend."""
    summe = np.cumsum(belegung)
    return summe + np.maximum.accumulate(bereit - (summe - belegung))


def _belegung(n_lose: int, q: int, s: float, p: float, setup: str, seed: int) -> tuple[np.ndarray, np.ndarray]:
    ruesten = R.exponential(seed, ZWECK_RUESTEN, n_lose, s) if (setup == "exponentiell" and s > 0) else np.full(n_lose, float(s))
    return ruesten, ruesten + q * p


def lauf(q: int, lam: float, s: float, p: float = 1.0, setup: str = "fest", world: str = "teile", hand: str = "los",
         parts: int = C.SIM_PARTS, seed: int = 1, warmup: float = C.SIM_WARMUP) -> float:
    """Mittlere Durchlaufzeit eines Laufs. "teile": je Teil ab seiner Ankunft; "lose": je Los ab Ankunft des Loses."""
    n_lose = parts // q
    if n_lose < 2:
        raise ValueError("zu wenige Lose für einen Lauf")
    ruesten, belegung = _belegung(n_lose, q, s, p, setup, seed)
    if world == "teile":
        ankunft = np.cumsum(R.exponential(seed, ZWECK_ANKUNFT, n_lose * q, 1.0 / lam)).reshape(n_lose, q)
        bereit = ankunft[:, -1]
    else:
        bereit = np.cumsum(R.exponential(seed, ZWECK_ANKUNFT, n_lose, q / lam))
    frei = fertigstellungen(bereit, belegung)
    start = frei - belegung
    verlassen = start + ruesten + q * p if hand == "los" else start + ruesten + (q + 1) * p / 2.0   # Mittel über die Teile
    mittel_ankunft = ankunft.mean(axis=1) if world == "teile" else bereit
    erste = int(warmup * n_lose)
    return float((verlassen - mittel_ankunft)[erste:].mean())


def simuliere(q: int, lam: float, s: float, p: float = 1.0, setup: str = "fest", world: str = "teile", hand: str = "los",
              parts: int = C.SIM_PARTS, runs: int = C.SIM_RUNS, seed: int = 1) -> tuple[float, float]:
    """Mittel und Standardfehler über `runs` Läufe mit den Zufalls-Seeds seed, seed + 1, ..."""
    werte = np.array([lauf(q, lam, s, p, setup, world, hand, parts, seed + i) for i in range(runs)])
    return float(werte.mean()), float(werte.std(ddof=1) / np.sqrt(runs)) if runs > 1 else float("nan")


# --- Mehrere Varianten ----------------------------------------------------------------------------------------------------

def varianten_eingabe(n_produkte: int, lam: float, parts: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Ankunftszeiten aller Teile und die Produktnummer je Teil (jedes Produkt mit gleicher Wahrscheinlichkeit)."""
    ankunft = np.cumsum(R.exponential(seed, ZWECK_ANKUNFT, parts, 1.0 / lam))
    produkt = R.ganzzahlen(seed, ZWECK_PRODUKT, parts, n_produkte)
    return ankunft, produkt


def varianten_lauf(q: int, s: float, p: float, ankunft: np.ndarray, produkt: np.ndarray, n_produkte: int,
                   warmup: float = C.SIM_WARMUP) -> float:
    """Los je Produkt (Q Teile desselben Produkts), Rüsten vor jedem Los, FIFO nach Vollzähligkeit.

    Mittlere Durchlaufzeit je Teil; Lose, die vor dem Ende des Einschwingens vollzählig sind, zählen nicht."""
    bereit_teile, summe_teile = [], []
    for k in range(n_produkte):
        t = ankunft[produkt == k]
        n_lose = len(t) // q
        block = t[: n_lose * q].reshape(n_lose, q)
        bereit_teile.append(block[:, -1])
        summe_teile.append(block.sum(axis=1))
    bereit = np.concatenate(bereit_teile)
    summe = np.concatenate(summe_teile)
    order = np.argsort(bereit, kind="stable")
    bereit, summe = bereit[order], summe[order]
    frei = fertigstellungen(bereit, np.full(len(bereit), s + q * p))
    zaehlt = bereit >= ankunft[int(warmup * len(ankunft))]
    return float((q * frei - summe)[zaehlt].sum() / (q * zaehlt.sum()))
