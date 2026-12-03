"""Ränder der Oberfläche: jeder Regler an beiden Enden, jede Auswahl, die Knöpfe (PDF, Simulation, Gegenrechnung), überlastete
und nicht gerechnete Losgrößen. Es darf kein Fehler auftreten."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import lgd_constants as C
import lgd_daten as D

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def lauf(**params) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    for key, value in params.items():
        at.query_params[key] = str(value)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def klick(at: AppTest, key: str) -> AppTest:
    next(b for b in at.button if b.key == key).click().run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


@pytest.mark.parametrize("rho", [C.RHO_PCT[0], C.RHO_PCT[-1]])
@pytest.mark.parametrize("s", [C.S_VALUES[0], C.S_VALUES[-1]])
@pytest.mark.parametrize("ende", ["q1", "qlo", "qhi"])
def test_regler_an_beiden_enden(rho, s, ende):
    lo, hi = D.q_grenzen(rho, s)
    q = {"q1": 1, "qlo": lo, "qhi": hi}[ende]
    at = lauf(rho=rho, s=s, q=q)
    assert at.sidebar.slider(key="q_slider").value == q
    assert len(at.metric) >= 5


@pytest.mark.parametrize("params", [
    {"ruest": "exponentiell", "lose": "lose", "weiter": "teil", "kdef": 2, "n": 16, "gamma": 3},
    {"ruest": "exponentiell", "lose": "teile", "weiter": "teil", "kdef": 2, "gamma": 1000},
    {"rho": 30, "s": 1, "q": 1, "ruest": "exponentiell", "lose": "lose", "weiter": "teil"},
    {"rho": 90, "s": 20, "q": 181},
])
def test_kombinationen(params):
    lauf(**params)


def test_jede_kennzahl_der_karte():
    at = lauf()
    for metric in C.MAP_METRICS:
        at.radio(key="map_metric").set_value(metric).run()
        assert not at.exception, metric


def test_pdf_wird_erst_auf_knopfdruck_gebaut():
    at = lauf()
    assert "pdf_bytes" not in at.session_state
    klick(at, "pdf_make")
    assert at.session_state["pdf_bytes"][1].startswith(b"%PDF")


@pytest.mark.parametrize("params", [{"q": 49}, {"q": 81, "lose": "lose"}, {"q": 60, "ruest": "exponentiell", "weiter": "teil"}])
def test_simulation_auf_knopfdruck(params):
    at = lauf(**params)
    klick(at, "sim_start")
    assert any(m.label.startswith("Simulation") for m in at.metric)


@pytest.mark.parametrize("params", [{"q": 49}, {"q": 60, "ruest": "exponentiell", "weiter": "teil"}])
def test_gegenrechnung_ueber_die_wurzeln(params):
    at = lauf(**params)
    klick(at, "roots_start")
    assert any("Wurzeln (jetzt gerechnet)" in m.value for m in at.markdown)


@pytest.mark.parametrize("params, rot", [({}, True), ({"rho": 30, "s": 1, "q": 1}, False)])
def test_bildunterschrift_nennt_rot_nur_bei_ueberlast(params, rot):
    captions = [c.value for c in lauf(**params).main.caption]
    assert any("Rot hinterlegt: überlastet (bis Q_min)." in c for c in captions) == rot
    assert any("rot hinterlegt ist nichts" in c for c in captions) == (not rot)


def test_ueberlastet_zeigt_meldung_und_keine_zahl():
    at = lauf(q=20)
    assert any("überlastet" in e.value for e in at.main.error)
    werte = {m.label: m.value for m in at.metric}
    assert werte["Durchlaufzeit (min je Teil)"] == "überlastet" and werte["Über dem Minimum"] == "überlastet"
    assert not [b for b in at.button if b.key == "sim_start"]
    klick(at, "pdf_make")


def test_nicht_gerechnet_zeigt_hinweis():
    at = lauf(rho=90, s=20, q=181)
    assert any("Rechengrenze" in i.value for i in at.main.info)
    klick(at, "pdf_make")
