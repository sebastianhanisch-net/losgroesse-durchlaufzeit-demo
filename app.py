"""Losgröße und Durchlaufzeit: Fertigungslose mit Rüstzeit - interaktive Fall-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Eine Station mit Rüstzeit je Los: Durchlaufzeit über der Losgröße, die Rolle der Annahme über die Losankünfte, EOQ als Maßstab und
mehrere Varianten. Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import lgd_constants as C
import lgd_cost as K
import lgd_daten as D
import lgd_evaluation as ev
import lgd_model as M
import lgd_sim as S
import lgd_texts as T
import lgd_visualization as V
from lgd_layout import dunkles_design, kopf_css
from lgd_pdf_export import build_pdf
from lgd_presets import (
    begrenze_q,
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Losgröße und Durchlaufzeit – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analyse(settings):
    return ev.analyse(settings)


@st.cache_data(show_spinner=False)
def _zaehlung_text(kdef):
    return ev.verdict_zaehlung(kdef)


@st.cache_data(show_spinner=False)
def _simulation(settings, seed):
    lam = M.lam_from_pct(settings.rho)
    return S.simuliere(settings.q, lam, settings.s, C.P_MIN, settings.setup, settings.world, settings.hand, seed=seed)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in lgd_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📦 Losgröße und Durchlaufzeit: Fertigungslose mit Rüstzeit")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/losgroesse-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Eine Maschine einer erfundenen Fertigungslinie muss vor jedem Los erst hergerichtet werden. Sind die Lose zu klein, geht so viel Zeit für das Rüsten verloren, dass die Maschine mit der ankommenden Arbeit nicht nachkommt. Sind die Lose zu groß, warten die Teile lange, bis ihr Los voll und fertig bearbeitet ist. Dazwischen liegt meist eine Losgröße, bei der die Teile am schnellsten durchlaufen. Wo sie liegt, hängt auch davon ab, wie die Arbeit ankommt: Teil für Teil oder als ganze Aufträge. Eine bekannte Kostenformel prüft nicht, ob die Maschine mit ihrem Vorschlag nachkommt. Alle Werte sind angenommen, und nichts davon ist eine Beratung.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/losgroesse-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.caption(T.ANNAHME_ZEILE)
st.caption("🔗 Die Adresszeile oben spiegelt Ihre Einstellungen wider (außer der Kennzahl der Karte und dem Zufalls-Seed der Simulation) – "
           "einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Station")
    rho = st.select_slider("Auslastung ohne Rüsten ρ_p", options=list(C.RHO_PCT), key="rho_select",
                           format_func=lambda v: ev.zahl(v / 100), help="λ · p: Teile je Minute mal 1 min Bearbeitung je Teil.")
    s = st.select_slider("Rüstzeit s je Los (min)", options=list(C.S_VALUES), key="s_select", help="Vor jedem Los, Mittelwert.")
    setup = st.radio("Rüstzeit", options=list(C.SETUPS), key="setup_radio", format_func=C.SETUP_LABELS.get,
                     help="Fest oder exponentiell verteilt mit demselben Mittel.")
    st.header("📦 Los und Ankünfte")
    q_hi = begrenze_q()
    q = st.slider("Losgröße Q (Teile je Los)", min_value=1, max_value=q_hi, key="q_slider",
                  help="Unter und bei der Grenze Q_min ist die Station überlastet.")
    world = st.radio("Losankünfte", options=list(C.WORLDS), key="world_radio", format_func=C.WORLD_LABELS.get,
                     help="Gesammelte Teile: Lose entstehen aus einem Poisson-Strom von Teilen. Auftragslose: ganze Lose kommen als "
                          "Poisson-Strom. Bearbeitung und Rüsten sind gleich; bei Auftragslosen wird je Los ab dessen Ankunft gezählt.")
    hand = st.radio("Weitergabe", options=list(C.HANDOVERS), key="hand_radio", format_func=C.HANDOVER_LABELS.get,
                    help="Ganzes Los: alle Teile verlassen die Station, wenn das Los fertig ist. Einzelne Teile: jedes sofort.")

# Die Regler für den EOQ-Vergleich und die Variantenzahl stehen im Hauptbereich bei ihrem Abschnitt; ihre Werte liegen schon
# vor dem Zeichnen im Sitzungszustand (Adresszeile, PDF und Hinweis oben brauchen sie).
gamma, kdef, nvar = (st.session_state[key] for key in ("gamma_select", "kdef_radio", "nvar_select"))

sync_query_params({"rho_select": rho, "s_select": s, "q_slider": q, "setup_radio": setup, "world_radio": world, "hand_radio": hand,
                   "gamma_select": gamma, "kdef_radio": kdef, "nvar_select": nvar})

settings = ev.Settings(int(rho), int(s), int(q), setup, world, hand, int(gamma), int(kdef), int(nvar))
a = _analyse(settings)
unit = ev.einheit(world, hand)
q_min = float(M.grenze(settings.rho, settings.s))

# --- Ergebnis --------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.caption("Kennzahlen, Diagramm und PDF gelten für **ein Produkt** an der Station.")
hinweis = ev.hinweis_varianten(settings)
if hinweis:
    st.info(hinweis)
meldung = ev.verdict_status(a)
if meldung:
    getattr(st, meldung[0])(meldung[1])
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Auslastung bei Q", f"{ev.zahl(a.last * 100)} %")
m2.metric("Grenze Q_min", ev.q_min_text(settings.rho, settings.s), help="Ausführbar sind nur Losgrößen über der Grenze.")
ohne = "überlastet" if a.status == "ueberlastet" else "–"
m3.metric(f"Durchlaufzeit ({unit})", ohne if a.w is None else ev.zahl(a.w))
m4.metric("Bestand an der Station", ohne if a.bestand is None else f"{ev.zahl(a.bestand)} Teile", help="Mittlere Teilezahl nach Little: λ · W.")
m5.metric("Über dem Minimum", ohne if a.mehr is None else f"+{ev.prozent(a.mehr)}",
          delta=f"Q* = {a.kurve.qstern}", delta_color="off")
st.plotly_chart(V.build_durchlauf(a, q_min), width="stretch", key="main_chart")
rot = ("Rot hinterlegt: überlastet (bis Q_min)." if V.zeigt_ueberlast(q_min)
       else "Hier ist schon Q = 1 ausführbar, rot hinterlegt ist nichts.")
st.caption(f"Schwarzblau: exakte Durchlaufzeit; Flächen: wofür die Zeit vergeht. {rot} Exakte Werte "
           f"{'vorgerechnet (Markow-Kette)' if world == 'teile' else 'nach Pollaczek-Khinchine, live'}.")

pdf_key = ("pdf", settings)
if st.button("PDF erstellen", key="pdf_make"):
    st.session_state["pdf_bytes"] = (pdf_key, build_pdf(a))
if st.session_state.get("pdf_bytes", (None, None))[0] == pdf_key:
    st.download_button("PDF herunterladen", data=st.session_state["pdf_bytes"][1], file_name="losgroesse_durchlaufzeit.pdf",
                       mime="application/pdf", key="pdf_download")

# --- Kernfrage 1 -------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Welche Losgröße ist am schnellsten, und was kostet es, daneben zu liegen?")
kind, text = ev.verdict_minimum(a)
getattr(st, kind)(text)
st.dataframe(ev.abweichungstabelle(a), hide_index=True, width="stretch",
             column_config={"Auslastung": st.column_config.NumberColumn(format="%.1f %%")})
st.caption(T.GLEICHMAESSIG)

# --- Kernfrage 2 -------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Welche Annahme über die Losankünfte steckt in der Formel?")
i = ev.ankunft(settings)
kind, text = ev.verdict_ankuenfte(i)
getattr(st, kind)(text)
st.plotly_chart(V.build_ankunft(i, settings.q), width="stretch", key="arrival_chart")
st.markdown(f"**Bei der gewählten Losgröße Q = {settings.q}:**")
st.dataframe(ev.tabelle_ankunft(i, settings.q), hide_index=True, width="stretch")

# --- Kernfrage 3 -------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Trifft die EOQ-Menge?")
st.caption("Das Kostenmodell ist eine Annahme: Rüstkosten c · s je Los, Lagerkosten h je Teil und Minute. Gerechnet für gesammelte Teile, "
           "feste Rüstzeit und Weitergabe des ganzen Loses, unabhängig von den Schaltern „Rüstzeit“, „Losankünfte“ und „Weitergabe“. "
           "ρ_p und s kommen aus der Seitenleiste, γ und die Kostendefinition wählen Sie hier.")
c_gamma, c_kdef = st.columns(2)
c_gamma.select_slider("Kostenverhältnis γ = c / h (Teile)", options=list(C.GAMMAS), key="gamma_select",
                      help="Rüstkosten je Minute c geteilt durch Lagerkosten h je Teil und Minute. Spanne erfunden.")
c_kdef.radio("Kostendefinition", options=list(C.COST_DEFS), key="kdef_radio", format_func=C.COST_DEF_LABELS.get,
             help="Definition 2 bewertet zusätzlich fertige Teile, die gleichmäßig abfließen.")
kind, text = ev.verdict_eoq(settings.rho, settings.s, settings.gamma, settings.kdef)
getattr(st, kind)(text)
kind, text = _zaehlung_text(settings.kdef)
getattr(st, kind)(text)
st.plotly_chart(V.build_eoq(settings.rho, settings.s, settings.gamma, settings.kdef), width="stretch", key="eoq_chart")

# --- Karte -------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Wo liegt das Minimum? Karte über Last und Rüstzeit")
metric = st.radio("Kennzahl der Karte", options=list(C.MAP_METRICS), format_func=C.MAP_METRICS.get, horizontal=True, key="map_metric")
rows = ev.karte(setup)
st.plotly_chart(V.build_karte(rows, metric), width="stretch", key="map_chart")
if metric == "mehr":
    st.caption(T.KARTE_MEHR)
kind, text = ev.verdict_karte(rows, setup)
getattr(st, kind)(text)
st.caption(f"Gesammelte Teile, Weitergabe des ganzen Loses, Rüstzeit {C.SETUP_LABELS[setup]} (folgt der Seitenleiste). "
           "Beim Zeigen auf eine Zelle: Grenze, Q* und Kingman-Q*.")

# --- Mehrere Varianten ------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Mehrere Varianten an derselben Station")
st.select_slider("Varianten N (gleiche Produkte)", options=list(C.VAR_N), key="nvar_select",
                 help="Wirkt auf Meldung und hervorgehobene Linie in diesem Abschnitt (feste Zelle ρ_p = 0,8, s = 10). "
                      "Die Kennzahlen oben gelten für ein Produkt.")
kind, text = ev.verdict_varianten(settings.nvar)
getattr(st, kind)(text)
st.plotly_chart(V.build_varianten(settings.nvar, ev.varianten_markierung(settings)), width="stretch", key="variants_chart")
st.plotly_chart(V.build_varianten_anteile([ev.varianten_zeile(n) for n in C.VAR_N]), width="stretch", key="share_chart")
st.caption("Vorgerechnete Simulation für die feste Zelle ρ_p = 0,8 und s = 10 min (feste Rüstzeit, gesammelte Teile, ganzes Los), "
           "Losgrößen nur auf dem gezeigten Raster. Je Produkt ein eigenes Los, Rüsten vor jedem Los. Die gepunktete Linie „gewählt“ "
           "erscheint, wenn in der Seitenleiste ρ_p = 0,8 und s = 10 min stehen und Q im Rasterbereich liegt.")
st.markdown("**Kapazitätstest: jedes Produkt in seiner eigenen EOQ-Menge** (deterministisch; ρ_p und s aus der Seitenleiste, γ aus dem Abschnitt „Trifft die EOQ-Menge?“)")
st.dataframe(ev.kapazitaetstabelle(settings.rho, settings.s, settings.gamma), hide_index=True, width="stretch",
             column_config={"Auslastung": st.column_config.NumberColumn(format="%.1f %%")})
kind, text = ev.verdict_kapazitaet(settings.rho, settings.s, settings.gamma)
getattr(st, kind)(text)

st.markdown("---")

# --- Methodenvergleich -------------------------------------------------------------------------------------------------------------------------

with st.expander("🔧 Wie wir das erreichen – vollständiger Methodenvergleich"):
    tab_k, tab_pk, tab_cf, tab_sim, tab_ex = st.tabs(["Kingman", "Pollaczek-Khinchine", "Geschlossene Formeln", "Simulation", "🧮 Exakt"])
    lam = a.lam
    with tab_k:
        st.markdown(T.METHODEN["kingman"])
        st.markdown(f"Kingman-Q* dieser Einstellung: **{i.q_kingman}**; exaktes Q* der gesammelten Teile: **{i.teile.qstern}**.")
    with tab_pk:
        st.markdown(T.METHODEN["pk"])
        st.markdown(f"Aus der verwechselten Formel: **Q = {i.q_verwechselt}**; exaktes Q* der Auftragslose: **{i.lose.qstern}**.")
    with tab_cf:
        st.markdown(T.METHODEN["geschlossen"])
        if setup == "exponentiell":
            st.info("Die geschlossenen Formeln gelten für feste Rüstzeit. Bei streuender Rüstzeit sucht die App die beste ganze Losgröße.")
        else:
            real_b = M.qstern_auftragslose(lam, settings.s)
            real_a = M.qstern_exponentiell(lam, settings.s)
            exp_best = M.bestes_q(i.q, M.exponentiell_w(i.q, lam, settings.s))
            lose_los = D.kurve(settings.rho, settings.s, "fest", "lose", "los")
            st.dataframe([
                {"Modell": "Auftragslose, feste Bearbeitung", "Q* aus der Formel": ev.zahl(float(real_b), 2),
                 "beste ganze Losgröße": lose_los.qstern, "Durchlaufzeit je Los dort (min)": ev.zahl(lose_los.wstern)},
                {"Modell": "Auftragslose, exponentielle Bearbeitung", "Q* aus der Formel": ev.zahl(float(real_a), 2),
                 "beste ganze Losgröße": exp_best, "Durchlaufzeit je Los dort (min)": ev.zahl(float(M.exponentiell_w(exp_best, lam, settings.s)))},
            ], hide_index=True, width="stretch")
            st.caption("Für Weitergabe des ganzen Loses. Das zweite Modell ändert auch die Verteilung der Bearbeitung, nicht nur die Ankünfte.")
    with tab_sim:
        st.markdown(T.METHODEN["simulation"])
        if a.status != "ok":
            st.info("Bei dieser Losgröße gibt es keinen stationären Wert zu vergleichen; wählen Sie eine ausführbare Losgröße.")
        else:
            seed = int(st.number_input("Zufalls-Seed der Simulation", 0, C.SEED_MAX, C.DEFAULT_SIM_SEED, step=1, key="sim_seed"))
            if st.button(f"Simulation starten ({C.SIM_RUNS} Läufe zu {ev.zahl(C.SIM_PARTS, 0)} Teilen)", key="sim_start"):
                st.session_state["sim_done"] = (settings, seed)
            if st.session_state.get("sim_done") == (settings, seed):
                with st.spinner("Simuliere..."):
                    mittel, fehler = _simulation(settings, seed)
                st.metric(f"Simulation ({unit})", f"{ev.zahl(mittel, 2)} ± {ev.zahl(fehler, 2)}",
                          delta=f"{ev.zahl((mittel / a.w - 1) * 100, 2)} % gegen exakt", delta_color="off")
    with tab_ex:
        st.markdown(T.METHODEN["exakt"])
        if world != "teile":
            st.info("Für Auftragslose ist die Pollaczek-Khinchine-Formel exakt; die Kette wird nur für gesammelte Teile gebraucht.")
        elif a.status != "ok":
            st.info("Bei dieser Losgröße wird kein exakter Wert gezeigt.")
        else:
            if st.button("Gegenrechnung über die Wurzeln", key="roots_start"):
                st.session_state["roots_done"] = settings
            if st.session_state.get("roots_done") == settings:
                value = M.exakt_wurzeln(settings.q, lam, settings.s, C.P_MIN, setup)
                if hand == "teil":
                    value -= float(M.teilweise_abzug(settings.q, C.P_MIN))
                st.markdown(f"Kette (vorgerechnet): **{ev.zahl(a.w, 6)}** min; Wurzeln (jetzt gerechnet): **{ev.zahl(value, 6)}** min; "
                            f"relative Abweichung {abs(value / a.w - 1):.1e}.")
                st.caption("Zweiter Rechenweg für dieselbe Rekursion: die Nullstellen von zᵠ = E[z^A] im Einheitskreis geben die mittlere Zahl "
                           "zurückbleibender Teile, ohne Zustandsraum.")

with st.expander("🚧 Wo die Annahmen enden"):
    st.markdown(T.GRENZEN)

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/losgroesse-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine Station mit Rüstzeit je Los, die Ankünfte der Arbeit und die Bearbeitungszeit je Teil. Gesucht ist die Losgröße $Q$ mit der kleinsten mittleren Durchlaufzeit.

| Symbol | Bedeutung |
|---|---|
| $\lambda$ | ankommende Teile je Minute |
| $p$ | Bearbeitungszeit je Teil |
| $s$ | mittlere Rüstzeit je Los |
| $Q$ | Losgröße in Teilen |
| $\rho(Q)$ | Auslastung der Station mit Rüsten |
| $Q_{\min}$ | Grenze: nur größere Lose sind ausführbar |
| $W$ | mittlere Durchlaufzeit je Teil |
| $Y$ | Teile, die beim Start eines Loses zurückbleiben |
| $c_a^2$, $c_s^2$ | quadrierte Variationskoeffizienten der Losabstände und der Losbelegung |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/losgroesse-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(T.LESEHILFE)
    st.markdown(T.MODELL_1)
    st.markdown(T.MODELL_2)
    st.caption(T.MODELL_NACHSATZ)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
