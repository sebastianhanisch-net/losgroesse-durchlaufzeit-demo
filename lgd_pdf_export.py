"""PDF-Bericht der gewählten Einstellung (fpdf2, Kernschrift Helvetica: nur Zeichen aus Latin-1)."""

from fpdf import FPDF

import lgd_constants as C
import lgd_cost as K
import lgd_evaluation as ev

ERSATZ = {"λ": "lambda", "ρ": "rho", "γ": "gamma", "≥": ">=", "≤": "<=", "–": "-", "—": "-", "„": '"', "“": '"', "”": '"', "€": "EUR",
          "…": "...", "→": "->"}


def latin1(text: str) -> str:
    for a, b in ERSATZ.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def zeilen(a: ev.Analyse) -> list[tuple[str, str]]:
    x = a.settings
    unit = ev.einheit(x.world, x.hand)
    rows = [("Auslastung ohne Rüsten", ev.zahl(x.rho / 100)), ("Rüstzeit", f"{x.s} min ({C.SETUP_LABELS[x.setup]})"),
            ("Losankünfte", C.WORLD_LABELS[x.world]), ("Weitergabe", C.HANDOVER_LABELS[x.hand]), ("Losgröße Q", str(x.q)),
            ("Auslastung bei Q", f"{ev.zahl(a.last * 100)} %"), ("Grenze Q_min", ev.q_min_text(x.rho, x.s))]
    if a.w is None:
        rows.append(("Durchlaufzeit bei Q", "überlastet" if a.status == "ueberlastet" else "nicht gerechnet"))
    else:
        rows += [("Durchlaufzeit bei Q", f"{ev.zahl(a.w)} {unit}"), ("Bestand an der Station", f"{ev.zahl(a.bestand)} Teile"),
                 ("Abstand zum Minimum", f"+{ev.prozent(a.mehr)}")]
    rows.append(("Kleinste Durchlaufzeit", f"{ev.zahl(a.kurve.wstern)} {unit} bei Q* = {a.kurve.qstern}"))
    e = K.eoq_analyse(x.rho, x.s, x.gamma, x.kdef)
    if e.gerechnet:
        rows.append((f"EOQ (gamma = {x.gamma}, Definition {x.kdef})",
                     f"{e.q_eoq}: Kosten +{ev.prozent(e.kosten_verhaeltnis)} über dem Minimum bei Q = {e.q_kosten}"))
    else:
        rows.append((f"EOQ (gamma = {x.gamma})", f"{e.q_eoq}: {'nicht ausführbar' if not e.ausfuehrbar else 'nicht gerechnet'}"))
    return rows


def build_pdf(a: ev.Analyse) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("helvetica", "B", 14)
    pdf.multi_cell(0, 8, latin1("Losgröße und Durchlaufzeit: Fertigungslose mit Rüstzeit"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "", 10)
    pdf.multi_cell(0, 6, latin1("Anwendungsbeispiel, keine Beratung; alle Zahlen sind erfunden. Eine Station, ein Produkt, p = 1 min je Teil, FIFO. "
                                "EOQ-Vergleich: gesammelte Teile, feste Rüstzeit, ganzes Los; das Kostenmodell ist eine Annahme."),
                   new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    for label, value in zeilen(a):
        pdf.set_font("helvetica", "B", 10)
        pdf.cell(60, 6, latin1(label))
        pdf.set_font("helvetica", "", 10)
        pdf.multi_cell(0, 6, latin1(value), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
