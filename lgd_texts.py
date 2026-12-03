"""Feste Texte der App: Einleitung, Erklärtabellen der Verfahren, Grenzen der Annahmen, mathematische Formulierung."""

EINLEITUNG = """
Eine Station einer kleinen Fertigungslinie, zum Beispiel eine Presse, wird **vor jedem Fertigungslos umgerüstet**. Kleine Lose
verbrauchen Kapazität mit Rüsten, große Lose lassen jedes Teil lange auf sein Los und dessen Bearbeitung warten: Gesucht ist die
**Losgröße Q**, bei der die **Durchlaufzeit** am kürzesten ist. Es geht um das **Fertigungslos mit Rüstzeit**, nicht um die
Bestellmenge beim Lieferanten (EOQ der Beschaffung, Wagner-Whitin); die EOQ-Menge dient hier nur als Vergleich. **Anwendungsbeispiel,
keine Beratung; alle Zahlen sind erfunden.** Weiter unten: **🔧 Wie wir das erreichen – vollständiger Methodenvergleich**,
**🚧 Wo die Annahmen enden** und **📐 Mathematische Formulierung**.
"""

ANNAHME_ZEILE = ("Gerechnet wird genau eine Station; angenommen ist ein Poisson-Strom von Teilen von der Station davor (umschaltbar auf "
                 "ganze Lose als Poisson-Strom). Bearbeitungszeit p = 1 min je Teil. Die übrigen Stationen der Fertigungslinie sind nur Kulisse.")

GLEICHMAESSIG = ("Gegenfall ohne Zufall (Handrechnung, kein eigener Rechenweg in der App): Kämen die Teile genau alle 2 Minuten "
                 "(λ = 0,5, s = 10 min, p = 1 min), wartete kein Los vor der Station, und die Durchlaufzeit stiege ab Q = 10 streng "
                 "mit Q (W = 2Q + 9 min). Auch bei Q = Q_min = 10 wäre die Station dann noch stabil. Die U-Form entsteht erst aus der Streuung.")

KARTE_MEHR = ("„1,25 mal Q*“ ist auf ganze Teile gerundet. Weicht die Losgröße dadurch um mehr als 2 % von 1,25 · Q* ab, steht der "
              "tatsächliche Faktor in der Zelle; bei Q* = 1 ist die gerundete Losgröße Q* selbst.")

METHODEN = {
    "kingman": """
| Kingman | |
|---|---|
| Nimmt an | gesammelte Teile; Abstände der Losankünfte mit quadriertem Variationskoeffizienten ca² = 1/Q; Streuung der Losbelegung cs² |
| Liefert | Näherung der Durchlaufzeit je Teil: Losbildung, Wartezeit vor der Station, Belegung |
| Liegt daneben, wenn | die Wartezeit-Näherung selbst ungenau ist; im Raster dieser Demo liegt sie bei Q* nie unter dem exakten Wert |

Kingmans Formel selbst und ihre Güte zeigt die Nachbar-Demo [mg1-kingman-demo](https://github.com/sebastian-hanisch/mg1-kingman-demo);
hier ist sie nur Werkzeug.
""",
    "pk": """
| Pollaczek-Khinchine | |
|---|---|
| Nimmt an | die Lose selbst kommen als Poisson-Strom an (ca² = 1), Bearbeitung mit beliebiger Verteilung |
| Liefert | für Auftragslose den exakten Mittelwert der Durchlaufzeit je Los |
| Liegt daneben, wenn | man sie auf gesammelte Teile anwendet: deren Losabstände streuen bei Q > 1 weniger (ca² = 1/Q; die „verwechselte Formel“) |
""",
    "geschlossen": """
| Geschlossene Formeln für Q* | |
|---|---|
| Nimmt an | Auftragslose und feste Rüstzeit (zweite Zeile: auch die Bearbeitung des Loses exponentiell, M/M/1) |
| Liefert | das reelle Minimum Q* ohne Suche; die beste ganze Losgröße liegt daneben |
| Liegt daneben, wenn | die Teile gesammelt werden (in den 12 Zellen mit Q_min ≥ 10 liegt das Minimum dann näher an der Grenze) oder die Rüstzeit streut |
""",
    "simulation": """
| Simulation | |
|---|---|
| Nimmt an | dasselbe Modell wie die exakte Rechnung, mit Zufallszahlen aus einem Zufalls-Seed |
| Liefert | Mittelwerte mit Zufallsschwankung (Mittel und Standardfehler über mehrere Läufe) |
| Liegt daneben, wenn | die Auslastung hoch ist (in den Messungen dieser Demo 98,6 %, bei Auftragslosen 89,9 %): dann streuen die Läufe stark, und ein Satz von Läufen kann um mehrere Prozent in beide Richtungen danebenliegen |
""",
    "exakt": """
| Exakt (Markow-Kette, vorgerechnet) | |
|---|---|
| Nimmt an | gesammelte Teile; nach jedem Losstart zählt die Kette die zurückbleibenden Teile |
| Liefert | den exakten Mittelwert (bis auf Rechengenauigkeit); gezeigt bis Auslastung 99,9 % |
| Liegt daneben, wenn | die Annahmen des Modells nicht gelten, nicht durch die Rechnung |

Die Werte stehen vorgerechnet in `data/lgd_exakt.json` (Werkzeug `tools/lgd_make_exakt.py`). Bei Auftragslosen ist die
Pollaczek-Khinchine-Formel selbst exakt und wird live gerechnet.
""",
}

GRENZEN = """
- **Eine Station.** Mehrere Stationen, begrenzte Puffer und Steuerung über Karten sind nicht Teil dieser Rechnung.
- **Rüsten vor jedem Los**, auch wenn dasselbe Produkt folgt. Rüsten nur beim Produktwechsel, reihenfolgeabhängige Rüstzeiten oder eine abgestimmte
  Losreihenfolge (ELSP) ändern die Rechnung; hier gibt es nur den Kapazitätstest für mehrere Varianten.
- **Bearbeitungszeit je Teil fest** (p = 1 min), Rüstzeit fest oder exponentiell. Andere Streuungen sind nicht gerechnet.
- **Teile als Poisson-Strom** (oder ganze Lose als Poisson-Strom). Getaktete oder korrelierte Ankünfte sind nicht gerechnet, nur der
  Grenzfall ohne Streuung als Handrechnung.
- **Keine Ausfälle, FIFO, unbegrenzter Platz** vor der Station; Weitergabe des Loses oder einzelner Teile, keine anderen Transferlose.
- **Parameter bekannt.** Wie gut λ, s und p in einem Betrieb bekannt sind und was ein Schätzfehler an Q* kostet, ist nicht gerechnet.
- **Kosten** sind eine Annahme (nur für den EOQ-Vergleich); an echten Daten ist nichts geprüft.
- Nachbarn mit anderer Frage: [bestellschwelle-demo](https://github.com/sebastian-hanisch/bestellschwelle-demo) (Bestellmenge, EOQ),
  [spt-scheduling-demo](https://github.com/sebastian-hanisch/spt-scheduling-demo) (Familien-Rüstzeit in einer Reihenfolge),
  [puffer-entkopplung-demo](https://github.com/sebastianhanisch-net/puffer-entkopplung-demo) (Puffer zwischen zwei Stationen).
"""

LESEHILFE = r"""
**Gegeben:** eine Station, Teile als Poisson-Strom mit Rate $\lambda$, Bearbeitung $p$ je Teil, Rüstzeit $s$ je Los.
**Gesucht:** die Losgröße $Q$ mit der kleinsten mittleren Durchlaufzeit $W(Q)$.

| Symbol | Bedeutung |
|---|---|
| $\lambda$ | Teile je Minute |
| $p$, $s$ | Bearbeitungszeit je Teil (fest, hier 1 min), Rüstzeit je Los (fest oder exponentiell mit Mittel $s$) |
| $Q$ | Losgröße in Teilen |
| $\rho(Q)$, $\rho_p$ | Auslastung mit und ohne Rüsten |
| $Q_{\min}$ | Grenze: ausführbar sind nur $Q > Q_{\min}$ |
| $b = s + Qp$ | mittlere Belegung der Station durch ein Los |
| $a_i$ | Ankunftszeit des Teils $i$ |
| $R_k$, $F_k$, $S_k$ | Los $k$: vollzählig, fertig, Belegungsdauer |
| $W$ | mittlere Durchlaufzeit je Teil im stationären Zustand |
| $Y$, $A$ | Teile, die beim Start eines Loses zurückbleiben; Teile, die während einer Belegung ankommen |
| $c_a^2$, $c_s^2$ | quadrierte Variationskoeffizienten der Losabstände und der Losbelegung |
| $\gamma = c/h$ | Rüstkostensatz geteilt durch Lagerkostensatz (Teile) |
| $c$, $h$ | Rüstkostensatz je Minute, Lagerkostensatz je Teil und Minute |
| $S$, $T$ | Belegungsdauer eines Loses; Durchlaufzeit je Los bei Auftragslosen |
| $C_1$, $C_2$, $Q_{\text{EOQ}}$ | Kosten je Minute in Einheiten von $h$ (Definition 1 und 2), EOQ-Menge |
"""

MODELL_1 = r"""
**Modell (gesammelte Teile).** Los $k$ besteht aus den Teilen $(k-1)Q+1,\dots,kQ$ und ist vollzählig zu $R_k = a_{kQ}$. Die Station
bearbeitet in der Reihenfolge der Lose:

$$S_k = s_k + Qp, \qquad F_k = \max(R_k,\, F_{k-1}) + S_k$$

Das Los verlässt die Station als Ganzes; die Durchlaufzeit des Teils $i$ im Los $k$ ist $F_k - a_i$. Gibt die Station jedes Teil einzeln weiter,
verlässt das $j$-te Teil sie bei $F_k - S_k + s_k + jp$. Im Mittel spart das $(Q-1)p/2$.

$$\rho(Q) = \lambda\left(\frac{s}{Q} + p\right), \qquad \rho(Q) < 1 \iff Q > Q_{\min} = \frac{\lambda s}{1-\lambda p}$$

**Auftragslose:** ganze Lose zu je $Q$ Teilen kommen als Poisson-Strom mit Rate $\lambda/Q$; Bearbeitung und Rüsten wie oben, Durchlaufzeit ab Ankunft des Loses.
"""

MODELL_2 = r"""
**Exakt (gesammelte Teile).** Mit $Y_k$ = Teile, die beim Start des Loses $k$ zurückbleiben, und $A_k$ = Ankünfte während seiner Belegung:

$$Y_{k+1} = \max(Y_k + A_k - Q,\; 0), \qquad W = \frac{Q-1}{2\lambda} + \frac{\mathbb{E}[Y]}{\lambda} + \mathbb{E}[S]$$

**Näherung nach Kingman** und die Formel nach Pollaczek-Khinchine (Poisson-Lose, $c_a^2 = 1$):

$$W_{\text{Kingman}} = \frac{Q-1}{2\lambda} + \frac{\rho}{1-\rho}\cdot\frac{c_a^2 + c_s^2}{2}\cdot b + b, \qquad c_a^2 = \frac1Q,\quad c_s^2 = \begin{cases}0 & \text{fest}\\ s^2/b^2 & \text{exponentiell}\end{cases}$$

$$T_{\text{Auftragslose}} = \frac{\rho}{1-\rho}\cdot\frac{1 + c_s^2}{2}\cdot b + b$$

Die „verwechselte Formel“ ist $W_{\text{Kingman}}$ mit $c_a^2 = 1$ (Losbildung bleibt). Bei Weitergabe einzelner Teile wird überall $(Q-1)p/2$ abgezogen.

**Geschlossene Minima** (reelles $Q$, feste Rüstzeit, $p = 1$), Auftragslose mit fester beziehungsweise exponentieller Losbearbeitung:

$$Q^* = Q_{\min}\left(1 + \frac{1}{\sqrt{\lambda p\,(2-\lambda p)}}\right), \qquad Q^* = Q_{\min}\left(1 + \frac{1}{\sqrt{\lambda p}}\right)$$

**Kostenmodell für den EOQ-Vergleich (Annahme),** in Einheiten des Lagerkostensatzes $h$ je Minute:

$$C_1(Q) = \frac{\gamma s \lambda}{Q} + \lambda W(Q), \qquad C_2(Q) = C_1(Q) + \frac{Q-1}{2}, \qquad Q_{\text{EOQ}} = \sqrt{2\lambda\gamma s}$$
"""

MODELL_NACHSATZ = ("Nicht ausgeschrieben: die stationäre Verteilung von Y (numerisch gelöst, abgeschnittener Zustandsraum, Werkzeug `tools/lgd_exact.py`), "
                   "die Gegenrechnung über die Wurzeln (`lgd_model.exakt_wurzeln`) und die Simulation mehrerer Varianten (je Produkt eigene Lose, gemeinsame Station, FIFO nach Vollzähligkeit).")
