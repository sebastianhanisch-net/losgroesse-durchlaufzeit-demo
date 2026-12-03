"""Permalink (Begrenzen, nur zulässige Werte), Presets in der Seitenleiste mit Hervorhebung (Muster des Demo-Portfolios)."""

from dataclasses import dataclass

import streamlit as st

import lgd_constants as C
import lgd_daten as D


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


SETTING_SPECS = {
    "rho_select": SettingSpec("rho", int, C.DEFAULT_RHO, choices=C.RHO_PCT),
    "s_select": SettingSpec("s", int, C.DEFAULT_S, choices=C.S_VALUES),
    "q_slider": SettingSpec("q", int, C.DEFAULT_Q, 1, C.Q_MAX_GLOBAL),
    "setup_radio": SettingSpec("ruest", str, "fest", choices=C.SETUPS),
    "world_radio": SettingSpec("lose", str, "teile", choices=C.WORLDS),
    "hand_radio": SettingSpec("weiter", str, "los", choices=C.HANDOVERS),
    "gamma_select": SettingSpec("gamma", int, C.DEFAULT_GAMMA, choices=C.GAMMAS),
    "kdef_radio": SettingSpec("kdef", int, 1, choices=C.COST_DEFS),
    "nvar_select": SettingSpec("n", int, C.DEFAULT_NVAR, choices=C.VAR_N),
}
PRESET_KEYS = {"rho": "rho_select", "s": "s_select", "q": "q_slider", "setup": "setup_radio", "world": "world_radio",
               "hand": "hand_radio", "gamma": "gamma_select", "kdef": "kdef_radio", "nvar": "nvar_select"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen; ungültige werden ignoriert, Q wird begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param not in qp:
            continue
        try:
            value = spec.caster(qp[spec.url_param])
        except (ValueError, TypeError):
            continue
        if spec.choices is not None:
            if value not in spec.choices:
                continue
        else:
            value = min(max(spec.lo, value), spec.hi)
        st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def begrenze_q():
    """Vor dem Zeichnen des Q-Reglers: Q in die Grenze der gewählten Zelle holen. Gibt die Obergrenze zurück."""
    rho = st.session_state.get("rho_select", C.DEFAULT_RHO)
    s = st.session_state.get("s_select", C.DEFAULT_S)
    hi = D.q_grenzen(rho, s)[1]
    st.session_state["q_slider"] = int(min(max(1, st.session_state.get("q_slider", C.DEFAULT_Q)), hi))
    return hi


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None."""
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(state_key, SETTING_SPECS[state_key].default) == preset[key] for key, state_key in PRESET_KEYS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")
