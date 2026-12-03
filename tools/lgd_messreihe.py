"""Messwerte der README aus den Daten und Funktionen der Demo; Ausgabe nach tools/MESSREIHE.txt.

    python tools/lgd_messreihe.py

Rechnet nichts Teures neu (die Kette und die Varianten-Simulation liegen in data/); die Stichprobe der Simulation und die
Schwellen für Q* = 1 werden hier gerechnet."""

import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import lgd_constants as C  # noqa: E402
import lgd_cost as K  # noqa: E402
import lgd_daten as D  # noqa: E402
import lgd_evaluation as ev  # noqa: E402
import lgd_model as M  # noqa: E402
import lgd_sim as S  # noqa: E402

OUT = ROOT / "tools" / "MESSREIHE.txt"
lines: list[str] = []


def out(text: str = ""):
    print(text, flush=True)
    lines.append(text)


def spanne(values, stellen=3):
    return f"{min(values):.{stellen}f} bis {max(values):.{stellen}f} (Median {median(values):.{stellen}f})"


def zellen():
    return [(r, s) for r in C.RHO_PCT for s in C.S_VALUES]


def richtungswechsel(w) -> int:
    d = np.sign(np.diff(w))
    d = d[d != 0]
    return int(np.sum(d[1:] != d[:-1]))


def abschnitt_form():
    out("A. Form der Kurve (gesammelte Teile, alle berechneten Q je Zelle)")
    for setup in C.SETUPS:
        total, ok, ein_minimum = 0, 0, 0
        for r, s in zellen():
            k = D.kurve(r, s, setup)
            total += len(k.q)
            w = k.w
            changes = richtungswechsel(w)
            falls_first = w[1] < w[0] if len(w) > 1 else False
            good = changes == 0 or (changes == 1 and falls_first)
            ok += good
            ein_minimum += k.qstern < int(k.q[-1])
        out(f"  {setup}: {ok} von 25 Zellen mit höchstens einem Richtungswechsel (erst fallend), {total} Losgrößen; Minimum nie am oberen Rand: {ein_minimum} von 25")
    rows15 = [(r, s) for r, s in zellen() if D.kurve(r, s).qstern >= 10]
    f125, f200, f080, over, notcalc = [], [], [], 0, 0
    for r, s in rows15:
        k = D.kurve(r, s)
        f125.append(k.wert(ev.runde(1.25 * k.qstern)) / k.wstern)
        f200.append(k.wert(ev.runde(2 * k.qstern)) / k.wstern)
        q8 = ev.runde(0.8 * k.qstern)
        if not M.ausfuehrbar(q8, r, s):
            over += 1
        else:
            w = k.wert(q8)
            if w is None:
                notcalc += 1
            else:
                f080.append(w / k.wstern)
    out(f"  Zellen mit Q* >= 10: {len(rows15)}; 1,25 Q*: {spanne(f125)}; 2 Q*: {spanne(f200)}")
    out(f"  0,8 Q*: überlastet {over}, nicht gerechnet {notcalc}, sonst {len(f080)} Zellen {spanne(f080)}")
    for r, s in zellen():
        k = D.kurve(r, s)
        if k.qstern == 1:
            out(f"  Q* = 1: rho_p={r} s={s}: W(1)={k.wert(1):.3f} W(2)={k.wert(2):.3f}")


def abschnitt_lage():
    out("B. Lage des Minimums")
    big = [(r, s) for r, s in zellen() if float(M.grenze(r, s)) >= 10]
    ratio = [D.kurve(r, s).qstern / float(M.grenze(r, s)) for r, s in big]
    last = [float(M.auslastung(D.kurve(r, s).qstern, r / 100, s)) for r, s in big]
    out(f"  Zellen mit Q_min >= 10: {len(big)}; Q*/Q_min {spanne(ratio, 2)}; Auslastung bei Q* {spanne(last)}")
    for r in C.RHO_PCT:
        out(f"  rho_p={r}: Q* je s = {[D.kurve(r, s).qstern for s in C.S_VALUES]}; Q*/Q_min = "
            f"{[round(D.kurve(r, s).qstern / float(M.grenze(r, s)), 2) for s in C.S_VALUES]}")
    k = D.kurve(80, 10)
    for q in (43, 49, 55, 61, 100, 200):
        out(f"  Grundfall Q={q}: W={k.wert(q):.3f} Auslastung={M.auslastung(q, 0.8, 10):.4f} Bestand={0.8 * k.wert(q):.2f}")
    out(f"  Grundfall Q*={k.qstern} W*={k.wstern:.4f}; W(39)={k.wert(39)} (Q_min=40)")
    out("  Schwelle: Q = 1 ist am besten bis zu dieser Rüstzeit s (bisektiert mit der Wurzelrechnung, Vergleich Q = 1 gegen 2 und 3)")
    for pct in (30, 50, 70, 80, 90, 95):
        out(f"    rho_p={pct}: s = {schwelle_einzelstueck(pct / 100):.4f} min")


def schwelle_einzelstueck(lam: float) -> float:
    """Größte Rüstzeit, bei der W(1) endlich und nicht größer als W(2) und W(3) ist (p = 1)."""
    lo, hi = 0.0, 5.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        w1, w2, w3 = (M.exakt_wurzeln(q, lam, mid) for q in (1, 2, 3))
        if np.isfinite(w1) and w1 <= min(w2, w3):
            lo = mid
        else:
            hi = mid
    return lo


def abschnitt_naeherung():
    out("C. Näherungen")
    for setup in C.SETUPS:
        rows = ev.karte(setup)
        same = sum(r["q_kingman"] == r["q_stern"] for r in rows)
        err = [r["kingman_fehler"] for r in rows]
        out(f"  {setup}: Kingman-Q* gleich in {same} von 25 (größter Abstand {max(abs(r['q_kingman'] - r['q_stern']) for r in rows)}); "
            f"Fehler bei Q* {spanne(err, 2)} %")
    errs = {1.25: [], 2.0: []}
    for r, s in zellen():
        k = D.kurve(r, s)
        for f in errs:
            q = ev.runde(f * k.qstern)
            errs[f].append((float(M.kingman_w(q, r / 100, s)) / k.wert(q) - 1) * 100)
    out(f"  Kingman-Fehler bei 1,25 Q*: {spanne(errs[1.25], 2)} %; bei 2 Q*: {spanne(errs[2.0], 2)} %")
    out("  Verwechselte Formel (ca2 = 1, gesammelte Teile, feste Rüstzeit)")
    for label, sel in (("alle 25 Zellen", zellen()), ("12 Zellen mit Q_min >= 10", [(r, s) for r, s in zellen() if float(M.grenze(r, s)) >= 10])):
        e1, e2, cost = [], [], []
        for r, s in sel:
            i = ev.ankunft(ev.Settings(rho=r, s=s))
            k = i.teile
            e1.append((float(i.verwechselt[k.qstern - int(i.q[0])]) / k.wstern - 1) * 100)
            q2 = ev.runde(2 * k.qstern)
            e2.append((float(i.verwechselt[q2 - int(i.q[0])]) / k.wert(q2) - 1) * 100)
            cost.append(ev.kosten_der_wahl(k, i.q_verwechselt))
        out(f"    {label}: Überschätzung bei Q* {spanne(e1, 0)} %, bei 2 Q* {spanne(e2, 0)} %; das gewählte Q kostet {spanne(cost)}")


def abschnitt_ankunft():
    out("D. Ankunftsannahme (feste Rüstzeit, ganzes Los)")
    big = [(r, s) for r, s in zellen() if float(M.grenze(r, s)) >= 10]
    abw_b, abw_a = [], []
    for r, s in zellen():
        lam = r / 100
        lose = D.kurve(r, s, world="lose")
        abw_b.append(abs(lose.qstern - float(M.qstern_auftragslose(lam, s))))
        ex = M.bestes_q(lose.q, M.exponentiell_w(lose.q, lam, s))
        abw_a.append(abs(ex - float(M.qstern_exponentiell(lam, s))))
    out(f"  geschlossen gegen Aufzählung, größte Abweichung: feste Bearbeitung {max(abw_b):.2f}, exponentiell {max(abw_a):.2f} Teile (25 Zellen)")
    ratio_b, ratio_a, rel_b, rel_a, falsch_b, falsch_d = [], [], [], [], [], []
    for r, s in big:
        lam = r / 100
        g = float(M.grenze(r, s))
        t, lose = D.kurve(r, s), D.kurve(r, s, world="lose")
        qa = M.bestes_q(t.q, M.exponentiell_w(t.q, lam, s))
        ratio_b.append(lose.qstern / g)
        ratio_a.append(qa / g)
        rel_b.append(lose.qstern / t.qstern)
        rel_a.append(qa / t.qstern)
        falsch_b.append(ev.kosten_der_wahl(t, lose.qstern))
        falsch_d.append(ev.kosten_der_wahl(lose, t.qstern))
    out(f"  12 Zellen: Q*(Auftragslose)/Q_min {spanne(ratio_b, 2)}; exponentiell {spanne(ratio_a, 2)}")
    out(f"  12 Zellen: Q*(Auftragslose)/Q*(Teile) {spanne(rel_b, 2)}; exponentiell {spanne(rel_a, 2)}")
    out(f"  12 Zellen: Q der Auftragslose bei gesammelten Teilen {spanne(falsch_b)}")
    out(f"  12 Zellen: Q der gesammelten Teile bei Auftragslosen {spanne(falsch_d)}")
    t, lose = D.kurve(80, 10), D.kurve(80, 10, world="lose")
    i = ev.ankunft(ev.Settings())
    out(f"  Grundfall: Auftragslose Q*={lose.qstern} T={lose.wstern:.2f}; verwechselt bei Q=49 {i.verwechselt[49 - int(i.q[0])]:.2f}, "
        f"Q={i.q_verwechselt} wahre W={t.wert(i.q_verwechselt):.2f}; T(49)/T* = {lose.wert(49) / lose.wstern:.4f}")
    t1, lose1 = D.kurve(80, 1), D.kurve(80, 1, world="lose")
    i1 = ev.ankunft(ev.Settings(s=1, q=7))
    out(f"  s=1, rho_p=80: Q* Teile {t1.qstern}, Auftragslose {lose1.qstern}, verwechselt {i1.q_verwechselt}; Kosten falsche Wahl "
        f"{ev.kosten_der_wahl(t1, lose1.qstern):.4f} / {ev.kosten_der_wahl(lose1, t1.qstern):.4f} / {ev.kosten_der_wahl(t1, i1.q_verwechselt):.4f}")


def abschnitt_varianten_ruesten():
    out("E. Streuende Rüstzeit und Weitergabe einzelner Teile")
    inc = []
    shift = []
    for r, s in zellen():
        a, b = D.kurve(r, s), D.kurve(r, s, "exponentiell")
        inc.append((b.wstern / a.wstern - 1) * 100)
        shift.append(b.qstern - a.qstern)
    out(f"  exponentiell gegen fest, 25 Zellen: W* +{spanne(inc, 1)} %; Q* um {min(shift)} bis {max(shift)} Teile größer")
    for r, s in ((50, 10), (80, 10), (70, 5)):
        a, b, c, d = D.kurve(r, s), D.kurve(r, s, "exponentiell"), D.kurve(r, s, hand="teil"), D.kurve(r, s, world="teile")
        lam = r / 100
        nur_los = d.w - M.losbildung(d.q, lam)
        out(f"  rho_p={r} s={s}: fest Q*={a.qstern} W*={a.wstern:.2f} | exp Q*={b.qstern} W*={b.wstern:.2f} | einzeln Q*={c.qstern} W*={c.wstern:.2f} "
            f"| ohne Losbildung Q*={M.bestes_q(d.q, nur_los)}")


def abschnitt_eoq():
    out("F. EOQ (Kostenmodell ist eine Annahme)")
    for kdef in (1, 2):
        z = K.zaehlung(kdef)
        out(f"  Definition {kdef}: nicht ausführbar {z['nicht_ausfuehrbar']} von {z['zellen']}, gerechnet {z['gerechnet']}; Kosten Median "
            f"{z['kosten_median']:.3f} Max {z['kosten_max']:.3f}, über 5 % in {z['kosten_ueber_5']}; Durchlaufzeit Median {z['durchlauf_median']:.3f} "
            f"Max {z['durchlauf_max']:.3f}")
        out(f"    Lage je gamma (über/unter/gleich): {z['lage']}")
        out(f"    gamma <= 30 über: {z['klein_ueber']}/{z['klein_zellen']}; gamma >= 300 unter: {z['gross_unter']}/{z['gross_zellen']}")
    for r, s, g in ((80, 10, 30), (80, 10, 100), (80, 10, 300), (80, 20, 300)):
        for kdef in (1, 2):
            e = K.eoq_analyse(r, s, g, kdef)
            out(f"  rho_p={r} s={s} gamma={g} Def {kdef}: EOQ={e.q_eoq} Auslastung={e.last_eoq:.4f} Q_C={e.q_kosten} Q_W={e.q_durchlauf} "
                f"Kosten={e.kosten_verhaeltnis} Durchlauf={e.durchlauf_verhaeltnis}")


def abschnitt_mehrprodukt():
    out("G. Mehrere Varianten (data/lgd_varianten.json)")
    d = D.varianten_daten()
    for n in C.VAR_N:
        v = d["n"][str(n)]
        out(f"  N={n}: " + ", ".join(f"{q}: {m:.1f}±{s:.1f}" for q, m, s in zip(d["q"], v["mittel"], v["standardfehler"])))
        z = ev.varianten_zeile(n)
        out(f"    bestes Q={z['q']} W={z['w']:.2f} Verhältnis zu N=1: {z['w'] / ev.varianten_zeile(1)['w']:.2f}; Losbildung {z['bildung']:.1f}; "
            f"Nachbar {z['nachbar_q']} +{z['nachbar_abstand']:.2f} (SE {z['nachbar_se']:.2f})")
    out(f"  exakt N=1 bei Q=49: {D.kurve(80, 10).wert(49):.3f}")
    for rho, s, g in ((50, 5, 100), (80, 5, 100)):
        out(f"  Kapazitätstest rho_p={rho} s={s} gamma={g}: " + ", ".join(
            f"N={n}: Q={K.kapazitaet(n, rho, s, g)[0]} u={float(K.kapazitaet(n, rho, s, g)[1]):.4f}" for n in C.CAPACITY_N))


def abschnitt_simulation():
    out(f"H. Simulation der Demo gegen exakt ({C.SIM_RUNS} Läufe zu {C.SIM_PARTS} Teilen, Zufalls-Seeds ab {C.DEFAULT_SIM_SEED})")
    for rho, s, q, setup, world in ((80, 10, 49, "fest", "teile"), (80, 10, 55, "fest", "teile"), (80, 10, 100, "fest", "teile"),
                                    (50, 10, 13, "fest", "teile"), (80, 10, 60, "exponentiell", "teile"), (80, 10, 100, "exponentiell", "teile"),
                                    (80, 10, 81, "fest", "lose"), (80, 10, 43, "fest", "teile")):
        m, se = S.simuliere(q, rho / 100, s, 1.0, setup, world, "los")
        exact = D.kurve(rho, s, setup, world).wert(q)
        out(f"  rho_p={rho} s={s} Q={q} {setup} {world}: {m:.3f} ± {se:.3f} gegen {exact:.3f} ({(m / exact - 1) * 100:+.2f} %)")


def main():
    abschnitt_form()
    abschnitt_lage()
    abschnitt_naeherung()
    abschnitt_ankunft()
    abschnitt_varianten_ruesten()
    abschnitt_eoq()
    abschnitt_mehrprodukt()
    abschnitt_simulation()
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
