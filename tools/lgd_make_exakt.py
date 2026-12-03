"""Rechnet die exakten Durchlaufzeiten (gesammelte Teile, ganzes Los) vor und schreibt data/lgd_exakt.json.

    python tools/lgd_make_exakt.py            # alles neu rechnen und schreiben
    python tools/lgd_make_exakt.py --check    # alles neu rechnen und mit der Datei vergleichen (rel. 1e-7)

Je Zelle (rho_p, s) und je Rüstzeit-Art: alle ganzen Q von der kleinsten mit Auslastung höchstens 99,9 % bis zur
Reglergrenze q_hi. q_hi = max(5 Q*, Q* + 20, 1,2-faches der größten EOQ-Menge + 5) mit Q* der festen Rüstzeit."""

import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import lgd_constants as C  # noqa: E402
import lgd_model as M  # noqa: E402
from lgd_exact import kette_w  # noqa: E402

OUT = ROOT / "data" / "lgd_exakt.json"
REL_TOL = 1e-7


def reglergrenze(rho_pct: int, s: int, qstar: int) -> int:
    lam = M.lam_from_pct(rho_pct)
    eoq_max = math.sqrt(2 * lam * max(C.GAMMAS) * s)
    return max(5 * qstar, qstar + 20, int(math.ceil(1.2 * eoq_max)) + 5)


def zelle(rho_pct: int, s: int) -> dict:
    lam = M.lam_from_pct(rho_pct)
    q_lo = M.erste_berechenbare(rho_pct, s, C.RHO_MAX_EXAKT_PROMILLE)
    fest: dict[int, float] = {}

    def w(q):
        if q not in fest:
            fest[q] = kette_w(q, lam, s, C.P_MIN, "fest")
        return fest[q]

    # Q* bei fester Rüstzeit zuerst suchen (vorwärts, bis der Wert über das 1,3-Fache des bisher besten steigt)
    q, best_q, best_w = q_lo, q_lo, w(q_lo)
    while True:
        q += 1
        value = w(q)
        if value < best_w:
            best_q, best_w = q, value
        elif value > 1.3 * best_w and q > best_q + 3:
            break
    q_hi = reglergrenze(rho_pct, s, best_q)
    out = {"q_lo": q_lo, "q_hi": q_hi, "werte": {}}
    out["werte"]["fest"] = [float(f"{w(q):.12g}") for q in range(q_lo, q_hi + 1)]
    out["werte"]["exponentiell"] = [float(f"{kette_w(q, lam, s, C.P_MIN, 'exponentiell'):.12g}") for q in range(q_lo, q_hi + 1)]
    return out


def rechne() -> dict:
    data = {}
    start = time.time()
    for rho_pct in C.RHO_PCT:
        for s in C.S_VALUES:
            data[f"{rho_pct}_{s}"] = zelle(rho_pct, s)
            c = data[f"{rho_pct}_{s}"]
            print(f"  rho_p={rho_pct} % s={s:2d}: Q {c['q_lo']} .. {c['q_hi']}  ({time.time() - start:.0f} s)", flush=True)
    return {"beschreibung": "exakte Durchlaufzeit je Teil in Minuten, gesammelte Teile, ganzes Los, p = 1 min; Kette in tools/lgd_exact.py",
            "rho_max_promille": C.RHO_MAX_EXAKT_PROMILLE, "zellen": data}


def vergleiche(neu: dict, alt: dict) -> int:
    fehler = 0
    anzahl = 0
    for key, c in neu["zellen"].items():
        a = alt["zellen"][key]
        if (a["q_lo"], a["q_hi"]) != (c["q_lo"], c["q_hi"]):
            print(f"  ABWEICHUNG Grenzen {key}: {a['q_lo']}..{a['q_hi']} gegen {c['q_lo']}..{c['q_hi']}")
            fehler += 1
            continue
        for setup, werte in c["werte"].items():
            for x, y in zip(werte, a["werte"][setup]):
                anzahl += 1
                if abs(x - y) > REL_TOL * abs(x):
                    fehler += 1
    print(f"GESAMT: {anzahl} Werte verglichen, {fehler} Abweichungen")
    return fehler


def main() -> int:
    neu = rechne()
    if "--check" in sys.argv:
        return 1 if vergleiche(neu, json.loads(OUT.read_text(encoding="utf-8"))) else 0
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(neu, separators=(",", ":")), encoding="utf-8", newline="\n")
    n = sum(len(v) for c in neu["zellen"].values() for v in c["werte"].values())
    print(f"GESAMT: {len(neu['zellen'])} Zellen, {n} Werte -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
