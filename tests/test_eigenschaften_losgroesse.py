"""Eigenschaften des Modells und Prüfung der vorgerechneten Dateien: Zeitskalierung, Monotonie, Grenze, Weitergabe, Kingman,
jede Auswahl wirkt, Datendateien vollständig und mit frischer Rechnung verträglich."""

from dataclasses import replace

import numpy as np
import pytest

import lgd_constants as C
import lgd_daten as D
import lgd_evaluation as ev
import lgd_model as M
import lgd_sim as S
from lgd_exact import kette_w

ZELLEN = [(r, s) for r in C.RHO_PCT for s in C.S_VALUES]


@pytest.mark.parametrize("c", [2.0, 7.5])
@pytest.mark.parametrize("setup", C.SETUPS)
def test_zeitskalierung_skaliert_die_zeit_und_laesst_das_minimum(c, setup):
    lam, s = 0.7, 5.0
    q = np.arange(M.erste_ausfuehrbare(70, 5), 60)
    basis = np.array([M.exakt_wurzeln(int(k), lam, s, 1.0, setup) for k in q])
    skaliert = np.array([M.exakt_wurzeln(int(k), lam / c, s * c, c, setup) for k in q])
    assert np.allclose(skaliert, c * basis, rtol=1e-9)
    assert np.argmin(skaliert) == np.argmin(basis)
    for formel in (M.kingman_w, M.verwechselt_w, M.auftragslose_w):
        assert np.allclose(formel(q, lam / c, s * c, c, setup), c * np.asarray(formel(q, lam, s, 1.0, setup)), rtol=1e-12)


@pytest.mark.parametrize("setup", C.SETUPS)
def test_durchlaufzeit_und_grenze_wachsen_mit_der_ruestzeit(setup):
    for rho in C.RHO_PCT:
        for s1, s2 in zip(C.S_VALUES, C.S_VALUES[1:]):
            a, b = D.kurve(rho, s1, setup), D.kurve(rho, s2, setup)
            gemeinsam = np.intersect1d(a.q, b.q)
            assert len(gemeinsam) > 0
            assert all(b.wert(int(q)) > a.wert(int(q)) for q in gemeinsam), (rho, s1, s2)
            assert M.grenze(rho, s2) > M.grenze(rho, s1)
            assert b.wstern > a.wstern


def test_auslastung_faellt_in_q_und_die_grenze_trennt_genau():
    for rho, s in ZELLEN:
        lam = M.lam_from_pct(rho)
        q = np.arange(1, 500)
        u = M.auslastung(q, lam, s)
        assert np.all(np.diff(u) < 0)
        for k in range(1, 400):
            ueber = k > M.grenze(rho, s)
            assert M.ausfuehrbar(k, rho, s) == ueber, (rho, s, k)


@pytest.mark.parametrize("setup", C.SETUPS)
def test_einzelne_teile_sind_nie_langsamer_und_bei_q_eins_gleich(setup):
    for rho, s in ZELLEN:
        for world in C.WORLDS:
            los, teil = D.kurve(rho, s, setup, world, "los"), D.kurve(rho, s, setup, world, "teil")
            assert np.all(teil.w <= los.w + 1e-9)
            assert np.allclose(los.w - teil.w, (los.q - 1) / 2.0)
            assert teil.wstern <= los.wstern
    assert D.kurve(30, 1, setup, "teile", "teil").wert(1) == D.kurve(30, 1, setup, "teile", "los").wert(1)


def test_kingman_q_stern_waechst_mit_der_ruestzeit():
    for rho in C.RHO_PCT:
        werte = [r["q_kingman"] for r in ev.karte("fest") if r["rho"] == rho]
        assert werte == sorted(werte), rho


def test_gesammelte_teile_sind_nie_langsamer_als_auftragslose_mit_losbildung_dazu():
    """Die Losabstände gesammelter Teile streuen weniger: die Wartezeit vor der Station (W ohne Losbildung) liegt unter der der Auftragslose."""
    for rho, s in ZELLEN:
        lam = M.lam_from_pct(rho)
        t, lo = D.kurve(rho, s, "fest", "teile"), D.kurve(rho, s, "fest", "lose")
        assert np.all(t.w - M.losbildung(t.q, lam) <= lo.w * (1 + 1e-9)), (rho, s)


BASIS = ev.Settings(rho=80, s=10, q=61, gamma=300)


@pytest.mark.parametrize("feld, anderer", [("rho", 70), ("s", 5), ("q", 55), ("setup", "exponentiell"), ("world", "lose"), ("hand", "teil")])
def test_jede_auswahl_aendert_das_ergebnis(feld, anderer):
    a, b = ev.analyse(BASIS), ev.analyse(replace(BASIS, **{feld: anderer}))
    assert (a.w, a.last, a.kurve.qstern) != (b.w, b.last, b.kurve.qstern)


def test_eoq_auswahlen_aendern_die_meldung():
    basis = ev.verdict_eoq(80, 10, 300, 1)
    assert ev.verdict_eoq(80, 10, 1000, 1) != basis
    assert ev.verdict_eoq(80, 10, 300, 2) != basis
    assert ev.verdict_kapazitaet(80, 10, 300) != ev.verdict_kapazitaet(80, 10, 1000)


def test_jede_anzahl_varianten_hat_eine_eigene_zeile():
    zeilen = [ev.varianten_zeile(n) for n in C.VAR_N]
    assert len({z["w"] for z in zeilen}) == len(C.VAR_N)


# --- Datendateien ------------------------------------------------------------------------------------------------------------

def test_exakte_datei_ist_vollstaendig():
    d = D.exakt_daten()
    assert set(d["zellen"]) == {f"{r}_{s}" for r, s in ZELLEN}
    assert d["rho_max_promille"] == C.RHO_MAX_EXAKT_PROMILLE
    for rho, s in ZELLEN:
        c = D.zelle(rho, s)
        assert c["q_lo"] == M.erste_berechenbare(rho, s, C.RHO_MAX_EXAKT_PROMILLE)
        for setup in C.SETUPS:
            werte = np.array(c["werte"][setup])
            assert len(werte) == c["q_hi"] - c["q_lo"] + 1 and np.all(np.isfinite(werte)) and np.all(werte > 0)
    assert sum(len(w) for c in d["zellen"].values() for w in c["werte"].values()) == 7830


@pytest.mark.parametrize("rho, s", [(30, 1), (50, 2), (70, 5), (80, 10)])
@pytest.mark.parametrize("setup", C.SETUPS)
def test_stichprobe_der_kette_gleich_der_datei(rho, s, setup):
    c = D.zelle(rho, s)
    k = D.kurve(rho, s, setup)
    for q in sorted({c["q_lo"] + 1, k.qstern, c["q_hi"]}):
        assert kette_w(q, M.lam_from_pct(rho), s, 1.0, setup) == pytest.approx(k.wert(q), rel=1e-7)


@pytest.mark.parametrize("n, q", [(1, 49), (4, 49), (16, 55)])
def test_varianten_datei_im_band_einer_kleineren_rechnung(n, q):
    d = D.varianten_daten()
    werte = []
    for seed in (201, 202, 203, 204):
        ankunft, produkt = S.varianten_eingabe(n, 0.8, 500_000, seed)
        werte.append(S.varianten_lauf(q, C.VAR_S, 1.0, ankunft, produkt, n))
    ref = d["n"][str(n)]["mittel"][d["q"].index(q)]
    se = np.std(werte, ddof=1) / 2
    assert abs(np.mean(werte) - ref) <= 4 * se + 0.01 * ref


def test_varianten_datei_hat_die_beschriebene_form():
    d = D.varianten_daten()
    assert d["q"] == list(C.VAR_Q) and d["laeufe"] == 20 and d["teile_je_lauf"] == 2_000_000 and d["zufalls_seeds"] == [1, 20]
    assert set(d["n"]) == {str(n) for n in C.VAR_N}
    for v in d["n"].values():
        assert len(v["mittel"]) == len(d["q"])
        assert v["abstand_zum_besten"][int(np.argmin(v["mittel"]))] == 0.0
