"""Kennzahlen und Verdikte als reine Funktionen: die App ruft getattr(st, Art)(Text), die Tests prüfen jede Zahl."""

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

import lgd_constants as C
import lgd_cost as K
import lgd_daten as D
import lgd_model as M


# --- Zahlen im deutschen Format -----------------------------------------------------------------------------------------

def zahl(x: float, stellen: int = 1) -> str:
    """Dezimalkomma und Tausenderpunkt."""
    text = f"{x:,.{stellen}f}"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def prozent(ratio: float, stellen: int = 1) -> str:
    """Verhältnis -> „x,y %“ Mehr gegenüber 1."""
    return f"{zahl((ratio - 1.0) * 100.0, stellen)} %"


def runde(x: float) -> int:
    """Kaufmännisch runden, mindestens 1."""
    return max(1, int(math.floor(x + 0.5)))


def q_min_text(rho_pct: int, s: int) -> str:
    g = M.grenze(rho_pct, s)
    return str(g.numerator) if g.denominator == 1 else zahl(float(g), 2)


# --- Einstellungen und Grundanalyse -----------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Settings:
    rho: int = C.DEFAULT_RHO
    s: int = C.DEFAULT_S
    q: int = C.DEFAULT_Q
    setup: str = "fest"
    world: str = "teile"
    hand: str = "los"
    gamma: int = C.DEFAULT_GAMMA
    kdef: int = 1
    nvar: int = C.DEFAULT_NVAR


@dataclass(frozen=True)
class Analyse:
    settings: Settings
    lam: float
    kurve: D.Kurve
    last: float                    # Auslastung bei Q
    status: str                    # "ok", "ueberlastet" oder "nicht_gerechnet"
    w: float | None                # Durchlaufzeit bei Q
    bestand: float | None          # Teile an der Station (Little)
    mehr: float | None             # W(Q) / W(Q*)


def status_von(q: int, rho_pct: int, s: int) -> str:
    if not M.ausfuehrbar(q, rho_pct, s):
        return "ueberlastet"
    if not M.berechenbar(q, rho_pct, s, C.RHO_MAX_EXAKT_PROMILLE):
        return "nicht_gerechnet"
    return "ok"


def analyse(x: Settings) -> Analyse:
    lam = M.lam_from_pct(x.rho)
    k = D.kurve(x.rho, x.s, x.setup, x.world, x.hand)
    status = status_von(x.q, x.rho, x.s)
    w = k.wert(x.q) if status == "ok" else None
    return Analyse(x, lam, k, float(M.auslastung(x.q, lam, x.s)), status, w,
                   None if w is None else lam * w, None if w is None else w / k.wstern)


def einheit(world: str, hand: str) -> str:
    if world == "teile":
        return "min je Teil"
    return "min je Los" if hand == "los" else "min je Teil ab Ankunft des Loses"


def bedingung(x: Settings) -> str:
    setup = "bei fester Rüstzeit" if x.setup == "fest" else "bei streuender (exponentieller) Rüstzeit"
    return (f"Gilt für {C.WORLD_LABELS[x.world]} als Poisson-Strom {setup}, Weitergabe: {C.HANDOVER_LABELS[x.hand]}, "
            "eine Station, ein Produkt, Reihenfolge FIFO.")


def hinweis_varianten(x: Settings) -> str | None:
    """Hinweis über den Kennzahlen, wenn mehrere Varianten gewählt sind."""
    if x.nvar == 1:
        return None
    return (f"Gewählt sind N = {x.nvar} Varianten. Das wirkt im Abschnitt „Mehrere Varianten an derselben Station“ weiter unten; "
            "die Kennzahlen hier rechnen mit einem Produkt.")


def faktor_weicht_ab(q: int, qstern: int, faktor: float) -> bool:
    """Weicht die auf ganze Teile gerundete Losgröße um mehr als 2 % vom genannten Vielfachen von Q* ab?"""
    return abs(q / qstern / faktor - 1.0) > 0.02


def vergleich_bei(a: Analyse, q: int) -> tuple[str, float | None]:
    """(Status, W(q) / W(Q*)) für eine andere Losgröße derselben Einstellung."""
    x = a.settings
    status = status_von(q, x.rho, x.s)
    if status != "ok":
        return status, None
    w = a.kurve.wert(q)
    if w is None:
        return "nicht_gerechnet", None
    return status, w / a.kurve.wstern


def _abweichung_satz(label: str, status: str, ratio: float | None) -> str:
    if status == "ueberlastet":
        return f"{label} ist nicht ausführbar (Auslastung mindestens 100 %)."
    if status == "nicht_gerechnet":
        return f"{label} wird nicht gerechnet (Auslastung über 99,9 %)."
    return f"{label} braucht {prozent(ratio)} länger."


def verdict_status(a: Analyse) -> tuple[str, str] | None:
    """Meldung, wenn zur gewählten Losgröße keine Zahl gezeigt wird."""
    x = a.settings
    if a.status == "ueberlastet":
        return "error", (f"Q = {x.q} ist **überlastet**: Die Auslastung wäre {zahl(a.last * 100)} %. Ausführbar sind nur Losgrößen "
                         f"über der Grenze Q_min = {q_min_text(x.rho, x.s)}; die Warteschlange wüchse sonst unbegrenzt.")
    if a.status == "nicht_gerechnet":
        return "info", (f"Q = {x.q} liegt so nah an der Grenze (Auslastung {zahl(a.last * 100, 2)} %), dass hier kein exakter Wert "
                        "gerechnet wird (Rechengrenze 99,9 %). Die Durchlaufzeit ist dort sehr lang.")
    return None


def _grenzsatz(x: Settings) -> str:
    g = M.grenze(x.rho, x.s)
    if g < 1:
        return f"Hier ist schon Q = 1 ausführbar (die Grenze liegt bei Q_min = {q_min_text(x.rho, x.s)})."
    if g.denominator == 1:
        return f"Bis Q_min = {g.numerator} ist die Station überlastet (bei Q = {g.numerator} ist die Auslastung 1)."
    return (f"Bis Q = {g.numerator // g.denominator} ist die Station überlastet (die Grenze liegt bei Q_min = {q_min_text(x.rho, x.s)}; "
            "ausführbar sind nur Q > Q_min).")


def verdict_minimum(a: Analyse) -> tuple[str, str]:
    """Experiment 1: Wo ist die Durchlaufzeit am kürzesten, was kostet es, daneben zu liegen?"""
    x, k = a.settings, a.kurve
    unit = einheit(x.world, x.hand)
    lam = a.lam
    last = float(M.auslastung(k.qstern, lam, x.s))
    teile = [_grenzsatz(x)]
    if k.qstern == 1:
        kind = "info"
        teile.append(f"**Kein U:** Das Einzelstück (Q = 1) ist am schnellsten ({zahl(k.wstern, 2)} {unit}, Auslastung {zahl(last * 100)} %), "
                     "größere Lose verlängern die Durchlaufzeit.")
    else:
        kind = "success"
        teile.append(f"Am kürzesten ist die Durchlaufzeit bei **Q = {k.qstern}**: {zahl(k.wstern)} {unit} (Auslastung {zahl(last * 100)} %, "
                     f"Bestand {zahl(lam * k.wstern)} Teile).")
    genannt = {k.qstern}
    for faktor, name in ((1.25, "1,25"), (0.8, "0,8"), (2.0, "2")):
        q = runde(faktor * k.qstern)
        if q in genannt:
            continue
        genannt.add(q)
        rundung = (f", auf ganze Teile gerundet: hier das {zahl(q / k.qstern, 2)}-Fache"
                   if faktor_weicht_ab(q, k.qstern, faktor) else "")
        teile.append(_abweichung_satz(f"Q = {q} ({name} mal Q*{rundung})", *vergleich_bei(a, q)))
    if x.q not in genannt:
        teile.append(_abweichung_satz(f"Die gewählte Losgröße Q = {x.q}", *vergleich_bei(a, x.q)))
    teile.append(bedingung(x))
    return kind, " ".join(teile)


def abweichungstabelle(a: Analyse) -> list[dict]:
    """Zeilen für die Tabelle „daneben liegen“: 0,8, 1, 1,25, 2 mal Q* und die gewählte Losgröße."""
    k = a.kurve
    rows = []
    for name, q, faktor in [("0,8 mal Q*", runde(0.8 * k.qstern), 0.8), ("Q*", k.qstern, None),
                            ("1,25 mal Q*", runde(1.25 * k.qstern), 1.25), ("2 mal Q*", runde(2 * k.qstern), 2.0),
                            ("gewählt", a.settings.q, None)]:
        if faktor is not None and faktor_weicht_ab(q, k.qstern, faktor):
            name = f"{name} (gerundet: {zahl(q / k.qstern, 2)})"
        status, ratio = vergleich_bei(a, q)
        w = k.wert(q) if status == "ok" else None
        rows.append({"Losgröße": name, "Q": q, "Auslastung": float(M.auslastung(q, a.lam, a.settings.s)) * 100,
                     "Durchlaufzeit": zahl(w, 1) if w is not None else ("überlastet" if status == "ueberlastet" else "nicht gerechnet"),
                     "gegen Q*": f"+{prozent(ratio)}" if ratio is not None else "–"})
    return rows


# --- Experiment 2: Welche Ankunftsannahme steckt in der Formel? ------------------------------------------------------------

@dataclass(frozen=True)
class Ankunft:
    settings: Settings
    teile: D.Kurve                 # exakt, gesammelte Teile
    lose: D.Kurve                  # exakt, Auftragslose
    q: np.ndarray                  # Losgrößen der Zelle
    kingman: np.ndarray
    verwechselt: np.ndarray
    q_kingman: int
    q_verwechselt: int


@lru_cache(maxsize=None)
def _ankunft(rho: int, s: int, setup: str, hand: str):
    lam = M.lam_from_pct(rho)
    teile = D.kurve(rho, s, setup, "teile", hand)
    lose = D.kurve(rho, s, setup, "lose", hand)
    kingman = M.kingman_w(teile.q, lam, s, C.P_MIN, setup, hand)
    verwechselt = M.verwechselt_w(teile.q, lam, s, C.P_MIN, setup, hand)
    return teile, lose, kingman, verwechselt


def ankunft(x: Settings) -> Ankunft:
    teile, lose, kingman, verwechselt = _ankunft(x.rho, x.s, x.setup, x.hand)
    return Ankunft(x, teile, lose, teile.q, kingman, verwechselt, M.bestes_q(teile.q, kingman), M.bestes_q(teile.q, verwechselt))


def kosten_der_wahl(kurve: D.Kurve, q: int) -> float:
    """Durchlaufzeit bei der Losgröße q in dieser Welt, geteilt durch die kleinste dort."""
    return kurve.wert(q) / kurve.wstern


def verdict_ankuenfte(i: Ankunft) -> tuple[str, str]:
    x = i.settings
    t, lo = i.teile, i.lose
    if x.world == "teile":
        unit = einheit("teile", x.hand)
        qv = i.q_verwechselt
        pred = float(i.verwechselt[t.qstern - int(i.q[0])])
        ratio_v = kosten_der_wahl(t, qv)
        ratio_other = kosten_der_wahl(t, lo.qstern)
        satz = [f"**Gesammelte Teile:** exakt Q* = {t.qstern} mit {zahl(t.wstern)} {unit}.",
                f"Die Formel für Poisson-Lose (ca² = 1) sagt dort eine Durchlaufzeit von {zahl(pred)} min voraus "
                f"(+{zahl((pred / t.wstern - 1) * 100, 0)} %)"]
        if qv == t.qstern:
            satz.append("und wählt dieselbe Losgröße.")
        else:
            satz.append(f"und wählt Q = {qv}; dort sind es tatsächlich {zahl(t.wert(qv))} min (+{zahl((ratio_v - 1) * 100, 0)} % gegenüber Q*).")
        if lo.qstern == t.qstern:
            satz.append("Auch für ganze Auftragslose als Poisson-Strom wäre dieselbe Losgröße die beste.")
        else:
            satz.append(f"Wählt man das Q der Auftragslose (Q = {lo.qstern}), braucht ein Teil hier {prozent(ratio_other, 0)} länger. "
                        f"Kommen dagegen wirklich ganze Auftragslose als Poisson-Strom, ist Q = {lo.qstern} am besten, und Q = {t.qstern} "
                        f"braucht dort {prozent(kosten_der_wahl(lo, t.qstern), 0)} länger ({einheit('lose', x.hand)}).")
        worst = max(ratio_v, ratio_other)
    else:
        unit = einheit("lose", x.hand)
        qk = i.q_kingman
        ratio_k = kosten_der_wahl(lo, qk)
        satz = [f"**Auftragslose:** exakt Q* = {lo.qstern} mit {zahl(lo.wstern)} {unit}."]
        if qk == lo.qstern:
            satz.append(f"Die Rechnung für gesammelte Teile (Kingman, ca² = 1/Q) wählt dieselbe Losgröße.")
        else:
            satz.append(f"Die Rechnung für gesammelte Teile (Kingman, ca² = 1/Q) wählt Q = {qk}; die Auftragslose brauchen damit "
                        f"{zahl(lo.wert(qk))} min (+{zahl((ratio_k - 1) * 100, 0)} % gegenüber Q* = {lo.qstern}).")
        if lo.qstern != t.qstern:
            satz.append(f"Umgekehrt braucht bei gesammelten Teilen ein Teil mit dem Q der Auftragslose "
                        f"{prozent(kosten_der_wahl(t, lo.qstern), 0)} länger.")
        worst = ratio_k
    satz.append("Welche Annahme gilt, entscheidet die Herkunft der Lose, nicht die Rechnung.")
    art = "mit fester Rüstzeit" if x.setup == "fest" else "mit streuender (exponentieller) Rüstzeit"
    satz.append(f"Gerechnet {art}, Weitergabe: {C.HANDOVER_LABELS[x.hand]}, eine Station, ein Produkt, Reihenfolge FIFO.")
    return ("warning" if worst >= 1.10 else "info"), " ".join(satz)


def tabelle_ankunft(i: Ankunft, q: int) -> list[dict]:
    """Zur gewählten Losgröße: exakt und beide Näherungen, mit Abweichung vom exakten Wert der gesammelten Teile."""
    x = i.settings
    exact = i.teile.wert(q) if status_von(q, x.rho, x.s) == "ok" else None
    exact_lose = i.lose.wert(q) if status_von(q, x.rho, x.s) == "ok" else None
    kingman = float(M.kingman_w(q, M.lam_from_pct(x.rho), x.s, C.P_MIN, x.setup, x.hand))
    wrong = float(M.verwechselt_w(q, M.lam_from_pct(x.rho), x.s, C.P_MIN, x.setup, x.hand))

    def cell(v):
        return zahl(v) if v is not None and math.isfinite(v) else "–"

    def dev(v):
        return f"{(v / exact - 1) * 100:+.1f} %".replace(".", ",") if exact and math.isfinite(v) else "–"

    spalte = "gegen exakt (gesammelte Teile)"
    return [
        {"Rechnung": "exakt, gesammelte Teile", "Durchlaufzeit (min)": cell(exact), spalte: "–"},
        {"Rechnung": "Kingman, ca² = 1/Q (gesammelte Teile)", "Durchlaufzeit (min)": cell(kingman), spalte: dev(kingman)},
        {"Rechnung": "verwechselt: ca² = 1 (mit Losbildung)", "Durchlaufzeit (min)": cell(wrong), spalte: dev(wrong)},
        {"Rechnung": "exakt, Auftragslose (je Los, andere Zähleinheit)", "Durchlaufzeit (min)": cell(exact_lose), spalte: "–"},
    ]


# --- Experiment 3: Karte ----------------------------------------------------------------------------------------------------

@lru_cache(maxsize=None)
def karte(setup: str = "fest") -> list[dict]:
    """25 Zellen für gesammelte Teile und Weitergabe des ganzen Loses."""
    rows = []
    for rho in C.RHO_PCT:
        for s in C.S_VALUES:
            lam = M.lam_from_pct(rho)
            k = D.kurve(rho, s, setup)
            kg = M.kingman_w(k.q, lam, s, C.P_MIN, setup)
            qk = M.bestes_q(k.q, kg)
            q125 = runde(1.25 * k.qstern)
            w125 = k.wert(q125)                       # Q ganzzahlig: der Faktor kann deutlich über 1,25 liegen
            g = float(M.grenze(rho, s))
            rows.append({"rho": rho, "s": s, "q_min": g, "q_stern": k.qstern, "ratio": k.qstern / g,
                         "last": float(M.auslastung(k.qstern, lam, s)), "w": k.wstern,
                         "mehr": (w125 / k.wstern - 1.0) * 100.0 if q125 != k.qstern else 0.0,
                         "q_kingman": qk, "q125": q125,
                         "kingman_fehler": (float(kg[k.qstern - int(k.q[0])]) / k.wstern - 1.0) * 100.0})
    return rows


def verdict_karte(rows: list[dict], setup: str = "fest") -> tuple[str, str]:
    big = [r for r in rows if r["q_min"] >= 10]
    lo = min(r["ratio"] for r in big)
    hi = max(r["ratio"] for r in big)
    same = sum(r["q_kingman"] == r["q_stern"] for r in rows)
    err_lo = min(r["kingman_fehler"] for r in rows)
    err_hi = max(r["kingman_fehler"] for r in rows)
    art = "feste Rüstzeit" if setup == "fest" else "streuende, exponentielle Rüstzeit"
    text = (f"In diesem Raster ({art}) liegt Q* in den {len(big)} Zellen mit Q_min ≥ 10 bei dem {zahl(lo, 2)}- bis "
            f"{zahl(hi, 2)}-Fachen von Q_min. Kingman findet in {same} von {len(rows)} Zellen dasselbe Q*")
    if same < len(rows):
        text += f" (sonst höchstens {max(abs(r['q_kingman'] - r['q_stern']) for r in rows)} Teile daneben)"
    if err_lo >= -0.05:
        text += f"; die Durchlaufzeit bei Q* überschätzt er um {zahl(max(err_lo, 0.0))} bis {zahl(err_hi)} %."
    else:
        text += f"; die Durchlaufzeit bei Q* weicht um {zahl(err_lo)} bis {zahl(err_hi)} % ab."
    if same == len(rows):
        text += " Für die Wahl von Q reicht die Näherung in diesem Raster."
    return ("success" if same == len(rows) else "info"), text


# --- Experiment 4: EOQ ------------------------------------------------------------------------------------------------------------

def verdict_eoq(rho: int, s: int, gamma: int, kdef: int) -> tuple[str, str]:
    e = K.eoq_analyse(rho, s, gamma, kdef)
    other = K.eoq_analyse(rho, s, gamma, 3 - kdef)
    if not e.ausfuehrbar:
        return "error", (f"**EOQ = {e.q_eoq}** liegt nicht über der Grenze Q_min = {q_min_text(rho, s)}: **nicht ausführbar** "
                         f"(die Auslastung wäre {zahl(e.last_eoq * 100, 0)} %).")
    if not e.gerechnet:
        return "info", (f"**EOQ = {e.q_eoq}** liegt knapp über der Grenze (Auslastung {zahl(e.last_eoq * 100, 2)} %); "
                        "dort wird kein exakter Wert gerechnet.")
    kind = "success" if e.kosten_verhaeltnis < 1.01 else ("info" if e.kosten_verhaeltnis < 1.10 else "warning")
    text = (f"**EOQ = {e.q_eoq}** (Definition {kdef}): Kosten {prozent(e.kosten_verhaeltnis)} über dem Minimum (Q = {e.q_kosten}), "
            f"Durchlaufzeit {prozent(e.durchlauf_verhaeltnis, 1 if e.durchlauf_verhaeltnis < 1.10 else 0)} über der kleinsten (Q = {e.q_durchlauf}). "
            f"In Definition {other.definition} wären es {prozent(other.kosten_verhaeltnis)} Kosten (kostenoptimal Q = {other.q_kosten}).")
    return kind, text


def verdict_zaehlung(kdef: int) -> tuple[str, str]:
    z = K.zaehlung(kdef)
    return "info", (f"Im Raster aus {z['zellen']} Zellen (ρ_p 0,5 bis 0,9, s 2 bis 20 min, γ 3 bis 1.000) ist die EOQ-Menge in "
                    f"{z['nicht_ausfuehrbar']} Zellen nicht ausführbar. Nach Definition {kdef} liegt das Kostenoptimum bei γ ≤ 30 in "
                    f"{z['klein_ueber']} von {z['klein_zellen']} Zellen über, bei γ ≥ 300 in {z['gross_unter']} von {z['gross_zellen']} "
                    f"unter der EOQ-Menge. Mehrkosten der ausführbaren EOQ-Menge: im Median {prozent(z['kosten_median'])}, "
                    f"in {z['kosten_ueber_5']} von {z['gerechnet']} Zellen über 5 %.")


# --- Experiment 5: mehrere Varianten ---------------------------------------------------------------------------------------------

def varianten_zeile(n: int) -> dict:
    d = D.varianten_daten()
    v = d["n"][str(n)]
    qs = d["q"]
    i = int(np.argmin(v["mittel"]))
    q = qs[i]
    lam = M.lam_from_pct(C.VAR_RHO)
    bildung = n * (q - 1) / (2.0 * lam)
    nachbar = [j for j in (i - 1, i + 1) if 0 <= j < len(qs)]
    j = min(nachbar, key=lambda j: v["mittel"][j])
    return {"n": n, "q": q, "w": v["mittel"][i], "bildung": bildung, "nachbar_q": qs[j],
            "nachbar_abstand": v["abstand_zum_besten"][j], "nachbar_se": v["abstand_standardfehler"][j], "am_rand": i in (0, len(qs) - 1)}


def varianten_markierung(x: Settings) -> int | None:
    """Losgröße für die Linie „gewählt“ im Varianten-Diagramm: nur wenn die Seitenleiste in der simulierten Zelle steht."""
    return x.q if (x.rho, x.s) == (C.VAR_RHO, C.VAR_S) else None


def verdict_varianten(n: int) -> tuple[str, str]:
    one = varianten_zeile(1)
    d = D.varianten_daten()
    laeufe = f"Simulation, {d['laeufe']} Läufe zu {zahl(d['teile_je_lauf'] / 1e6, 0)} Mio. Teilen"
    if n == 1:
        return "info", (f"Mit einem Produkt ist im Raster Q = {one['q']} am schnellsten ({zahl(one['w'], 0)} min je Teil; {laeufe}). "
                        "Wählen Sie mehr Varianten N oben in diesem Abschnitt.")
    v = varianten_zeile(n)
    faktor = v["w"] / one["w"]
    text = (f"Mit **N = {n} Varianten** ist im Raster Q = {v['q']} am schnellsten ({zahl(v['w'], 0)} min je Teil), mit einem Produkt "
            f"Q = {one['q']} ({zahl(one['w'], 0)} min): das {zahl(faktor)}-Fache")
    text += f", nicht das {n}-Fache." if faktor < n else "."
    text += (f" Davon wartet ein Teil im Mittel {zahl(v['bildung'], 0)} der {zahl(v['w'], 0)} min auf die Losbildung. "
             f"Die nächste Rasterstufe Q = {v['nachbar_q']} liegt {zahl(v['nachbar_abstand'])} min höher "
             f"(Standardfehler des Abstands {zahl(v['nachbar_se'])} min).")
    if v["am_rand"]:
        text += " Das Minimum liegt am Rand des Rasters; ob eine andere Losgröße noch besser wäre, zeigt diese Rechnung nicht."
    text += f" Gilt für gleiche Produkte, Rüsten vor jedem Los, ρ_p = 0,8 und s = 10 min ({laeufe})."
    return "info", text


def kapazitaetstabelle(rho: int, s: int, gamma: int) -> list[dict]:
    rows = []
    for n in C.CAPACITY_N:
        q, u = K.kapazitaet(n, rho, s, gamma)
        rows.append({"Varianten N": n, "EOQ-Menge je Produkt": q, "Auslastung": float(u) * 100,
                     "Urteil": "überlastet" if u >= 1 else "ausführbar"})
    return rows


def verdict_kapazitaet(rho: int, s: int, gamma: int) -> tuple[str, str]:
    over = [n for n in C.CAPACITY_N if K.kapazitaet(n, rho, s, gamma)[1] >= 1]
    pre = f"Fertigt jedes Produkt in seiner eigenen EOQ-Menge (ρ_p = {zahl(rho / 100)}, s = {s} min, γ = {gamma})"
    if not over:
        return "success", f"{pre}, bleibt die Station bis N = {C.CAPACITY_N[-1]} ausführbar (nur Kapazität gerechnet)."
    if over[0] == C.CAPACITY_N[0]:
        return "error", f"{pre}, ist die Station schon mit einem Produkt überlastet."
    return "warning", f"{pre}, ist die Station ab N = {over[0]} überlastet (geprüft: N = {', '.join(str(n) for n in C.CAPACITY_N)})."
