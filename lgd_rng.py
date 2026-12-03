"""SplitMix64 als vektorisierter Strom (numpy, ganzzahlig, auf jeder Plattform dieselben Bits).

Nachbau der Vorlage rng_splitmix64_exact.py aus dem Website-Repo (tools/templates/) für ganze Blöcke: der Zustand nach
i Schritten ist Startwert + i mal Konstante (mod 2^64), darauf die Mischfunktion von SplitMix64. Die Vorlage rechnet jede
Exponentialzahl in `decimal` (hier gemessen rund 35 Mikrosekunden je Zahl) und wäre für Millionen Teile zu langsam.
Die Exponentialzahlen entstehen deshalb mit numpy.log1p; dessen letzte Binärstelle kann je Plattform abweichen, darum
vergleichen die Tests Simulationswerte mit Toleranz."""

import numpy as np

GAMMA = 0x9E3779B97F4A7C15
MASK = (1 << 64) - 1


def _mische(z: np.ndarray) -> np.ndarray:
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return z ^ (z >> np.uint64(31))


def u64(seed: int, n: int) -> np.ndarray:
    """Die ersten n Ausgaben von SplitMix64 mit dem Startwert `seed`."""
    with np.errstate(over="ignore"):
        state = np.uint64(seed & MASK) + np.arange(1, n + 1, dtype=np.uint64) * np.uint64(GAMMA)
        return _mische(state)


def strom_startwert(seed: int, zweck: int) -> int:
    """Eigener, gut getrennter Startwert je (Zufalls-Seed, Zweck): eine Mischung von seed * 1000003 + zweck."""
    with np.errstate(over="ignore"):
        z = np.array([(seed * 1_000_003 + zweck) & MASK], dtype=np.uint64)
        return int(_mische(z)[0])


def gleichverteilt(seed: int, zweck: int, n: int) -> np.ndarray:
    """n Zahlen in [0, 1) mit 53 Bit."""
    return (u64(strom_startwert(seed, zweck), n) >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def exponential(seed: int, zweck: int, n: int, mittel: float) -> np.ndarray:
    """n exponentialverteilte Zahlen mit dem Mittel `mittel` (Inversionsverfahren)."""
    return -mittel * np.log1p(-gleichverteilt(seed, zweck, n))


def ganzzahlen(seed: int, zweck: int, n: int, k: int) -> np.ndarray:
    """n Ganzzahlen in 0 .. k - 1."""
    return (u64(strom_startwert(seed, zweck), n) % np.uint64(k)).astype(np.int64)
