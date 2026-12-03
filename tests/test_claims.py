"""Jede Zahl der README, aus denselben Funktionen und Dateien wie die App. Zufallsfreie Werte exakt (auf die genannte Stelle),
Simulationen als Band."""

from statistics import median

import numpy as np
import pytest

import lgd_constants as C
import lgd_cost as K
import lgd_daten as D
import lgd_evaluation as ev
import lgd_model as M
import lgd_sim as S
from lgd_messreihe import richtungswechsel, schwelle_einzelstueck

ZELLEN = [(r, s) for r in C.RHO_PCT for s in C.S_VALUES]
GROSS = [(r, s) for r, s in ZELLEN if M.grenze(r, s) >= 10]


def gerundet(werte, stellen):
    return round(min(werte), stellen), round(max(werte), stellen)


@pytest.mark.parametrize("setup", C.SETUPS)
def test_form_der_kurve(setup):
    anzahl = 0
    for rho, s in ZELLEN:
        k = D.kurve(rho, s, setup)
        anzahl += len(k.q)
        wechsel = richtungswechsel(k.w)
        assert wechsel == 0 or (wechsel == 1 and k.w[1] < k.w[0]), (rho, s)
        assert k.qstern < k.q[-1]
        assert k.q[0] == M.erste_berechenbare(rho, s, 999)
    assert anzahl == 3915 and len(ZELLEN) == 25


def test_lage_des_minimums():
    assert len(GROSS) == 12
    ratio = [D.kurve(r, s).qstern / float(M.grenze(r, s)) for r, s in GROSS]
    last = [float(M.auslastung(D.kurve(r, s).qstern, r / 100, s)) * 100 for r, s in GROSS]
    assert gerundet(ratio, 2) == (1.14, 1.44)
    assert gerundet(last, 1) == (88.5, 98.8)
    for rho in C.RHO_PCT:
        werte = [D.kurve(rho, s).qstern / float(M.grenze(rho, s)) for s in C.S_VALUES]
        assert all(b <= a + 1e-12 for a, b in zip(werte, werte[1:])), rho
    k = D.kurve(80, 10)
    assert M.grenze(80, 10) == 40 and k.qstern == 49
    assert round(k.wstern, 1) == 101.1
    assert round(float(M.auslastung(49, 0.8, 10)) * 100, 1) == 96.3 and round(0.8 * k.wstern, 1) == 80.9
    assert [round(k.wert(q), 1) for q in (43, 55, 61, 100, 200)] == [119.0, 105.4, 112.8, 172.7, 334.4]


def test_daneben_liegen():
    zellen = [(r, s) for r, s in ZELLEN if D.kurve(r, s).qstern >= 10]
    assert len(zellen) == 15
    f125, f200, f080, ueberlastet = [], [], [], 0
    for rho, s in zellen:
        k = D.kurve(rho, s)
        f125.append(k.wert(ev.runde(1.25 * k.qstern)) / k.wstern)
        f200.append(k.wert(ev.runde(2 * k.qstern)) / k.wstern)
        q = ev.runde(0.8 * k.qstern)
        if M.ausfuehrbar(q, rho, s):
            f080.append(k.wert(q) / k.wstern)
        else:
            ueberlastet += 1
    assert gerundet(f125, 2) == (1.07, 1.14)
    assert gerundet(f200, 2) == (1.47, 1.76)
    assert ueberlastet == 8 and len(f080) == 7
    assert gerundet(f080, 2) == (1.11, 2.85)
    ein = [(r, s) for r, s in ZELLEN if D.kurve(r, s).qstern == 1]
    assert ein == [(30, 1)]
    assert round(D.kurve(30, 1).wert(1), 2) == 3.50 and round(D.kurve(30, 1).wert(2), 2) == 5.07
    # Rechengrenze: der Punkt 0,8 mal Q* der Zelle (0,9; 5) liegt bei Auslastung 0,998 und beim 2,85-Fachen
    k = D.kurve(90, 5)
    q = ev.runde(0.8 * k.qstern)
    assert round(float(M.auslastung(q, 0.9, 5)), 3) == 0.998 and round(k.wert(q) / k.wstern, 2) == 2.85


@pytest.mark.parametrize("rho, schwelle", [(30, 1.439), (50, 0.578), (70, 0.213), (80, 0.105), (90, 0.033), (95, 0.0097)])
def test_schwellen_einzelstueck(rho, schwelle):
    assert schwelle_einzelstueck(rho / 100) == pytest.approx(schwelle, abs=6e-4 if rho < 95 else 6e-5)


def test_kingman():
    for setup, hoch in (("fest", 6.1), ("exponentiell", 7.9)):
        rows = ev.karte(setup)
        assert sum(r["q_kingman"] == r["q_stern"] for r in rows) == 25
        fehler = [r["kingman_fehler"] for r in rows]
        assert min(fehler) >= -0.01
        assert round(min(fehler), 1) == 0.0
        assert max(fehler) == pytest.approx(hoch, abs=0.06)
    for faktor, unten, oben in ((1.25, 0.0, 6.2), (2.0, 1.1, 5.7)):
        fehler = []
        for rho, s in ZELLEN:
            k = D.kurve(rho, s)
            q = ev.runde(faktor * k.qstern)
            fehler.append((float(M.kingman_w(q, rho / 100, s)) / k.wert(q) - 1) * 100)
        assert min(fehler) == pytest.approx(unten, abs=0.05) and max(fehler) == pytest.approx(oben, abs=0.06)


def _verwechselt(zellen):
    e1, e2, kosten = [], [], []
    for rho, s in zellen:
        i = ev.ankunft(ev.Settings(rho=rho, s=s))
        k = i.teile
        e1.append((float(i.verwechselt[k.qstern - int(i.q[0])]) / k.wstern - 1) * 100)
        q2 = ev.runde(2 * k.qstern)
        e2.append((float(i.verwechselt[q2 - int(i.q[0])]) / k.wert(q2) - 1) * 100)
        kosten.append(ev.kosten_der_wahl(k, i.q_verwechselt))
    return e1, e2, kosten


def test_verwechselte_formel():
    e1, _, _ = _verwechselt(ZELLEN)
    assert gerundet(e1, 0) == (0, 2421)
    e1, e2, kosten = _verwechselt(GROSS)
    assert gerundet(e1, 0) == (211, 2421) and round(median(e1)) == 691
    assert gerundet(e2, 0) == (66, 549)
    assert gerundet(kosten, 2) == (1.13, 1.52)


def test_ankunftsannahme():
    verh, rel, falsch_b, falsch_d, exp_verh = [], [], [], [], []
    for rho, s in GROSS:
        lam, g = rho / 100, float(M.grenze(rho, s))
        teile, lose = D.kurve(rho, s), D.kurve(rho, s, world="lose")
        verh.append(lose.qstern / g)
        rel.append(lose.qstern / teile.qstern)
        falsch_b.append(ev.kosten_der_wahl(teile, lose.qstern))
        falsch_d.append(ev.kosten_der_wahl(lose, teile.qstern))
        exp_verh.append(M.bestes_q(teile.q, M.exponentiell_w(teile.q, lam, s)) / g)
    assert gerundet(verh, 2) == (2.00, 2.20)
    assert gerundet(rel, 2) == (1.38, 1.79)
    assert gerundet([(f - 1) * 100 for f in falsch_b], 0) == (15, 56)
    assert gerundet([(f - 1) * 100 for f in falsch_d], 0) == (18, 134)
    assert gerundet(exp_verh, 2) == (2.04, 2.40)

    abw_b, abw_a = [], []
    for rho, s in ZELLEN:
        lam = rho / 100
        lose = D.kurve(rho, s, world="lose")
        abw_b.append(abs(lose.qstern - float(M.qstern_auftragslose(lam, s))))
        abw_a.append(abs(M.bestes_q(lose.q, M.exponentiell_w(lose.q, lam, s)) - float(M.qstern_exponentiell(lam, s))))
    assert round(max(abw_b), 2) == 0.45 and round(max(abw_a), 2) == 0.59

    teile, lose = D.kurve(80, 10), D.kurve(80, 10, world="lose")
    assert lose.qstern == 81 and round(lose.wstern, 1) == 495.0
    i = ev.ankunft(ev.Settings())
    assert round(float(i.verwechselt[49 - int(i.q[0])]), 1) == 862.6 and i.q_verwechselt == 77
    assert round(teile.wert(77), 1) == 136.4 and round(teile.wert(49), 1) == 101.1
    assert round(lose.wert(49) / lose.wstern, 2) == 1.68

    teile, lose = D.kurve(80, 1), D.kurve(80, 1, world="lose")
    i = ev.ankunft(ev.Settings(s=1, q=7))
    kosten = [ev.kosten_der_wahl(teile, lose.qstern), ev.kosten_der_wahl(lose, teile.qstern), ev.kosten_der_wahl(teile, i.q_verwechselt)]
    assert gerundet([(f - 1) * 100 for f in kosten], 1) == (2.4, 3.1)


def test_streuende_ruestzeit_und_einzelne_teile():
    mehr, schub = [], []
    for rho, s in ZELLEN:
        a, b = D.kurve(rho, s), D.kurve(rho, s, "exponentiell")
        mehr.append((b.wstern / a.wstern - 1) * 100)
        schub.append(b.qstern - a.qstern)
    assert gerundet(mehr, 1) == (2.0, 31.3) and round(median(mehr), 1) == 11.3
    assert (min(schub), max(schub)) == (0, 17)
    erwartet = {(50, 10): ((13, 39.62), (16, 49.50), (14, 33.56)), (80, 10): ((49, 101.09), (54, 117.29), (50, 76.84)),
                (70, 5): ((16, 37.21), (17, 42.67), (16, 29.71))}
    for (rho, s), (fest, exp, einzeln) in erwartet.items():
        for kurve, (q, w) in ((D.kurve(rho, s), fest), (D.kurve(rho, s, "exponentiell"), exp), (D.kurve(rho, s, hand="teil"), einzeln)):
            assert kurve.qstern == q and kurve.wstern == pytest.approx(w, abs=0.0051), (rho, s, q)


def test_eoq_zaehlung():
    z = K.zaehlung(1)
    assert (z["zellen"], z["nicht_ausfuehrbar"], z["gerechnet"]) == (96, 45, 51)
    assert round(z["kosten_median"], 3) == 1.061 and round(z["kosten_max"], 3) == 2.272 and z["kosten_ueber_5"] == 34
    assert round(z["durchlauf_median"], 3) == 1.729 and round(z["durchlauf_max"], 3) == 8.596
    assert (z["klein_ueber"], z["klein_zellen"], z["gross_unter"], z["gross_zellen"]) == (43, 48, 28, 32)
    assert z["lage"] == {3: (16, 0, 0), 10: (15, 0, 1), 30: (12, 4, 0), 100: (7, 8, 1), 300: (3, 13, 0), 1000: (1, 15, 0)}
    z = K.zaehlung(2)
    assert (z["nicht_ausfuehrbar"], z["gerechnet"]) == (45, 51)
    assert round(z["kosten_median"], 3) == 1.142 and round(z["kosten_max"], 3) == 1.990 and z["kosten_ueber_5"] == 40
    assert (z["klein_ueber"], z["gross_unter"]) == (41, 28)


def test_eoq_beispiele():
    e = K.eoq_analyse(80, 10, 30)
    assert e.q_eoq == 22 and not e.ausfuehrbar and round(e.last_eoq * 100) == 116
    e = K.eoq_analyse(80, 10, 100)
    assert e.q_eoq == 40 and not e.ausfuehrbar and e.last_eoq == pytest.approx(1.0)
    e = K.eoq_analyse(80, 10, 300)
    assert (e.q_eoq, e.q_kosten, e.q_durchlauf) == (69, 54, 49)
    assert round((e.kosten_verhaeltnis - 1) * 100, 1) == 4.9 and round((e.durchlauf_verhaeltnis - 1) * 100) == 23
    e = K.eoq_analyse(80, 10, 300, 2)
    assert e.q_kosten == 51 and round((e.kosten_verhaeltnis - 1) * 100, 1) == 9.5
    e, e2 = K.eoq_analyse(80, 20, 300), K.eoq_analyse(80, 20, 300, 2)
    assert e.q_eoq == 98
    assert round((e.kosten_verhaeltnis - 1) * 100, 1) == 0.1 and round((e2.kosten_verhaeltnis - 1) * 100, 1) == 0.9


def test_varianten():
    d = D.varianten_daten()
    assert d["laeufe"] == 20 and d["teile_je_lauf"] == 2_000_000 and d["q"] == [41, 43, 45, 49, 55, 61]
    zeilen = [ev.varianten_zeile(n) for n in (1, 2, 4, 8, 16)]
    assert [z["q"] for z in zeilen] == [49, 49, 45, 45, 43]
    for z, w, faktor, bildung in zip(zeilen, (101.1, 146.8, 224.2, 361.7, 613.9), (1.0, 1.45, 2.22, 3.58, 6.07), (30, 60, 110, 220, 420)):
        assert z["w"] == pytest.approx(w, abs=0.1)
        assert z["w"] / zeilen[0]["w"] == pytest.approx(faktor, abs=0.006)
        assert z["bildung"] == pytest.approx(bildung)
        assert not z["am_rand"]


def test_kapazitaetstest():
    assert float(K.kapazitaet(16, 50, 5, 100)[1]) == pytest.approx(0.917, abs=5e-4)
    assert float(K.kapazitaet(32, 50, 5, 100)[1]) == 1.125
    assert K.kapazitaet(2, 80, 5, 100)[1] == 1
    assert K.kapazitaet(1, 80, 5, 100)[1] < 1


@pytest.mark.parametrize("q, setup, abweichung", [(49, "fest", -0.50), (55, "fest", -0.19), (100, "fest", 0.04), (60, "exponentiell", 0.19),
                                                  (100, "exponentiell", -0.01), (43, "fest", -2.9)])
def test_simulation_gegen_exakt(q, setup, abweichung):
    mittel, _ = S.simuliere(q, 0.8, 10, 1.0, setup, "teile", "los")
    ist = (mittel / D.kurve(80, 10, setup).wert(q) - 1) * 100
    assert ist == pytest.approx(abweichung, abs=0.05)


def test_simulation_bei_starker_streuung():
    mittel, fehler = S.simuliere(81, 0.8, 10, 1.0, "fest", "lose", "los")
    assert mittel == pytest.approx(479.2, abs=0.5) and fehler == pytest.approx(20.8, abs=0.2)
    assert D.kurve(80, 10, world="lose").wert(81) == pytest.approx(495.0, abs=0.05)
    assert round(float(M.auslastung(81, 0.8, 10)) * 100, 1) == 89.9 and C.SIM_PARTS // 81 == 4938
    mittel, fehler = S.simuliere(43, 0.8, 10, 1.0, "fest", "teile", "los")
    assert mittel == pytest.approx(115.6, abs=0.1) and fehler == pytest.approx(1.5, abs=0.1)
    assert round(float(M.auslastung(43, 0.8, 10)) * 100, 1) == 98.6


def test_handbeispiel():
    """Von Hand geprüfte Zelle lambda = 0,5, s = 10 (Q_min = 10)."""
    k = D.kurve(50, 10)
    assert [round(k.wert(q), 2) for q in (12, 13, 14, 15)] == [40.85, 39.62, 40.06, 41.16]
    assert k.qstern == 13
    assert round((M.kingman_w(13, 0.5, 10) / k.wert(13) - 1) * 100, 1) == 5.4
    assert round((M.verwechselt_w(13, 0.5, 10) / k.wert(13) - 1) * 100) == 211
    q = np.arange(11, 200)
    assert M.bestes_q(q, M.verwechselt_w(q, 0.5, 10)) == 19


def test_datenumfang():
    d = D.exakt_daten()
    assert len(d["zellen"]) == 25
    assert sum(len(w) for c in d["zellen"].values() for w in c["werte"].values()) == 7830


def test_fruehere_variantenwerte_liegen_nahe():
    """Die README nennt zum Vergleich 101 / 224 / 614 min."""
    assert [round(ev.varianten_zeile(n)["w"]) for n in (1, 4, 16)] == [101, 224, 614]
