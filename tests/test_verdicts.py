"""Verdikte: je Preset die erwarteten Aussagen und die Zweige (überlastet, nicht gerechnet, kein U, EOQ nicht ausführbar), danach ein
Durchlauf über alle Zellen, damit keine Meldung einen leeren oder unendlichen Wert zeigt."""

import re

import pytest

import lgd_constants as C
import lgd_cost as K
import lgd_daten as D
import lgd_evaluation as ev


def settings(name: str) -> ev.Settings:
    return ev.Settings(**C.PRESETS[name])


def texte(name: str) -> dict:
    x = settings(name)
    a = ev.analyse(x)
    return {"x": x, "a": a, "status": ev.verdict_status(a), "min": ev.verdict_minimum(a), "ankunft": ev.verdict_ankuenfte(ev.ankunft(x)),
            "eoq": ev.verdict_eoq(x.rho, x.s, x.gamma, x.kdef), "kap": ev.verdict_kapazitaet(x.rho, x.s, x.gamma),
            "var": ev.verdict_varianten(x.nvar)}


GRUND = "Grundfall: 80 % ohne Rüsten, Rüstzeit 10 min"


def test_grundfall():
    t = texte(GRUND)
    assert t["status"] is None
    kind, text = t["min"]
    assert kind == "success"
    for teil in ("Bis Q_min = 40 ist die Station überlastet", "**Q = 49**", "101,1 min je Teil", "Auslastung 96,3 %", "Bestand 80,9 Teile",
                 "Q = 61 (1,25 mal Q*) braucht 11,6 % länger", "Q = 39 (0,8 mal Q*) ist nicht ausführbar",
                 "Q = 98 (2 mal Q*) braucht 67,6 % länger", "bei fester Rüstzeit"):
        assert teil in text, teil
    assert "gewählte" not in text
    kind, text = t["ankunft"]
    assert kind == "warning"
    for teil in ("Q* = 49 mit 101,1 min", "862,6 min voraus (+753 %)", "wählt Q = 77", "136,4 min (+35 % gegenüber Q*)",
                 "Q der Auftragslose (Q = 81)", "41 % länger", "68 % länger"):
        assert teil in text, teil
    assert t["eoq"][0] == "error"
    assert "**EOQ = 40**" in t["eoq"][1] and "nicht ausführbar" in t["eoq"][1] and "100 %" in t["eoq"][1]
    assert "Kosten" not in t["eoq"][1]
    assert t["kap"][0] == "error"


@pytest.mark.parametrize("name, wert, mehr", [("Los zu klein", "Q = 43", "17,8 %"), ("Los zu groß", "Q = 200", "230,8 %"),
                                              ("Die verwechselte Formel", "Q = 77", "34,9 %")])
def test_gewaehlte_losgroesse_wird_genannt(name, wert, mehr):
    kind, text = texte(name)["min"]
    assert kind == "success"
    assert f"Die gewählte Losgröße {wert} braucht {mehr} länger" in text


def test_kurze_ruestzeit_meldet_kein_u():
    t = texte("Kurze Rüstzeit: Einzelstück gewinnt")
    kind, text = t["min"]
    assert kind == "info"
    assert "**Kein U:**" in text and "Einzelstück (Q = 1) ist am schnellsten (3,50 min" in text
    assert "schon Q = 1 ausführbar" in text and "Q_min = 0,43" in text
    assert "Q = 2 (2 mal Q*) braucht 45,0 % länger" in text
    assert t["ankunft"][0] == "info" and "wählt dieselbe Losgröße" in t["ankunft"][1] and "trotzdem" not in t["ankunft"][1]
    assert t["kap"][0] == "success"


def test_auftragslose():
    t = texte("Auftragslose statt gesammelter Teile")
    assert "**Q = 81**: 495,0 min je Los" in t["min"][1]
    assert "Auftragslose als Poisson-Strom" in t["min"][1]
    kind, text = t["ankunft"]
    assert kind == "warning"
    for teil in ("exakt Q* = 81", "wählt Q = 49", "832,6 min (+68 % gegenüber Q* = 81)", "41 % länger"):
        assert teil in text, teil


def test_streuende_ruestzeit():
    t = texte("Streuende Rüstzeit")
    assert "**Q = 54**: 117,3 min" in t["min"][1]
    assert "bei streuender (exponentieller) Rüstzeit" in t["min"][1]


def test_eoq_nicht_ausfuehrbar_nennt_keine_kostenzahl():
    kind, text = texte("EOQ nicht ausführbar")["eoq"]
    assert kind == "error"
    assert "**EOQ = 22**" in text and "116 %" in text and "nicht ausführbar" in text
    assert "Kosten" not in text and "Durchlaufzeit" not in text


def test_teures_ruesten_nennt_beide_definitionen():
    t = texte("Teures Rüsten: EOQ über dem Optimum")
    kind, text = t["eoq"]
    assert kind == "info"
    for teil in ("**EOQ = 69** (Definition 1)", "4,9 % über dem Minimum (Q = 54)", "23 % über der kleinsten (Q = 49)",
                 "Definition 2 wären es 9,5 % Kosten (kostenoptimal Q = 51)"):
        assert teil in text, teil
    assert t["kap"][0] == "warning" and "ab N = 4 überlastet" in t["kap"][1]


def test_sechzehn_varianten():
    kind, text = texte("16 Varianten")["var"]
    for teil in ("**N = 16 Varianten**", "Q = 43 am schnellsten (614 min", "das 6,1-Fache, nicht das 16-Fache", "420 der 614 min",
                 "Q = 45 liegt 3,8 min höher", "Standardfehler des Abstands 0,8 min"):
        assert teil in text, teil
    assert "am Rand des Rasters" not in text


def test_status_ueberlastet_und_nicht_gerechnet():
    kind, text = ev.verdict_status(ev.analyse(ev.Settings(q=40)))
    assert kind == "error" and "überlastet" in text and "100,0 %" in text and "Q_min = 40" in text
    # Q = 181 bei 90 % und s = 20: Auslastung 99,945 %, über der Rechengrenze
    x = ev.Settings(rho=90, s=20, q=181)
    a = ev.analyse(x)
    assert a.status == "nicht_gerechnet" and a.w is None
    kind, text = ev.verdict_status(a)
    assert kind == "info" and "99,94 %" in text and "99,9 %" in text
    assert ev.verdict_status(ev.analyse(ev.Settings(rho=90, s=20, q=182))) is None


def test_abweichungstabelle_zeigt_ueberlast_ohne_zahl():
    rows = ev.abweichungstabelle(ev.analyse(ev.Settings()))
    assert rows[0]["Q"] == 39 and rows[0]["Durchlaufzeit"] == "überlastet" and rows[0]["gegen Q*"] == "–"
    assert [r["Q"] for r in rows] == [39, 49, 61, 98, 49]


def test_karte_und_zaehlung():
    kind, text = ev.verdict_karte(ev.karte("fest"), "fest")
    assert kind == "success"
    assert "(feste Rüstzeit)" in text and "1,14- bis 1,44-Fachen" in text and "25 von 25" in text and "0,0 bis 6,1 %" in text
    assert text.endswith("Für die Wahl von Q reicht die Näherung in diesem Raster.")
    _, text = ev.verdict_karte(ev.karte("exponentiell"), "exponentiell")
    assert "(streuende, exponentielle Rüstzeit)" in text and "1,23- bis 1,60-Fachen" in text and "0,0 bis 7,9 %" in text
    _, text = ev.verdict_zaehlung(1)
    assert "45 Zellen nicht ausführbar" in text and "43 von 48" in text and "28 von 32" in text and "im Median 6,1 %" in text
    _, text = ev.verdict_zaehlung(2)
    assert "41 von 48" in text and "im Median 14,2 %" in text and "40 von 51" in text


def test_karte_meldet_abweichendes_kingman_q():
    rows = [dict(r) for r in ev.karte("fest")]
    rows[0]["q_kingman"] = rows[0]["q_stern"] + 2
    kind, text = ev.verdict_karte(rows, "fest")
    assert kind == "info" and "24 von 25" in text and "höchstens 2 Teile daneben" in text and "reicht die Näherung" not in text


FEHLERWERTE = re.compile(r"\b(nan|inf|None)\b|\+-|\(\+-")


@pytest.mark.parametrize("rho", C.RHO_PCT)
def test_jede_zelle_liefert_vollstaendige_meldungen(rho):
    for s in C.S_VALUES:
        lo, hi = D.q_grenzen(rho, s)
        for setup in C.SETUPS:
            for world in C.WORLDS:
                for hand in C.HANDOVERS:
                    qstern = D.kurve(rho, s, setup, world, hand).qstern
                    for q in sorted({1, lo, qstern, hi}):
                        x = ev.Settings(rho, s, q, setup, world, hand)
                        a = ev.analyse(x)
                        i = ev.ankunft(x)
                        meldungen = [ev.verdict_minimum(a), ev.verdict_ankuenfte(i), ev.verdict_status(a)]
                        for m in meldungen:
                            if m is not None:
                                assert m[0] in ("success", "info", "warning", "error")
                                assert not FEHLERWERTE.search(m[1]), (x, m[1])
                        assert len(ev.abweichungstabelle(a)) == 5 and len(ev.tabelle_ankunft(i, q)) == 4
        for gamma in C.GAMMAS:
            for kdef in C.COST_DEFS:
                kind, text = ev.verdict_eoq(rho, s, gamma, kdef)
                assert not FEHLERWERTE.search(text), text
                assert (kind == "error") == (not K.eoq_analyse(rho, s, gamma, kdef).ausfuehrbar)
            assert not FEHLERWERTE.search(ev.verdict_kapazitaet(rho, s, gamma)[1])


@pytest.mark.parametrize("n", C.VAR_N)
def test_varianten_meldung_je_anzahl(n):
    kind, text = ev.verdict_varianten(n)
    assert kind == "info" and not FEHLERWERTE.search(text)
    assert ("Wählen Sie mehr Varianten" in text) == (n == 1)
    if n > 1:
        assert f"nicht das {n}-Fache" in text
