"""Presets und Permalink: Werte zulässig und innerhalb der Zellgrenzen, Standard-Preset gleich Standardeinstellung, Adresszeile wird
gelesen, ungültige Werte werden ignoriert und die Losgröße begrenzt."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import lgd_constants as C
import lgd_daten as D
import lgd_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_jedes_preset_hat_alle_felder_und_hilfetext():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_werte_sind_zulaessig(name):
    preset = C.PRESETS[name]
    for key, state_key in P.PRESET_KEYS.items():
        spec = P.SETTING_SPECS[state_key]
        if spec.choices is not None:
            assert preset[key] in spec.choices, (name, key)
        else:
            assert spec.lo <= preset[key] <= spec.hi, (name, key)
    assert preset["q"] <= D.q_grenzen(preset["rho"], preset["s"])[1], name


def test_standard_preset_ist_die_standardeinstellung():
    erstes = next(iter(C.PRESETS.values()))
    for key, state_key in P.PRESET_KEYS.items():
        assert erstes[key] == P.SETTING_SPECS[state_key].default, key


def test_presets_unterscheiden_sich():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


def _mit_adresse(**params) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    for key, value in params.items():
        at.query_params[key] = value
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_adresszeile_wird_gelesen():
    at = _mit_adresse(rho="50", s="5", q="9", ruest="exponentiell", lose="lose", weiter="teil", gamma="300", kdef="2", n="8")
    assert at.sidebar.select_slider(key="rho_select").value == 50
    assert at.sidebar.select_slider(key="s_select").value == 5
    assert at.sidebar.slider(key="q_slider").value == 9
    assert at.sidebar.radio(key="setup_radio").value == "exponentiell"
    assert at.sidebar.radio(key="world_radio").value == "lose"
    assert at.sidebar.radio(key="hand_radio").value == "teil"
    assert at.main.select_slider(key="gamma_select").value == 300       # Regler bei ihrem Abschnitt im Hauptbereich
    assert at.main.radio(key="kdef_radio").value == 2
    assert at.main.select_slider(key="nvar_select").value == 8


def test_ungueltige_werte_werden_ignoriert_und_q_begrenzt():
    at = _mit_adresse(rho="55", s="x", q="999999", lose="beides", n="3")
    assert at.sidebar.select_slider(key="rho_select").value == C.DEFAULT_RHO
    assert at.sidebar.select_slider(key="s_select").value == C.DEFAULT_S
    assert at.sidebar.radio(key="world_radio").value == "teile"
    assert at.main.select_slider(key="nvar_select").value == C.DEFAULT_NVAR
    assert at.sidebar.slider(key="q_slider").value == D.q_grenzen(C.DEFAULT_RHO, C.DEFAULT_S)[1]
    assert _mit_adresse(q="-5").sidebar.slider(key="q_slider").value == 1


def test_preset_setzt_die_regler_im_hauptbereich_und_die_adresszeile():
    at = _mit_adresse()
    at.sidebar.button(key="preset_16 Varianten").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.main.select_slider(key="nvar_select").value == 16 and at.query_params["n"] in ("16", ["16"])
    assert any("N = 16 Varianten" in i.value and "einem Produkt" in i.value for i in at.main.info)
    at.main.select_slider(key="nvar_select").set_value(1).run()
    assert not any("rechnen mit einem Produkt" in i.value for i in at.main.info)
    at.main.select_slider(key="gamma_select").set_value(300).run()
    assert at.main.select_slider(key="gamma_select").value == 300 and at.query_params["gamma"] in ("300", ["300"])
    assert any("**EOQ = 69**" in i.value for i in at.main.info)


def test_wechsel_in_eine_kleinere_zelle_begrenzt_q():
    at = _mit_adresse(q="200")
    at.sidebar.select_slider(key="rho_select").set_value(30)
    at.sidebar.select_slider(key="s_select").set_value(1)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.slider(key="q_slider").value == D.q_grenzen(30, 1)[1]
    assert at.sidebar.slider(key="q_slider").max == D.q_grenzen(30, 1)[1]
