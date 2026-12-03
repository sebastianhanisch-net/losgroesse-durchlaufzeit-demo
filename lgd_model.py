"""Modell der Station: Auslastung, Grenze, Formeln und die Rechnung über die Wurzeln.

Eine Station, Rüstzeit s vor jedem Los (fest oder exponentiell mit Mittel s), p Minuten je Teil, Reihenfolge FIFO.
Welt "teile": Teile kommen als Poisson-Strom (Rate lam je Minute), je Q aufeinanderfolgende bilden ein Los.
Welt "lose": ganze Lose zu je Q Teilen kommen als Poisson-Strom (Rate lam / Q); Bearbeitung und Rüsten gleich, gezählt je Los ab Ankunft.
Weitergabe "los": das Los verlässt die Station als Ganzes; "teil": jedes Teil geht nach seiner Bearbeitung weiter
(spart im Mittel (Q - 1) p / 2 je Teil).

Alle Funktionen nehmen Q als Zahl oder numpy-Array. Wo die Auslastung 1 erreicht, steht inf. Nur numpy."""

from fractions import Fraction

import numpy as np


# --- Auslastung und Grenze ------------------------------------------------------------------------------------------

def lam_from_pct(rho_pct: int, p: float = 1.0) -> float:
    """Ankunftsrate der Teile je Minute aus der Auslastung ohne Rüsten in Prozent."""
    return rho_pct / 100.0 / p


def auslastung(q, lam: float, s: float, p: float = 1.0):
    """rho(Q) = lam (s / Q + p)."""
    return lam * (s / np.asarray(q, dtype=float) + p)


def grenze(rho_pct: int, s: int) -> Fraction:
    """Q_min = lam s / (1 - lam p) bei p = 1, exakt als Bruch. Ausführbar sind nur Q > Q_min."""
    return Fraction(rho_pct * s, 100 - rho_pct)


def erste_ausfuehrbare(rho_pct: int, s: int) -> int:
    """Kleinste ganze Losgröße mit Auslastung unter 1 (ganzzahlig gerechnet)."""
    return (rho_pct * s) // (100 - rho_pct) + 1


def ausfuehrbar(q: int, rho_pct: int, s: int) -> bool:
    """Auslastung unter 1, ohne Gleitkomma: Q (100 - rho_pct) > rho_pct s."""
    return q * (100 - rho_pct) > rho_pct * s


def berechenbar(q: int, rho_pct: int, s: int, promille: int = 999) -> bool:
    """Auslastung höchstens `promille` / 1000 (Rechengrenze der exakten Werte), ganzzahlig gerechnet."""
    return rho_pct * (s + q) * 10 <= promille * q


def erste_berechenbare(rho_pct: int, s: int, promille: int = 999) -> int:
    """Kleinste ganze Losgröße, für die ein exakter Wert gezeigt wird."""
    q = erste_ausfuehrbare(rho_pct, s)
    while not berechenbar(q, rho_pct, s, promille):
        q += 1
    return q


# --- Bausteine ------------------------------------------------------------------------------------------------------

def bearbeitung(q, s: float, p: float = 1.0):
    """Mittlere Belegung der Station durch ein Los: Rüsten plus Q Teile."""
    return s + np.asarray(q, dtype=float) * p


def losbildung(q, lam: float):
    """Mittlere Wartezeit eines Teils, bis sein Los vollzählig ist: (Q - 1) / (2 lam)."""
    return (np.asarray(q, dtype=float) - 1.0) / (2.0 * lam)


def teilweise_abzug(q, p: float = 1.0):
    """Ersparnis je Teil bei Weitergabe einzelner Teile: (Q - 1) p / 2."""
    return (np.asarray(q, dtype=float) - 1.0) * p / 2.0


def _cs2(b, s: float, setup: str):
    """Quadrierter Variationskoeffizient der Losbelegung: 0 bei fester, s^2 / b^2 bei exponentieller Rüstzeit."""
    return (s / b) ** 2 if setup == "exponentiell" else 0.0 * b


def _gg1_wartezeit(q, lam, s, p, setup, ca2):
    """Kingman: rho / (1 - rho) mal (ca2 + cs2) / 2 mal b; inf ab Auslastung 1."""
    q = np.asarray(q, dtype=float)
    r = auslastung(q, lam, s, p)
    b = bearbeitung(q, s, p)
    with np.errstate(divide="ignore", invalid="ignore"):
        wq = r / (1.0 - r) * (ca2 + _cs2(b, s, setup)) / 2.0 * b
    return np.where(r < 1.0, wq, np.inf)


def _ergebnis(value):
    return float(value) if np.ndim(value) == 0 else value


# --- Formeln -----------------------------------------------------------------------------------------------------------

def kingman_w(q, lam, s, p=1.0, setup="fest", hand="los"):
    """Näherung für gesammelte Teile: Losabstände Erlang-Q, also ca2 = 1 / Q. Durchlaufzeit je Teil."""
    q = np.asarray(q, dtype=float)
    w = losbildung(q, lam) + _gg1_wartezeit(q, lam, s, p, setup, 1.0 / q) + bearbeitung(q, s, p)
    return _ergebnis(w - teilweise_abzug(q, p) if hand == "teil" else w)


def verwechselt_w(q, lam, s, p=1.0, setup="fest", hand="los"):
    """Die verwechselte Formel: Losbildung wie bei gesammelten Teilen, Warteschlange aber mit ca2 = 1 (Poisson-Lose)."""
    q = np.asarray(q, dtype=float)
    w = losbildung(q, lam) + _gg1_wartezeit(q, lam, s, p, setup, 1.0) + bearbeitung(q, s, p)
    return _ergebnis(w - teilweise_abzug(q, p) if hand == "teil" else w)


def auftragslose_w(q, lam, s, p=1.0, setup="fest", hand="los"):
    """Auftragslose (Poisson-Lose), gleiche Bearbeitung: Pollaczek-Khinchine, exakt. Durchlaufzeit ab Ankunft des Loses."""
    q = np.asarray(q, dtype=float)
    w = _gg1_wartezeit(q, lam, s, p, setup, 1.0) + bearbeitung(q, s, p)
    return _ergebnis(w - teilweise_abzug(q, p) if hand == "teil" else w)


def exponentiell_w(q, lam, s, p=1.0):
    """Auftragslose mit exponentieller Bearbeitung des Loses (M/M/1): T = b / (1 - rho), Weitergabe des ganzen Loses."""
    q = np.asarray(q, dtype=float)
    r = auslastung(q, lam, s, p)
    b = bearbeitung(q, s, p)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = b / (1.0 - r)
    return _ergebnis(np.where(r < 1.0, t, np.inf))


def qstern_auftragslose(lam, s, p=1.0) -> float:
    """Reelles Minimum bei Auftragslosen, feste Bearbeitung: Q_min (1 + 1 / sqrt(lam p (2 - lam p)))."""
    u = lam * p
    return lam * s / (1.0 - u) * (1.0 + 1.0 / np.sqrt(u * (2.0 - u)))


def qstern_exponentiell(lam, s, p=1.0) -> float:
    """Reelles Minimum bei Auftragslosen mit exponentieller Bearbeitung: Q_min (1 + 1 / sqrt(lam p))."""
    u = lam * p
    return lam * s / (1.0 - u) * (1.0 + 1.0 / np.sqrt(u))


def bestes_q(q_array, w_array) -> int:
    """Ganze Losgröße mit der kleinsten Durchlaufzeit (bei Gleichstand die kleinste)."""
    return int(np.asarray(q_array)[int(np.argmin(w_array))])


# --- Zweiter exakter Weg: Wurzeln -----------------------------------------------------------------------------------------

def exakt_wurzeln(q: int, lam: float, s: float, p: float = 1.0, setup: str = "fest") -> float:
    """Exakte Durchlaufzeit je Teil (gesammelte Teile, ganzes Los) über die Wurzeln der Losbildungs-Warteschlange.

    Bleiben bei einem Losstart Y Teile zurück, so gilt Y' = max(Y + A - Q, 0) mit A = Teileankünfte während einer
    Losbelegung. Die erzeugende Funktion von Y hat Q - 1 Nullstellen z_k im Einheitskreis (z^Q = E[z^A]), und
    E[Y] = Summe 1 / (1 - z_k) + (E[A (A - 1)] - Q (Q - 1)) / (2 (Q - E[A])). Dann ist W = (Q - 1)/(2 lam) + E[Y]/lam + b."""
    q = int(q)
    b = s + q * p
    mu = lam * b
    if mu >= q:
        return float("inf")
    ea2 = lam * lam * (b * b + (s * s if setup == "exponentiell" else 0.0))   # E[A (A - 1)] = lam^2 E[S^2]
    ey = (ea2 - q * (q - 1)) / (2.0 * (q - mu))
    if q > 1:
        omega = np.exp(2j * np.pi * np.arange(1, q) / q)
        z = np.zeros(q - 1, dtype=complex)
        for _ in range(100):                                            # Newton-Verfahren für alle Wurzeln zugleich
            if setup == "exponentiell":
                base = 1.0 + lam * s * (1.0 - z)
                g = omega * np.exp(lam * p * (z - 1.0) - np.log(base) / q)
                dg = g * (lam * p + lam * s / base / q)
            else:
                g = omega * np.exp(mu / q * (z - 1.0))
                dg = mu / q * g
            step = (z - g) / (1.0 - dg)
            z = z - step
            if np.max(np.abs(step)) < 1e-13:
                break
        else:
            raise RuntimeError(f"Wurzelsuche nicht konvergiert (Q = {q})")
        ey += float(np.sum(1.0 / (1.0 - z)).real)
    return (q - 1) / (2.0 * lam) + ey / lam + b
