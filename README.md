# Losgröße und Durchlaufzeit: Fertigungslose mit Rüstzeit – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-losgroesse-durchlaufzeit-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Eine Station einer kleinen Fertigungslinie, zum Beispiel eine Presse, wird **vor jedem Fertigungslos umgerüstet**. Gesucht ist die Losgröße Q mit der kleinsten mittleren **Durchlaufzeit**. Es geht um das **Fertigungslos mit Rüstzeit**, nicht um die Bestellmenge beim Lieferanten (EOQ der Beschaffung, Wagner-Whitin); die EOQ-Menge dient hier nur als Vergleich.

**Anwendungsbeispiel, keine Beratung; alle Zahlen sind erfunden, es gibt keine Betriebs- oder Kundenangaben.**

## Warum dieses Problem

Kostet jedes Los eine Rüstzeit, hängt die Auslastung der Station an der Losgröße: Kleine Lose verbrauchen Kapazität mit Rüsten, große Lose lassen jedes Teil lange auf sein Los und dessen Bearbeitung warten. Drei Fragen folgen daraus: Welche Losgröße ist am schnellsten, und was kostet es, daneben zu liegen? Welche Annahme über die Losankünfte steckt in der verwendeten Formel? Trifft die EOQ-Menge?

## Modell

Eine Station, Reihenfolge FIFO, unbegrenzter Platz davor. Teile kommen als Poisson-Strom mit Rate λ; die Bearbeitung eines Teils dauert fest p = 1 min, vor jedem Los wird die Rüstzeit s gebraucht (fest oder exponentiell mit Mittel s). Ausgewertet wird ρ_p = λp in {0,3; 0,5; 0,7; 0,8; 0,9} und s in {1; 2; 5; 10; 20} min, also 25 Zellen.

- **Auslastung** ρ(Q) = λ(s/Q + p). Stabil ist die Station nur für ρ(Q) < 1, also **Q > Q_min = λs/(1 − λp)** (die Grenze selbst ist nicht ausführbar).
- **Gesammelte Teile (Hauptmodell):** je Q aufeinanderfolgende Teile bilden ein Los. Die Durchlaufzeit eines Teils reicht von seiner Ankunft bis zum Verlassen der Station und enthält die Wartezeit auf die Losbildung, im Mittel (Q − 1)/(2λ).
- **Auftragslose (Umschalter):** ganze Lose zu je Q Teilen kommen als Poisson-Strom mit Rate λ/Q an. Bearbeitung und Rüsten bleiben gleich, nur die Annahme über die Ankünfte ist eine andere. Die Durchlaufzeit wird je Los ab dessen Ankunft gezählt, also in einer anderen Zähleinheit.
- **Weitergabe:** ganzes Los (Vorgabe) oder einzelne Teile; die zweite spart im Mittel (Q − 1)p/2 je Teil.

Das Modell mit seinen Formeln steht im Expander „📐 Mathematische Formulierung“ der App; was dort nicht ausgeschrieben ist, nennt der Satz am Ende des Expanders.

**Bedienung:** Station, Los und Ankünfte stehen mit den Voreinstellungen in der Seitenleiste, Kostenverhältnis γ und Kostendefinition beim EOQ-Vergleich, die Variantenzahl N beim Abschnitt zu mehreren Varianten. Die Kennzahlen oben und das PDF gelten für ein Produkt.

## Methodik

| Verfahren | Annahme | Rolle |
|---|---|---|
| Markow-Kette (`tools/lgd_exact.py`) | gesammelte Teile | exakte Werte, vorgerechnet in `data/lgd_exakt.json` (7830 Werte, 25 Zellen, beide Rüstzeit-Arten) |
| Wurzeln der erzeugenden Funktion (`lgd_model.exakt_wurzeln`) | gesammelte Teile | zweiter exakter Weg ohne Zustandsraum, auf Knopfdruck in der App |
| Pollaczek-Khinchine | Auftragslose | dort exakt, live gerechnet |
| Kingman mit ca² = 1/Q | gesammelte Teile | Näherung, live |
| Kingman-Formel mit ca² = 1 („verwechselte Formel“) | Poisson-Lose auf gesammelte Teile angewandt | Gegenfall |
| Geschlossene Minima | Auftragslose, feste Rüstzeit | reelles Q* ohne Suche |
| Simulation (`lgd_sim.py`) | wie die exakte Rechnung | Kontrolle in der App und mehrere Varianten |

Kingmans Formel und ihre Güte zeigt die Nachbar-Demo [mg1-kingman-demo](https://github.com/sebastian-hanisch/mg1-kingman-demo); hier ist sie nur Werkzeug. Die exakten Werte reichen bis zur Auslastung 99,9 %.

**Kostenmodell des EOQ-Vergleichs (Annahme):** Rüstkosten c·s je Los, Lagerkosten h je Teil und Minute, γ = c/h (Spanne 3 bis 1000, erfunden). Definition 1: Kosten je Minute in Einheiten von h = γsλ/Q + λW(Q), alle Teile an der Station werden bewertet. Definition 2 addiert (Q − 1)/2 für fertige Teile, die gleichmäßig abfließen. EOQ = √(2λγs), kaufmännisch gerundet.

## Befunde (gemessen, keine Behauptungen)

Die Messwerte der Tabelle stehen in `tools/MESSREIHE.txt` (erzeugt von `python tools/lgd_messreihe.py`). Nicht dort, aber in den Tests geprüft sind das Handbeispiel (in der Datei stehen davon Q* = 13 und W = 39,62 min), die Formel W = 2Q + 9 min, die Auslastung 89,9 % und die Zahl der Lose je Lauf. Wo nichts anderes steht: gesammelte Teile, feste Rüstzeit, Weitergabe des ganzen Loses, p = 1 min. Die Spalte „Test“ nennt den Test in `tests/test_claims.py`.

| Frage | Befund | Test |
|---|---|---|
| Hat die Durchlaufzeit über Q ein Minimum? | In 25 von 25 Zellen höchstens ein Richtungswechsel (erst fallend, dann steigend), gezählt über 3915 Losgrößen je Rüstzeit-Art (fest und exponentiell), von der ersten Losgröße mit ρ ≤ 99,9 % bis zur oberen Reglergrenze der Zelle; das Minimum liegt nie an der oberen Grenze. | `test_form_der_kurve` (exakt) |
| Gibt es immer eine U-Form? | Nein. Bei ρ_p = 0,3 und s = 1 min ist Q = 1 am besten (3,50 min; Q = 2: 5,07 min). Q = 1 ist nur bis zu einer sehr kurzen Rüstzeit am besten (Vergleich mit Q = 2 und 3): 1,439 min (ρ_p 0,3), 0,578 (0,5), 0,213 (0,7), 0,105 (0,8), 0,033 (0,9), 0,0097 min (0,95). | `test_schwellen_einzelstueck` (Band), `test_daneben_liegen` (exakt) |
| Ohne Zufall? | Kämen die Teile genau alle 2 Minuten (λ = 0,5, s = 10), stiege die Durchlaufzeit ab Q = 10 streng mit Q (W = 2Q + 9 min), und auch Q = Q_min wäre stabil. Die U-Form entsteht erst aus der Streuung. | `test_regelmaessige_teile_geben_2q_plus_9` (in `tests/test_algorithm.py`) |
| Wo liegt das Minimum? | In den 12 Zellen mit Q_min ≥ 10 bei dem 1,14- bis 1,44-Fachen von Q_min (Auslastung bei Q* 88,5 bis 98,8 %). Bei festem ρ_p steigt Q*/Q_min mit wachsendem s in keinem Schritt. Grundfall (ρ_p 0,8, s = 10, Q_min = 40): **Q* = 49 mit 101,1 min je Teil** (Auslastung 96,3 %, Bestand 80,9 Teile); Q = 43: 119,0 min; Q = 55: 105,4; Q = 61: 112,8; Q = 100: 172,7; Q = 200: 334,4 min. | `test_lage_des_minimums` (exakt) |
| Was kostet es, daneben zu liegen? | 15 Zellen mit Q* ≥ 10 (Losgrößen auf ganze Teile gerundet): 1,25·Q* braucht das 1,07- bis 1,14-Fache der kleinsten Durchlaufzeit, 2·Q* das 1,47- bis 1,76-Fache; 0,8·Q* überlastet die Station in 8 Zellen und braucht in den anderen 7 das 1,11- bis 2,85-Fache. | `test_daneben_liegen` (exakt) |
| Findet Kingman das richtige Q? | In 25 von 25 Zellen dasselbe Q* wie exakt (fest; ebenso bei exponentieller Rüstzeit). Den Wert selbst überschätzt er bei Q* um 0,0 bis 6,1 % (exponentiell 0,0 bis 7,9 %), bei 1,25·Q* um 0,0 bis 6,2 %, bei 2·Q* um 1,1 bis 5,7 %. | `test_kingman` (exakt) |
| Was passiert mit der verwechselten Formel? | Bei gesammelten Teilen mit ca² = 1 gerechnet: bei Q* um 0 bis 2421 % zu hoch (alle 25 Zellen; 0 % in der Zelle mit Q* = 1), in den 12 Zellen mit Q_min ≥ 10 um 211 bis 2421 % (Median 691 %), in diesen 12 Zellen bei 2·Q* um 66 bis 549 %. Die aus ihr gewählte Losgröße braucht in diesen 12 Zellen das 1,13- bis 1,52-Fache der kleinsten Durchlaufzeit. | `test_verwechselte_formel` (exakt) |
| Entscheidet die Ankunftsannahme? | Auftragslose, 12 Zellen: Q*/Q_min 2,00 bis 2,20 (gesammelte Teile 1,14 bis 1,44), Q* das 1,38- bis 1,79-Fache. Wählt man das Q der Auftragslose bei gesammelten Teilen, braucht ein Teil 15 bis 56 % länger als nötig; umgekehrt 18 bis 134 %. Außerhalb dieser 12 Zellen kann der Unterschied klein sein, z. B. 2,4 bis 3,1 % bei ρ_p 0,8 und s = 1 min. | `test_ankunftsannahme` (exakt) |
| Grundfall für Auftragslose | Q* = 81 mit 495,0 min je Los. Die verwechselte Formel sagt bei Q = 49 gesammelten Teilen 862,6 min voraus (exakt 101,1) und wählt Q = 77, dort sind es 136,4 min. Auftragslose bei Q = 49 brauchen das 1,68-Fache ihres Minimums. | `test_ankunftsannahme` (exakt) |
| Geschlossene Minima (Auftragslose) | Feste Bearbeitung Q* = Q_min(1 + 1/√(λp(2 − λp))), exponentielle Q* = Q_min(1 + 1/√(λp)); größte Abweichung zur ganzzahligen Aufzählung in 25 Zellen 0,45 bzw. 0,59 Teile. Mit exponentieller Bearbeitung ist Q*/Q_min in den 12 Zellen 2,04 bis 2,40. | `test_ankunftsannahme` (exakt) |
| Streuende Rüstzeit | Exponentiell statt fest (gleiches Mittel), 25 Zellen: W* +2,0 bis +31,3 % (Median 11,3 %), Q* um 0 bis 17 Teile größer. Beispiele: (0,5; 10) 13 → 16 und 39,62 → 49,50 min; (0,8; 10) 49 → 54 und 101,09 → 117,29 min; (0,7; 5) 16 → 17 und 37,21 → 42,67 min. | `test_streuende_ruestzeit_und_einzelne_teile` (exakt) |
| Weitergabe einzelner Teile | (0,5; 10): Q* 14 mit 33,56 min; (0,8; 10): 50 mit 76,84; (0,7; 5): 16 mit 29,71. Der Abzug ist überall (Q − 1)p/2. | `test_streuende_ruestzeit_und_einzelne_teile` (exakt) |
| Ist die EOQ-Menge ausführbar? | 96 Zellen (ρ_p 0,5 bis 0,9, s 2 bis 20, γ 3 bis 1000): in 45 nicht (Auslastung mindestens 1), in 51 ja. | `test_eoq_zaehlung` (exakt) |
| Was kostet sie, wenn sie ausführbar ist? | Definition 1: Kosten im Median das 1,061-Fache des Minimums (größtes 2,272; in 34 von 51 Zellen mehr als 5 % darüber), Durchlaufzeit im Median das 1,729-Fache der kleinsten (größtes 8,596). **Definition 2:** Kosten im Median 1,142 (größtes 1,990; 40 von 51 über 5 %). Wie viel die ausführbare EOQ-Menge kostet, hängt an der Kostendefinition (im Median +6,1 % gegen +14,2 %); „fast nichts“ ist es in diesem Raster im Median nach beiden Definitionen nicht. | `test_eoq_zaehlung` (exakt) |
| Liegt das Kostenoptimum über oder unter der EOQ? | Definition 1: bei γ ≤ 30 in 43 von 48 Zellen darüber, bei γ ≥ 300 in 28 von 32 darunter; Definition 2: 41 von 48 und 28 von 32. Je γ (über / unter / gleich, Definition 1): 3: 16/0/0; 10: 15/0/1; 30: 12/4/0; 100: 7/8/1; 300: 3/13/0; 1000: 1/15/0. „Das Optimum liegt über der EOQ“ gilt also nicht allgemein. | `test_eoq_zaehlung` (exakt) |
| EOQ im Grundfall | γ = 30: EOQ = 22, Auslastung 116 %. γ = 100: EOQ = 40 = Q_min, Auslastung 100 %. γ = 300: EOQ = 69, Kosten 4,9 % über dem Minimum (Q = 54), Durchlaufzeit 23 % über der kleinsten; Definition 2: 9,5 % (Q = 51). Bei s = 20 und γ = 300 ist die EOQ (98) fast optimal (0,1 % Mehrkosten; Definition 2: 0,9 %). | `test_eoq_beispiele` (exakt) |
| Wächst die Durchlaufzeit mit N Varianten N-fach? | Nein. Simulation (20 Läufe zu 2 Mio. Teilen), ρ_p 0,8, s = 10, Q nur aus {41, 43, 45, 49, 55, 61}: bester Rasterwert für N = 1/2/4/8/16: Q = 49/49/45/45/43 mit 101,1 / 146,8 / 224,2 / 361,7 / 613,9 min, also das 1,45-, 2,22-, 3,58- und 6,07-Fache von N = 1. Davon Losbildung N(Q − 1)/(2λ): 30 / 60 / 110 / 220 / 420 min. Die Minima sind flach: gesichert ist, dass Q mit wachsendem N zur Grenze rückt, nicht jede einzelne Rasterstufe. | `test_varianten` (Band) |
| Jedes Produkt in eigener EOQ-Menge | Nur Kapazität, deterministisch (γ = 100, s = 5): bei ρ_p = 0,5 ist N = 16 ausführbar (Auslastung 0,917), N = 32 nicht (1,125); bei ρ_p = 0,8 ist schon N = 2 bei genau 1,000. | `test_kapazitaetstest` (exakt) |
| Trifft die Simulation der App? | 10 Läufe zu 400 000 Teilen, Zufalls-Seeds 1 bis 10: bei (0,8; 10) Q = 49, 55, 100 um −0,50, −0,19, +0,04 % neben exakt, bei exponentieller Rüstzeit Q = 60 und 100 um +0,19 und −0,01 %. Wo die Läufe stark streuen, kann ein Satz von Läufen deutlich danebenliegen: Q = 43 (Auslastung 98,6 %) 115,6 ± 1,5 gegen 119,0 min (−2,9 %); Auftragslose Q = 81 (Auslastung 89,9 %, rund 4900 Lose je Lauf) 479,2 ± 20,8 gegen 495,0 min. | `test_simulation_gegen_exakt`, `test_simulation_bei_starker_streuung` (Band) |
| Handbeispiel (λ = 0,5, s = 10) | Exakt W(12 bis 15) = 40,85 / 39,62 / 40,06 / 41,16 min, also Q* = 13; Kingman liegt dort 5,4 % darüber. Die verwechselte Formel liegt bei Q = 13 um 211 % zu hoch und wählt Q = 19. | `test_handbeispiel` (exakt) |

## Ehrliche Grenzen

- **Eine Station.** Mehrere Stationen, begrenzte Puffer und Steuerung über Karten sind nicht gerechnet.
- **Rüsten vor jedem Los**, auch wenn dasselbe Produkt folgt.
- **Bearbeitungszeit je Teil fest**, Rüstzeit nur fest oder exponentiell. Andere Streuungen, korrelierte oder getaktete Ankünfte sind nicht gerechnet (nur der Grenzfall ohne Streuung als Handrechnung).
- **Raster:** ρ_p von 0,3 bis 0,9 und s von 1 bis 20 min; zwischen den Rasterpunkten und außerhalb ist nur die Rüstzeit-Schwelle für Q = 1 gerechnet. Oberhalb der Auslastung 99,9 % zeigt die App keinen exakten Wert.
- **Mehrere Varianten** sind nur für eine Zelle (ρ_p 0,8, s = 10), gleiche Produkte und ein grobes Q-Raster simuliert.
- **Kosten** sind eine Annahme; an echten Daten ist nichts geprüft.
- **Parameter bekannt:** Was ein Schätzfehler in λ, s oder p an Q* kostet, ist nicht gerechnet.
- Der Kern (U-Form und Kapazitätsgrenze) ist bekannter Stoff der Warteschlangentheorie; diese Demo führt ihn mit eigenen Zahlen vor und beansprucht nichts Neues.
- **Kein Literaturvergleich:** Die Werte sind gegen kein veröffentlichtes Zahlenbeispiel geprüft.

## Befunde und Korrekturen gegenüber der ersten Rechnung

- **Aufzählung der Form:** Die erste Rechnung zählte 1103 Losgrößen bis zur Auslastung 99,5 %, nur für feste Rüstzeit. Jetzt sind es je 3915 für feste und exponentielle Rüstzeit bis 99,9 %.
- **Rechengrenze 99,9 % statt 99,5 %:** Der Punkt 0,8·Q* der Zelle (0,9; 5) hat die Auslastung 0,998 und braucht das 2,85-Fache; mit der alten Grenze wäre er nicht gerechnet worden.
- **Streuende Rüstzeit:** Eine frühere Messung über 6 Zellen nannte +6,6 bis +24,9 %; über alle 25 Zellen sind es +2,0 bis +31,3 %.
- **Fehler der verwechselten Formel:** Eine früher genannte Spanne „34 bis 3500 %“ galt für ausgewählte Punkte und ist nicht übernommen; über das ganze Raster sind es bei Q* 0 bis 2421 %.
- **„Die Durchlaufzeit wächst etwa N-fach“** ist in der simulierten Zelle (ρ_p 0,8, s = 10) falsch: N = 16 ergibt das 6,07-Fache.
- **Losgrößen-Regler:** reicht bis max(5·Q*, Q* + 20, 1,2 mal der größten EOQ-Menge + 5) statt bis max(2·Q*, Q* + 20), sonst wäre die Voreinstellung „Los zu groß“ (Q = 200) nicht erreichbar.
- **Zufallszahlen:** vektorisierter SplitMix64 mit ganzzahligem Zustand und `numpy.log1p`. Eine Fassung, die jeden Logarithmus bitgleich in `decimal` rechnet, wäre für Millionen Ziehungen je Simulation zu langsam; die Simulationswerte sind deshalb in den Tests nur als Bänder geprüft. Die Werte mit mehreren Varianten (101 / 224 / 614 min für N = 1/4/16) liegen nahe den früheren (101 / 223 / 612).

## Tests

308 Tests (`pytest tests/`):

- **Orakel** (`tests/test_oracle_losgroesse.py`): ereignisweise Simulation je Teil mit Gegenprobe über das Gesetz von Little gegen die vorgerechneten Werte, die Kette gegen M/D/1, M/M/1 und E2/M/1, die geschlossenen Minima gegen ganzzahlige Aufzählung, eine im Test neu geschriebene dichte Kette, die Wurzelrechnung gegen alle 7830 Werte, Kingman-Q* durch Aufzählung in Brüchen, zwei Definitionen der Durchlaufzeit, die Kosten gegen die ausgeschriebene Formel.
- **Mini-Instanzen von Hand** (`tests/test_algorithm.py`) je Rechenschritt, **Eigenschaften** (`tests/test_eigenschaften_losgroesse.py`: Zeitskalierung, Monotonie in s und Q, Weitergabe, jede Auswahl wirkt, Datendateien gegen frische Rechnung).
- **Aussagen** (`tests/test_claims.py`) und **Meldungen** (`tests/test_verdicts.py`: je Voreinstellung und alle 25 Zellen).
- **Oberfläche:** AppTest-Rauchtest, Ränder aller Regler, Voreinstellungen, Adresszeile, Layout, Footer.
- **Darstellung** (`tests/test_darstellung.py`): rote Fläche der Überlast, „Q*“ im PDF, Beschriftung gerundeter Vielfacher von Q*, Linie „gewählt“ im Varianten-Diagramm.
- Die vorgerechneten Dateien prüfen `python tools/lgd_make_exakt.py --check` (rel. 1e-7) und `python tools/lgd_make_varianten.py --check` (Band).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `lgd_constants.py` | Raster, Regler-Grenzen, Farben, Voreinstellungen |
| `lgd_model.py` | Auslastung, Grenze, Formeln, Wurzelrechnung |
| `lgd_daten.py` | Zugriff auf die vorgerechneten Werte |
| `lgd_cost.py` | EOQ, Kosten, Kapazitätstest |
| `lgd_evaluation.py` | Meldungen und Tabellen als reine Funktionen |
| `lgd_sim.py`, `lgd_rng.py` | Simulation und Zufallszahlen |
| `lgd_texts.py` | feste Texte und mathematische Formulierung |
| `lgd_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `lgd_presets.py`, `lgd_layout.py` | Permalink, Voreinstellungen, fester Kopf |
| `lgd_pdf_export.py` | PDF zur Einstellung |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu |
| `data/` | exakte Werte und Simulation mehrerer Varianten |
| `tools/` | Kette, Vorrechenwerkzeuge, Messreihe |
| `tests/` | Tests |

## Bewusst nicht umgesetzt

- Rüsten nur beim Produktwechsel, reihenfolgeabhängige Rüstzeiten, ungleiche Produkte.
- Losreihenfolge und Rotationsfolge mehrerer Produkte (ELSP): nur der Kapazitätstest.
- Dynamische Losgrößen über Perioden (Wagner-Whitin): das ist eine Frage der Bestandsplanung.
- Ausfälle, begrenzter Puffer, mehrere Stationen, Transferlose größer als 1 Teil außer dem ganzen Los.
- Schätzung von λ, s und p aus Daten und Prüfung an echten Daten.

## Verwandte Demos

- [mg1-kingman-demo](https://github.com/sebastian-hanisch/mg1-kingman-demo): Güte der Kingman-Näherung bei einer Warteschlange ohne Lose.
- [bestellschwelle-demo](https://github.com/sebastian-hanisch/bestellschwelle-demo): Bestellmenge und Bestellpunkt im Lager (EOQ der Beschaffung).
- [spt-scheduling-demo](https://github.com/sebastian-hanisch/spt-scheduling-demo): Familien-Rüstzeit als Reihenfolgefrage.
- [holding-demo](https://github.com/sebastian-hanisch/holding-demo): Warten und Bündeln bei Abfahrten, ohne Rüstzeit.
- [jackson-network-demo](https://github.com/sebastian-hanisch/jackson-network-demo): Netz mehrerer Stationen.
- [puffer-entkopplung-demo](https://github.com/sebastianhanisch-net/puffer-entkopplung-demo): Puffer zwischen zwei Stationen.
- [pull-push-demo](https://github.com/sebastianhanisch-net/pull-push-demo), [montagelinie-demo](https://github.com/sebastianhanisch-net/montagelinie-demo), [werkzeugwechsel-demo](https://github.com/sebastianhanisch-net/werkzeugwechsel-demo): dieselbe Fertigungslinie, andere Fragen und Modelle.

## Literatur

- A. M. Noblesse, R. N. Boute, M. R. Lambrecht, B. Van Houdt (2014): Lot sizing and lead time decisions in production/inventory systems. International Journal of Production Economics 155, 351–360. Gelesen: Autorenfassung vom April 2014 ([Universität Antwerpen](https://win.uantwerpen.be/~vanhoudt/papers/2014/IJPE2013.pdf)). Dort steht: Mit Rüstzeit je Los können sehr kleine Lose die Verkehrsintensität erhöhen, mit langen Warteschlangen; bei sehr großen Losen wächst die Durchlaufzeit mit der Losgröße (mit Verweis auf Karmarkar 1987).
- N. S. Karmarkar (1987): Lot Sizes, Lead Times and In-Process Inventories. Management Science 33(3), 409–418. Zitiert nach Noblesse u. a. (nicht selbst gelesen).
- I. Adan, J. Resing (2015): Queueing Systems. Vorlesungsskript, TU Eindhoven ([frei beim Autor](https://iadan.win.tue.nl/queueing.pdf)): Erlang-Verteilung, Gesetz von Little, Formel nach Pollaczek-Khinchine.
- Vorlesung 2V050, Kapitel 10 „Queueing systems with general interarrival times“ ([Seite von I. Adan](https://iadan.win.tue.nl/2V050/h10.pdf)): Näherung der Wartezeit bei allgemeinen Ankunftsabständen; für hohe Auslastung mit Verweis auf Kingman (1962).

Die Zahlen dieser Demo stammen aus der eigenen Rechnung, nicht aus den genannten Arbeiten.

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2; scipy nur für das Vorrechenwerkzeug und die Tests.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
