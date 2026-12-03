"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import lgd_constants as C
import lgd_cost as K
import lgd_daten as D
import lgd_evaluation as ev
import lgd_model as M


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=400):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.22),
                      plot_bgcolor="rgba(0,0,0,0)", separators=",.")
    return lock_axes(fig)


def _x_bereich(q_arr, qstern: int, q_sel: int) -> tuple[int, int]:
    hi = max(int(2.5 * qstern), int(1.15 * q_sel), qstern + 20)
    return int(q_arr[0]), int(min(hi, q_arr[-1]))


def _y_deckel(w_arr, wstern: float, werte: list[float]) -> float:
    cap = 3.0 * wstern
    for v in werte:
        if v is not None:
            cap = max(cap, 1.15 * v)
    return float(min(cap, float(np.max(w_arr)) * 1.05))


def _linie(fig, x, text, color, dash, position="top left", row=None):
    kw = {"row": row, "col": 1} if row else {}
    fig.add_vline(x=x, line=dict(color=color, dash=dash, width=1.5), annotation_text=text, annotation_position=position,
                  annotation_font_color=color, **kw)


def zeigt_ueberlast(q_min: float) -> bool:
    """Gibt es eine überlastete ganze Losgröße (Q = 1 ... Q_min)?"""
    return q_min >= 1


def achsenanfang(q_min: float, hi: float) -> float:
    """Linker Achsenrand: so weit links von Q_min, dass die rote Fläche sichtbar ist (bis etwa ein Zehntel der Breite, nie unter 0)."""
    return max(0.0, q_min - 0.12 * (hi - q_min))


def _rot(fig, x0: float, q_min: float, row=None):
    kw = {"row": row, "col": 1} if row else {}
    fig.add_vrect(x0=x0, x1=q_min, fillcolor="rgba(180,40,40,0.16)", line_width=0, **kw)


def zerlegung(a):
    """Anteile Losbildung, Rüsten und Bearbeiten sowie Warten vor der Station, passend zur Welt und Weitergabe."""
    x, k = a.settings, a.kurve
    bildung = M.losbildung(k.q, a.lam) if x.world == "teile" else np.zeros(len(k.q))
    belegung = M.bearbeitung(k.q, x.s, C.P_MIN)
    if x.hand == "teil":
        belegung = belegung - M.teilweise_abzug(k.q, C.P_MIN)
    warten = np.maximum(k.w - bildung - belegung, 0.0)
    return bildung, warten, belegung


def build_durchlauf(a, q_min: float):
    """Durchlaufzeit über der Losgröße mit Zerlegung, Grenze Q_min, Q* und gewählter Losgröße."""
    x, k = a.settings, a.kurve
    bildung, warten, belegung = zerlegung(a)
    lo, hi = _x_bereich(k.q, k.qstern, x.q)
    mask = (k.q >= lo) & (k.q <= hi)
    q = k.q[mask]
    fig = go.Figure()
    teile = [(belegung, "Rüsten und Bearbeiten", C.COLOR_SERVICE)]
    if x.world == "teile":
        teile.append((bildung, "Losbildung", C.COLOR_FORMATION))
    teile.append((warten, "Warten vor der Station", C.COLOR_WAIT))
    for werte, name, color in teile:
        fig.add_trace(go.Scatter(x=q, y=np.round(werte[mask], 3), stackgroup="teile", mode="lines", name=name, line=dict(width=0),
                                 fillcolor=color, hovertemplate="Q = %{x}: %{y:.1f} min<extra>" + name + "</extra>"))
    fig.add_trace(go.Scatter(x=q, y=np.round(k.w[mask], 3), mode="lines", name="Durchlaufzeit (exakt)", line=dict(color=C.COLOR_TOTAL, width=3),
                             hovertemplate="Q = %{x}: %{y:.1f} min<extra>exakt</extra>"))
    links = achsenanfang(q_min, hi)
    if zeigt_ueberlast(q_min):
        _rot(fig, links, q_min)
    _linie(fig, q_min, "Grenze Q_min", C.COLOR_LIMIT, "dash", "top right")
    _linie(fig, k.qstern, f"Q* = {k.qstern}", C.COLOR_TOTAL, "dot", "bottom right")
    if a.w is not None:
        fig.add_trace(go.Scatter(x=[x.q], y=[a.w], mode="markers", name=f"gewählt Q = {x.q}", marker=dict(size=13, color=C.COLOR_CONFUSED),
                                 hovertemplate="Q = %{x}: %{y:.1f} min<extra>gewählt</extra>"))
    cap = _y_deckel(k.w[mask], k.wstern, [a.w])
    fig.update_yaxes(title_text="Durchlaufzeit (min)", range=[0, cap])
    fig.update_xaxes(title_text="Losgröße Q (Teile)", range=[links, hi])
    return _base(fig, 430)


def build_ankunft(i, q_sel: int):
    """Experiment 2: exakte Kurve der gewählten Welt, die beiden Näherungen und die jeweils gewählten Losgrößen."""
    x = i.settings
    world = x.world
    exact = i.teile if world == "teile" else i.lose
    lo, hi = _x_bereich(i.q, max(i.teile.qstern, i.lose.qstern), q_sel)
    hi = min(max(hi, int(1.2 * i.q_verwechselt)), int(i.q[-1]))
    mask = (i.q >= lo) & (i.q <= hi)
    q = i.q[mask]
    fig = go.Figure()
    label = "exakt, gesammelte Teile (je Teil)" if world == "teile" else "exakt, Auftragslose (je Los)"
    fig.add_trace(go.Scatter(x=q, y=np.round(exact.w[mask], 3), mode="lines", name=label, line=dict(color=C.COLOR_TOTAL, width=3)))
    if world == "teile":
        fig.add_trace(go.Scatter(x=q, y=np.round(i.kingman[mask], 3), mode="lines", name="Kingman, ca² = 1/Q",
                                 line=dict(color=C.COLOR_KINGMAN, width=2, dash="dash")))
        fig.add_trace(go.Scatter(x=q, y=np.round(i.verwechselt[mask], 3), mode="lines", name="verwechselt: ca² = 1",
                                 line=dict(color=C.COLOR_CONFUSED, width=2)))
        marks = [(i.teile.qstern, "Q* exakt", C.COLOR_TOTAL), (i.q_verwechselt, "Q aus ca² = 1", C.COLOR_CONFUSED),
                 (i.lose.qstern, "Q der Auftragslose", C.COLOR_OTHER_WORLD)]
    else:
        fig.add_trace(go.Scatter(x=q, y=np.round(i.kingman[mask], 3), mode="lines", name="Kingman für gesammelte Teile (je Teil)",
                                 line=dict(color=C.COLOR_KINGMAN, width=2, dash="dash")))
        marks = [(i.lose.qstern, "Q* der Auftragslose", C.COLOR_TOTAL), (i.q_kingman, "Q aus Kingman", C.COLOR_KINGMAN)]
    seen = {}
    for value, name, color in marks:
        w = exact.wert(value)
        fig.add_trace(go.Scatter(x=[value], y=[w], mode="markers", name=f"{name} = {value}",
                                 marker=dict(size=12 - 2 * seen.get(value, 0), color=color, symbol="diamond")))
        seen[value] = seen.get(value, 0) + 1
    cap = _y_deckel(exact.w[mask], exact.wstern, [exact.wert(m[0]) for m in marks] + [1.3 * exact.wstern])
    fig.update_yaxes(title_text="Durchlaufzeit (min)", range=[0, cap * 1.4])
    fig.update_xaxes(title_text="Losgröße Q (Teile)", range=[lo - 1, hi])
    return _base(fig, 400)


def _mehr_text(r) -> str:
    """Zellentext der Mehrzeit; weicht die ganzzahlige Losgröße deutlich von 1,25 mal Q* ab, steht der Faktor darunter."""
    text = f"+{r['mehr']:.1f} %".replace(".", ",")
    if ev.faktor_weicht_ab(r["q125"], r["q_stern"], 1.25):
        text += "<br>" + f"({r['q125'] / r['q_stern']:.2f} × Q*)".replace(".", ",")
    return text


def build_karte(rows, metric: str):
    key = {"ratio": "ratio", "rho": "last", "w": "w", "mehr": "mehr"}[metric]
    z = np.array([[next(r for r in rows if r["rho"] == rho and r["s"] == s)[key] for s in C.S_VALUES] for rho in C.RHO_PCT], dtype=float)
    if metric == "rho":
        z = z * 100.0
        text = [[f"{v:.1f} %".replace(".", ",") for v in row] for row in z]
    elif metric == "mehr":
        text = [[_mehr_text(next(r for r in rows if r["rho"] == rho and r["s"] == s)) for s in C.S_VALUES] for rho in C.RHO_PCT]
    else:
        text = [[f"{v:.2f}".replace(".", ",") if metric == "ratio" else f"{v:.1f}".replace(".", ",") for v in row] for row in z]
    hover = [[(lambda r: f"Q_min = {r['q_min']:.1f}, Q* = {r['q_stern']}, Kingman-Q* = {r['q_kingman']}"
               + (f", verglichen Q = {r['q125']}" if metric == "mehr" else ""))
              (next(r for r in rows if r["rho"] == rho and r["s"] == s)) for s in C.S_VALUES] for rho in C.RHO_PCT]
    fig = go.Figure(go.Heatmap(z=z, x=[f"s = {s}" for s in C.S_VALUES], y=[f"ρ_p = {r / 100:.1f}".replace(".", ",") for r in C.RHO_PCT],
                               text=text, texttemplate="%{text}", customdata=hover, colorscale="Blues", showscale=False,
                               hovertemplate="%{y}, %{x}<br>%{text}<br>%{customdata}<extra></extra>"))
    fig.update_xaxes(title_text="Rüstzeit s (min)")
    fig.update_yaxes(title_text="Auslastung ohne Rüsten")
    return _base(fig, 340)


def build_eoq(rho: int, s: int, gamma: int, kdef: int):
    """Experiment 4: Kosten (oben) und Durchlaufzeit (unten) über Q mit EOQ, Kostenoptimum und Q*."""
    e = K.eoq_analyse(rho, s, gamma, kdef)
    k = D.kurve(rho, s)
    lam = M.lam_from_pct(rho)
    cost = K.kosten(k.q, k.w, lam, s, gamma, kdef)
    hi = int(min(max(2.0 * e.q_eoq, 2.0 * e.q_kosten, 2.5 * k.qstern, k.qstern + 20), k.q[-1]))
    mask = k.q <= hi
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("Kosten je Minute (in Einheiten h)", "Durchlaufzeit je Teil (min)"))
    fig.add_trace(go.Scatter(x=k.q[mask], y=np.round(cost[mask], 3), mode="lines", name="Kosten", line=dict(color=C.COLOR_TOTAL, width=2.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=k.q[mask], y=np.round(k.w[mask], 3), mode="lines", name="Durchlaufzeit", line=dict(color=C.COLOR_KINGMAN, width=2.5)), row=2, col=1)
    cmin = float(cost.min())
    fig.update_yaxes(range=[0, 2.5 * cmin], row=1, col=1)
    fig.update_yaxes(range=[0, 3.0 * k.wstern], row=2, col=1)
    q_min = float(M.grenze(rho, s))
    links = max(0.0, min(achsenanfang(q_min, hi), e.q_eoq - 1.0))     # die EOQ-Linie bleibt im Bild
    for row in (1, 2):
        if zeigt_ueberlast(q_min):
            _rot(fig, links, q_min, row)
        _linie(fig, e.q_eoq, f"EOQ {e.q_eoq}", C.COLOR_EOQ, "dash", "top right", row)
        _linie(fig, e.q_kosten, f"Kosten-Opt. {e.q_kosten}", C.COLOR_TOTAL, "dot", "bottom right", row)
        _linie(fig, k.qstern, f"Q* {k.qstern}", C.COLOR_KINGMAN, "dot", "top left", row)
    fig.update_xaxes(range=[links, hi])
    fig.update_xaxes(title_text="Losgröße Q (Teile)", row=2, col=1)
    fig = _base(fig, 520)
    fig.update_layout(showlegend=False)
    return fig


def build_varianten(n_sel: int, q_sel: int | None):
    d = D.varianten_daten()
    fig = go.Figure()
    for i, n in enumerate(C.VAR_N):
        v = d["n"][str(n)]
        chosen = n == n_sel
        fig.add_trace(go.Scatter(x=d["q"], y=np.round(v["mittel"], 2), mode="lines+markers", name=f"N = {n}",
                                 line=dict(color=C.COLOR_N[i], width=4 if chosen else 1.8)))
    if q_sel is not None and d["q"][0] <= q_sel <= d["q"][-1]:
        fig.add_vline(x=q_sel, line=dict(color=C.COLOR_CONFUSED, dash="dot"), annotation_text=f"gewählt {q_sel}")
    fig.update_yaxes(title_text="Durchlaufzeit je Teil (min)", range=[0, 900])
    fig.update_xaxes(title_text="Losgröße je Produkt Q (Raster)", tickvals=d["q"])
    return _base(fig, 360)


def build_varianten_anteile(zeilen):
    """Balken je N beim besten Q des Rasters: Losbildung gegen den Rest."""
    x = [f"N = {z['n']}" for z in zeilen]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=x, y=[round(z["bildung"], 1) for z in zeilen], name="Losbildung", marker_color=C.COLOR_FORMATION))
    fig.add_trace(go.Bar(x=x, y=[round(z["w"] - z["bildung"], 1) for z in zeilen], name="Warten, Rüsten, Bearbeiten", marker_color=C.COLOR_WAIT,
                         text=[f"Q = {z['q']}" for z in zeilen], textposition="outside"))
    fig.update_layout(barmode="stack")
    fig.update_yaxes(title_text="min je Teil", range=[0, 1.2 * max(z["w"] for z in zeilen)])
    return _base(fig, 340)
