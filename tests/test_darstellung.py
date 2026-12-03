"""Darstellung: die überlastete Fläche ist sichtbar, das PDF behält „Q*“, gerundete Vielfache von Q* sind richtig beschriftet, die Linie
„gewählt“ im Varianten-Diagramm gehört zur simulierten Zelle und Meldungen nennen ihre Voraussetzungen."""

import pytest

import lgd_constants as C
import lgd_daten as D
import lgd_evaluation as ev
import lgd_model as M
import lgd_pdf_export as P
import lgd_visualization as V

ZELLEN = [(r, s) for r in C.RHO_PCT for s in C.S_VALUES]


def _rote_flaechen(fig):
    return [f for f in fig.layout.shapes if f.type == "rect"]


@pytest.mark.parametrize("rho, s", ZELLEN)
def test_rote_flaeche_ist_sichtbar_wo_es_ueberlast_gibt(rho, s):
    q_min = float(M.grenze(rho, s))
    for q in (D.kurve(rho, s).qstern, D.q_grenzen(rho, s)[1]):
        fig = V.build_durchlauf(ev.analyse(ev.Settings(rho=rho, s=s, q=q)), q_min)
        links, rechts = fig.layout.xaxis.range
        flaechen = _rote_flaechen(fig)
        assert links >= 0
        if q_min < 1:                                   # schon Q = 1 ist ausführbar: nichts zu hinterlegen
            assert not flaechen and not V.zeigt_ueberlast(q_min)
            continue
        assert len(flaechen) == 1 and flaechen[0].x1 == pytest.approx(q_min)
        anteil = (flaechen[0].x1 - flaechen[0].x0) / (rechts - links)
        assert anteil >= 0.02, (rho, s, q, anteil)


def test_rote_flaeche_im_grundfall_hat_ein_zehntel_der_breite():
    fig = V.build_durchlauf(ev.analyse(ev.Settings()), 40.0)
    links, rechts = fig.layout.xaxis.range
    flaeche = _rote_flaechen(fig)[0]
    assert (flaeche.x0, flaeche.x1) == (pytest.approx(links), 40.0)
    assert (flaeche.x1 - flaeche.x0) / (rechts - links) == pytest.approx(0.107, abs=0.005)


@pytest.mark.parametrize("gamma", [3, 100, 1000])
@pytest.mark.parametrize("rho, s", [(80, 10), (90, 20), (50, 1)])
def test_rote_flaeche_im_eoq_diagramm(rho, s, gamma):
    q_min = float(M.grenze(rho, s))
    fig = V.build_eoq(rho, s, gamma, 1)
    flaechen = _rote_flaechen(fig)
    assert len(flaechen) == 2                           # Kosten und Durchlaufzeit
    links, rechts = fig.layout.xaxis.range
    for f in flaechen:
        assert f.x0 == pytest.approx(links) and f.x1 == pytest.approx(q_min)
        assert (f.x1 - f.x0) / (rechts - links) >= 0.02


def test_pdf_behaelt_den_stern():
    rows = dict(ev_row for ev_row in P.zeilen(ev.analyse(ev.Settings(q=43))))
    assert "Q* = 49" in rows["Kleinste Durchlaufzeit"]
    assert P.latin1(rows["Kleinste Durchlaufzeit"]).endswith("bei Q* = 49")


def test_gerundetes_vielfaches_wird_beschriftet():
    a = ev.analyse(ev.Settings(rho=30, s=2, q=2))
    assert a.kurve.qstern == 2
    text = ev.verdict_minimum(a)[1]
    assert "Q = 3 (1,25 mal Q*, auf ganze Teile gerundet: hier das 1,50-Fache)" in text and "ein Produkt" in text
    assert ev.abweichungstabelle(a)[2]["Losgröße"] == "1,25 mal Q* (gerundet: 1,50)"
    grund = ev.analyse(ev.Settings())
    assert "gerundet" not in ev.verdict_minimum(grund)[1]
    assert [r["Losgröße"] for r in ev.abweichungstabelle(grund)] == ["0,8 mal Q*", "Q*", "1,25 mal Q*", "2 mal Q*", "gewählt"]


@pytest.mark.parametrize("setup", C.SETUPS)
def test_karte_nennt_den_tatsaechlichen_faktor(setup):
    rows = ev.karte(setup)
    texte = [t for zeile in V.build_karte(rows, "mehr").data[0].text for t in zeile]
    assert len(texte) == len(rows)
    for r, text in zip(rows, texte):
        faktor = r["q125"] / r["q_stern"]
        assert r["q125"] == ev.runde(1.25 * r["q_stern"])
        if abs(faktor / 1.25 - 1) > 0.02:
            assert f"({faktor:.2f} × Q*)".replace(".", ",") in text, (r, text)
        else:
            assert "× Q*" not in text
    zelle = next(t for r, t in zip(rows, texte) if (r["rho"], r["s"]) == (30, 2))
    assert zelle.endswith("<br>(1,50 × Q*)")
    assert max(r["q125"] / r["q_stern"] for r in rows) == 1.5
    assert "verglichen Q = 3" in V.build_karte(rows, "mehr").data[0].customdata[0][1]


def test_linie_gewaehlt_nur_in_der_simulierten_zelle():
    assert ev.varianten_markierung(ev.Settings(q=49)) == 49
    assert ev.varianten_markierung(ev.Settings(rho=70, q=49)) is None
    assert ev.varianten_markierung(ev.Settings(s=5, q=49)) is None
    assert len(V.build_varianten(1, 49).layout.shapes) == 1
    assert not V.build_varianten(1, None).layout.shapes


def test_hinweis_nur_bei_mehreren_varianten():
    assert ev.hinweis_varianten(ev.Settings()) is None
    text = ev.hinweis_varianten(ev.Settings(nvar=16))
    assert "N = 16 Varianten" in text and "einem Produkt" in text


@pytest.mark.parametrize("world", C.WORLDS)
@pytest.mark.parametrize("setup, art", [("fest", "mit fester Rüstzeit"), ("exponentiell", "mit streuender (exponentieller) Rüstzeit")])
@pytest.mark.parametrize("hand", C.HANDOVERS)
def test_ankunftsmeldung_nennt_ruestzeit_und_weitergabe(world, setup, art, hand):
    text = ev.verdict_ankuenfte(ev.ankunft(ev.Settings(world=world, setup=setup, hand=hand)))[1]
    assert f"Gerechnet {art}, Weitergabe: {C.HANDOVER_LABELS[hand]}, eine Station, ein Produkt, Reihenfolge FIFO." in text


def test_vergleichsspalte_nennt_den_bezug():
    i = ev.ankunft(ev.Settings(q=81, world="lose"))
    rows = ev.tabelle_ankunft(i, 81)
    assert all("gegen exakt (gesammelte Teile)" in r for r in rows)
