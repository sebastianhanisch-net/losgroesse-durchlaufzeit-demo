"""Rechnet die Simulation mit mehreren Varianten vor und schreibt data/lgd_varianten.json.

    python tools/lgd_make_varianten.py            # alles rechnen und schreiben
    python tools/lgd_make_varianten.py --check    # einige Punkte mit weniger Läufen nachrechnen (Band 4 Standardfehler)

rho_p = 0,8, s = 10 min, p = 1 min; N gleiche Produkte mit je lam / N; je Zufalls-Seed gemeinsame Zufallszahlen über Q."""

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import lgd_constants as C  # noqa: E402
import lgd_model as M  # noqa: E402
import lgd_sim as S  # noqa: E402

OUT = ROOT / "data" / "lgd_varianten.json"


def werte(n: int, qs, seeds, parts: int) -> dict:
    lam = M.lam_from_pct(C.VAR_RHO)
    res = {q: [] for q in qs}
    for seed in seeds:
        ankunft, produkt = S.varianten_eingabe(n, lam, parts, seed)
        for q in qs:
            res[q].append(S.varianten_lauf(q, C.VAR_S, C.P_MIN, ankunft, produkt, n))
    return res


def rechne() -> dict:
    start = time.time()
    out = {"beschreibung": "mittlere Durchlaufzeit je Teil in Minuten (Simulation), rho_p = 0,8, s = 10, p = 1",
           "teile_je_lauf": C.VAR_PARTS, "laeufe": len(C.VAR_SEEDS), "zufalls_seeds": [C.VAR_SEEDS[0], C.VAR_SEEDS[-1]],
           "q": list(C.VAR_Q), "n": {}}
    for n in C.VAR_N:
        res = werte(n, C.VAR_Q, C.VAR_SEEDS, C.VAR_PARTS)
        mittel = [float(np.mean(res[q])) for q in C.VAR_Q]
        fehler = [float(np.std(res[q], ddof=1) / np.sqrt(len(res[q]))) for q in C.VAR_Q]
        # gepaarter Vergleich jeder Rasterstufe mit der besten (gleiche Zufallszahlen je Seed)
        best = C.VAR_Q[int(np.argmin(mittel))]
        diff = [np.array(res[q]) - np.array(res[best]) for q in C.VAR_Q]
        out["n"][str(n)] = {"mittel": mittel, "standardfehler": fehler,
                            "abstand_zum_besten": [float(d.mean()) for d in diff],
                            "abstand_standardfehler": [float(d.std(ddof=1) / np.sqrt(len(d))) for d in diff]}
        print(f"  N={n:2d}: " + ", ".join(f"Q={q}: {m:.1f}±{f:.1f}" for q, m, f in zip(C.VAR_Q, mittel, fehler))
              + f"  ({time.time() - start:.0f} s)", flush=True)
    return out


def check() -> int:
    alt = json.loads(OUT.read_text(encoding="utf-8"))
    fehler, anzahl = 0, 0
    for n, q in ((1, 49), (4, 45), (16, 43), (16, 55)):
        res = werte(n, (q,), range(101, 107), alt["teile_je_lauf"])[q]
        m, se = float(np.mean(res)), float(np.std(res, ddof=1) / np.sqrt(len(res)))
        i = alt["q"].index(q)
        ref, ref_se = alt["n"][str(n)]["mittel"][i], alt["n"][str(n)]["standardfehler"][i]
        anzahl += 1
        ok = abs(m - ref) <= 4 * (se ** 2 + ref_se ** 2) ** 0.5 + 0.002 * ref
        fehler += 0 if ok else 1
        print(f"  [{'ok' if ok else 'ABWEICHUNG'}] N={n} Q={q}: {m:.2f} (6 Läufe) gegen {ref:.2f}")
    print(f"GESAMT: {anzahl} Punkte nachgerechnet, {fehler} Abweichungen")
    return fehler


def main() -> int:
    if "--check" in sys.argv:
        return 1 if check() else 0
    data = rechne()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"GESAMT: {len(C.VAR_N)} Werte von N, {len(C.VAR_Q)} Losgrößen, {len(C.VAR_SEEDS)} Läufe -> {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
