"""Einheiten an Handwerten (Grundbeispiel lam = 1/2 Teile je Minute, p = 1, s = 10, alle Werte erfunden) und Randfälle."""

import math
from fractions import Fraction as F

import numpy as np
import pytest

import lgd_constants as C
import lgd_cost as K
import lgd_daten as D
import lgd_evaluation as ev
import lgd_model as M
import lgd_rng as R
import lgd_sim as S

LAM, S10 = 0.5, 10


# --- Grenze -----------------------------------------------------------------------------------------------------------------------

def test_grenze_und_auslastung_von_hand():
    assert M.grenze(50, 10) == 10                                 # lam s / (1 - lam p) = 5 / (1/2)
    assert float(M.auslastung(10, LAM, S10)) == 1.0               # bei Q = Q_min ist die Auslastung 1
    assert float(M.auslastung(20, LAM, S10)) == pytest.approx(0.75)
    assert float(M.auslastung(11, LAM, S10)) == pytest.approx(21 / 22)
    assert M.erste_ausfuehrbare(50, 10) == 11 and not M.ausfuehrbar(10, 50, 10) and not M.ausfuehrbar(9, 50, 10)


def test_grenze_ganzzahlig_ohne_gleitkommafehler():
    """lam = 0,8, s = 10: Q = 40 ist genau die Grenze; in Gleitkomma ergäbe lam s / (1 - lam) 40,000000000000007."""
    assert 0.8 * 10 / (1 - 0.8) != 40
    assert M.grenze(80, 10) == 40
    assert not M.ausfuehrbar(40, 80, 10) and M.ausfuehrbar(41, 80, 10) and M.erste_ausfuehrbare(80, 10) == 41
    assert ev.status_von(40, 80, 10) == "ueberlastet"
    assert ev.status_von(41, 80, 10) == "ok"
    assert ev.q_min_text(80, 10) == "40" and ev.q_min_text(70, 10) == "23,33"


def test_rechengrenze():
    assert M.erste_berechenbare(80, 10) == 41                     # Auslastung 0,9951, unter 0,999
    assert M.ausfuehrbar(181, 90, 20) and not M.berechenbar(181, 90, 20)     # Auslastung 0,99945 > 0,999
    assert M.erste_berechenbare(90, 20) == 182 and ev.status_von(182, 90, 20) == "ok"
    assert ev.status_von(181, 90, 20) == "nicht_gerechnet"


# --- Formeln von Hand -------------------------------------------------------------------------------------------------------------

def test_losbildung_ist_das_mittel_ueber_die_teile():
    for q in range(1, 30):
        assert float(M.losbildung(q, LAM)) == pytest.approx(sum((q - i) / LAM for i in range(1, q + 1)) / q)
    assert float(M.losbildung(13, LAM)) == 12.0


@pytest.mark.parametrize("q, hand", [(12, 11 + F(121, 12) + 22), (13, 12 + F(529, 78) + 23), (14, 13 + F(36, 7) + 24)])
def test_kingman_von_hand(q, hand):
    assert M.kingman_w(q, LAM, S10) == pytest.approx(float(hand), rel=1e-12)


def test_kingman_minimum_und_verwechselte_formel_von_hand():
    q = np.arange(11, 200)
    assert M.bestes_q(q, M.kingman_w(q, LAM, S10)) == 13
    assert M.verwechselt_w(13, LAM, S10) == pytest.approx(float(12 + F(529, 6) + 23), rel=1e-12)
    assert M.bestes_q(q, M.verwechselt_w(q, LAM, S10)) == 19


@pytest.mark.parametrize("q, hand", [(21, F(961, 22) + 31), (22, F(128, 3) + 32), (23, F(1089, 26) + 33)])
def test_auftragslose_feste_bearbeitung_von_hand(q, hand):
    assert M.auftragslose_w(q, LAM, S10) == pytest.approx(float(hand), rel=1e-12)


@pytest.mark.parametrize("q, hand", [(23, F(1518, 13)), (24, F(816, 7)), (25, F(350, 3))])
def test_auftragslose_exponentielle_bearbeitung_von_hand(q, hand):
    assert M.exponentiell_w(q, LAM, S10) == pytest.approx(float(hand), rel=1e-12)


def test_geschlossene_minima_von_hand():
    assert M.qstern_exponentiell(LAM, S10) == pytest.approx(10 * (1 + math.sqrt(2)))
    assert M.qstern_auftragslose(LAM, S10) == pytest.approx(10 * (1 + 2 / math.sqrt(3)))
    q = np.arange(11, 400)
    assert M.bestes_q(q, M.auftragslose_w(q, LAM, S10)) == 22 and M.bestes_q(q, M.exponentiell_w(q, LAM, S10)) == 24


def test_kingman_gleich_pollaczek_khinchine_ohne_losbildung():
    assert M.kingman_w(1, LAM, 0.0) == pytest.approx(1.5)         # M/D/1: 1 + lam / (2 (1 - lam))
    assert M.verwechselt_w(1, LAM, 0.0) == pytest.approx(1.5)
    assert M.auftragslose_w(1, LAM, 0.0) == pytest.approx(1.5)


def test_ueberlast_ist_unendlich_in_allen_formeln():
    for f in (M.kingman_w, M.verwechselt_w, M.auftragslose_w, M.exponentiell_w):
        assert math.isinf(f(10, LAM, S10)) and math.isinf(f(9, LAM, S10)) and math.isfinite(f(11, LAM, S10))
    assert math.isinf(M.exakt_wurzeln(10, LAM, S10))


def test_weitergabe_einzelner_teile_spart_genau_die_halbe_losdauer():
    assert float(M.teilweise_abzug(13)) == 6.0
    for f in (M.kingman_w, M.verwechselt_w, M.auftragslose_w):
        assert f(13, LAM, S10, hand="teil") == pytest.approx(f(13, LAM, S10) - 6.0)
        assert f(1, LAM, 0.5, hand="teil") == pytest.approx(f(1, LAM, 0.5))


def test_streuende_ruestzeit_verlaengert():
    assert M.kingman_w(13, LAM, S10, setup="exponentiell") > M.kingman_w(13, LAM, S10)
    # cs^2 = s^2 / b^2: Zuwachs der Wartezeit = rho / (1 - rho) * s^2 / (2 b)
    assert M.kingman_w(13, LAM, S10, setup="exponentiell") - M.kingman_w(13, LAM, S10) == pytest.approx((23 / 26) / (3 / 26) * 100 / (2 * 23))


# --- Pfad von Hand und Simulation -------------------------------------------------------------------------------------------------

def test_pfad_von_hand_durch_die_lindley_formel(pfad_von_hand):
    h = pfad_von_hand
    bereit = np.array([float(h["ankunft"][1]), float(h["ankunft"][3]), float(h["ankunft"][5])])
    frei = S.fertigstellungen(bereit, np.full(3, h["s"] + h["q"] * h["p"]))
    assert list(frei) == [float(x) for x in h["fertig"]]
    flows = [frei[i // 2] - float(a) for i, a in enumerate(h["ankunft"])]
    assert flows == [float(x) for x in h["durchlauf"]]
    assert sum(h["durchlauf"]) / 6 == F(49, 12)


def test_regelmaessige_teile_geben_2q_plus_9():
    """Der Satz in der App: Teile genau alle 2 Minuten, s = 10, p = 1: kein Warten, W = 2 Q + 9 (auch bei Q = 10)."""
    for q in (10, 11, 24, 60):
        ankunft = 2.0 * np.arange(1, 400 * q + 1)
        lose = ankunft.reshape(-1, q)
        frei = S.fertigstellungen(lose[:, -1], np.full(len(lose), 10.0 + q))
        assert float((frei[:, None] - lose).mean()) == pytest.approx(2 * q + 9)


def test_rng_ist_splitmix64():
    """Bekannte erste Ausgaben von SplitMix64 zum Startwert 0 und die Gleichheit mit der Schleifenfassung."""
    assert [int(v) for v in R.u64(0, 3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
    state, mask = 12345, (1 << 64) - 1
    for value in R.u64(12345, 50):
        state = (state + 0x9E3779B97F4A7C15) & mask
        z = ((state ^ (state >> 30)) * 0xBF58476D1CE4E5B9) & mask
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
        assert int(value) == z ^ (z >> 31)


def test_rng_stroeme_sind_verschieden_und_exponential_hat_das_mittel():
    a = R.gleichverteilt(1, 1, 5)
    assert not np.allclose(a, R.gleichverteilt(1, 2, 5)) and not np.allclose(a, R.gleichverteilt(2, 1, 5))
    assert np.array_equal(a, R.gleichverteilt(1, 1, 5)) and (a >= 0).all() and (a < 1).all()
    assert R.exponential(3, 1, 200_000, 2.0).mean() == pytest.approx(2.0, rel=0.01)
    assert set(np.unique(R.ganzzahlen(4, 3, 1000, 4))) == {0, 1, 2, 3}


def test_simulation_trifft_die_exakten_werte_im_band():
    for q, setup, world in ((55, "fest", "teile"), (81, "fest", "lose"), (60, "exponentiell", "teile")):
        mean, se = S.simuliere(q, 0.8, 10, 1.0, setup, world, "los", parts=200_000, runs=6, seed=7)
        exact = D.kurve(80, 10, setup, world).wert(q)
        assert abs(mean - exact) < 5 * se + 0.01 * exact, (q, setup, world, mean, exact)


def test_simulation_einzelne_teile_spart_die_halbe_losdauer():
    a, _ = S.simuliere(55, 0.8, 10, hand="los", parts=100_000, runs=3, seed=3)
    b, _ = S.simuliere(55, 0.8, 10, hand="teil", parts=100_000, runs=3, seed=3)
    assert a - b == pytest.approx((55 - 1) / 2, rel=1e-9)


def test_varianten_mit_einem_produkt_ist_der_einproduktfall():
    ankunft, produkt = S.varianten_eingabe(1, 0.8, 400_000, 5)
    one = S.varianten_lauf(55, 10, 1.0, ankunft, produkt, 1)
    assert one == pytest.approx(D.kurve(80, 10).wert(55), rel=0.02)


# --- Kosten -------------------------------------------------------------------------------------------------------------------------

def test_eoq_und_kosten_von_hand():
    assert K.eoq(0.5, 10, 30) == 17                               # sqrt(300) = 17,32
    assert K.eoq(0.8, 10, 30) == 22                               # sqrt(480) = 21,9
    # Definition 1: 30*10*0,5/17 + 0,5 * W(17); Definition 2: zusätzlich (17 - 1) / 2
    assert K.kosten(17, 40.0, 0.5, 10, 30, 1) == pytest.approx(150 / 17 + 20)
    assert K.kosten(17, 40.0, 0.5, 10, 30, 2) == pytest.approx(150 / 17 + 20 + 8)


def test_eoq_mit_kingman_von_hand():
    """gamma = 30: kostenoptimal (Kingman) 15 liegt zwischen Q der kürzesten Durchlaufzeit 13 und EOQ 17; Mehrkosten 0,87 %."""
    q = np.arange(11, 200)
    cost = K.kosten(q, M.kingman_w(q, 0.5, 10), 0.5, 10, 30)
    assert int(q[int(np.argmin(cost))]) == 15
    assert float(cost[17 - 11] / cost[15 - 11]) == pytest.approx(1.0087, abs=5e-4)
    assert not M.ausfuehrbar(K.eoq(0.8, 10, 30), 80, 10)         # EOQ 22 < Q_min 40


def test_kapazitaetstest_von_hand():
    assert K.kapazitaet(16, 50, 5, 100) == (6, F(1, 2) + F(1, 2) * 5 / 6)      # 0,917
    assert K.kapazitaet(32, 50, 5, 100)[1] == F(9, 8)                          # 1,125
    assert K.kapazitaet(2, 80, 5, 100) == (20, F(1))                           # genau 1: nicht ausführbar
    assert ev.kapazitaetstabelle(80, 5, 100)[1]["Urteil"] == "überlastet"


# --- Randfälle ------------------------------------------------------------------------------------------------------------------------

def test_ohne_ruesten_ist_das_einzelstueck_am_besten():
    q = np.arange(1, 50)
    assert M.bestes_q(q, M.kingman_w(q, 0.8, 0.0)) == 1
    assert M.bestes_q(q, [M.exakt_wurzeln(int(v), 0.8, 0.0) for v in q]) == 1


def test_q_eins_ist_md1():
    assert M.exakt_wurzeln(1, 0.5, 0.0) == pytest.approx(1.5)


def test_kurven_der_daten_haben_keine_luecke():
    for r in C.RHO_PCT:
        for s in C.S_VALUES:
            lo, hi = D.q_grenzen(r, s)
            for setup in C.SETUPS:
                k = D.kurve(r, s, setup)
                assert len(k.q) == hi - lo + 1 and np.isfinite(k.w).all() and (k.w > 0).all()
                assert k.wert(lo - 1) is None and k.wert(hi + 1) is None


def test_reglergrenze_haelt_alle_presets_und_alle_gewaehlten_losgroessen():
    for p in C.PRESETS.values():
        assert 1 <= p["q"] <= D.q_grenzen(p["rho"], p["s"])[1]
