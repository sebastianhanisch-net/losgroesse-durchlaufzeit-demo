"""Konstanten: Raster, Regler-Grenzen, feste Annahmen, Farben und Presets.

Alle Anlagenwerte sind erfunden (Anwendungsbeispiel, keine Beratung)."""

# Raster der Station: Auslastung ohne Rüsten rho_p = lambda * p in Prozent (ganze Zahl, damit die Grenze Q > Q_min
# ohne Gleitkomma entschieden wird) und Rüstzeit s in Minuten. Die Bearbeitungszeit je Teil ist fest p = 1 min.
RHO_PCT = (30, 50, 70, 80, 90)
S_VALUES = (1, 2, 5, 10, 20)
P_MIN = 1

DEFAULT_RHO = 80
DEFAULT_S = 10
DEFAULT_Q = 49
Q_MAX_GLOBAL = 2000                    # Obergrenze für den Permalink; je Zelle gilt die kleinere Grenze aus den Daten

SETUPS = ("fest", "exponentiell")
SETUP_LABELS = {"fest": "fest", "exponentiell": "streuend (exponentiell)"}
WORLDS = ("teile", "lose")
WORLD_LABELS = {"teile": "gesammelte Teile", "lose": "Auftragslose"}
HANDOVERS = ("los", "teil")
HANDOVER_LABELS = {"los": "ganzes Los", "teil": "einzelne Teile"}

# EOQ-Vergleich: Verhältnis gamma = Maschinenkostensatz / Lagerkostensatz (in Teilen, Spanne erfunden)
GAMMAS = (3, 10, 30, 100, 300, 1000)
DEFAULT_GAMMA = 100
COST_DEFS = (1, 2)
COST_DEF_LABELS = {1: "1: alle Teile an der Station", 2: "2: zusätzlich fertige Teile im Abfluss"}
# Zellen der Zählung zum EOQ-Vergleich (96 = 4 x 4 x 6)
EOQ_GRID_RHO = (50, 70, 80, 90)
EOQ_GRID_S = (2, 5, 10, 20)

# Rechengrenze der exakten Werte: oberhalb dieser Auslastung wird nichts gezeigt (der Zustandsraum wächst stark)
RHO_MAX_EXAKT_PROMILLE = 999

# Karte (Experiment 3)
MAP_METRICS = {
    "ratio": "Q* geteilt durch Q_min",
    "rho": "Auslastung bei Q*",
    "w": "kleinste Durchlaufzeit (min je Teil)",
    "mehr": "Mehrzeit bei 1,25 mal Q* (Q ganzzahlig)",
}

# Mehrere Varianten (Experiment 5): vorgerechnet für rho_p = 0,8 und s = 10 min
VAR_N = (1, 2, 4, 8, 16)
DEFAULT_NVAR = 1
VAR_Q = (41, 43, 45, 49, 55, 61)
VAR_RHO = 80
VAR_S = 10
VAR_PARTS = 2_000_000
VAR_SEEDS = tuple(range(1, 21))
CAPACITY_N = (1, 2, 4, 8, 16, 32)

# Simulation auf Knopfdruck (Tab im Methodenvergleich)
SIM_PARTS = 400_000
SIM_RUNS = 10
SIM_WARMUP = 0.05
DEFAULT_SIM_SEED = 1
SEED_MAX = 999999

COLOR_TOTAL = "#1f4e79"
COLOR_FORMATION = "rgba(120,160,210,0.55)"
COLOR_WAIT = "rgba(230,140,60,0.55)"
COLOR_SERVICE = "rgba(110,170,120,0.55)"
COLOR_KINGMAN = "#2F6B65"
COLOR_CONFUSED = "#c44e52"
COLOR_OTHER_WORLD = "#8c6bb1"
COLOR_LIMIT = "rgba(180,40,40,0.8)"
COLOR_EOQ = "#d08000"
COLOR_N = ("#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08306b")


def _preset(rho=DEFAULT_RHO, s=DEFAULT_S, q=DEFAULT_Q, setup="fest", world="teile", hand="los",
            gamma=DEFAULT_GAMMA, kdef=1, nvar=DEFAULT_NVAR):
    return {"rho": rho, "s": s, "q": q, "setup": setup, "world": world, "hand": hand, "gamma": gamma, "kdef": kdef, "nvar": nvar}


PRESETS = {
    "Grundfall: 80 % ohne Rüsten, Rüstzeit 10 min": _preset(),
    "Los zu klein": _preset(q=43),
    "Los zu groß": _preset(q=200),
    "Kurze Rüstzeit: Einzelstück gewinnt": _preset(rho=30, s=1, q=1),
    "Auftragslose statt gesammelter Teile": _preset(q=81, world="lose"),
    "Die verwechselte Formel": _preset(q=77),
    "Streuende Rüstzeit": _preset(q=54, setup="exponentiell"),
    "EOQ nicht ausführbar": _preset(gamma=30),
    "Teures Rüsten: EOQ über dem Optimum": _preset(gamma=300),
    "16 Varianten": _preset(q=43, nvar=16),
}
PRESET_HELP = {
    "Grundfall: 80 % ohne Rüsten, Rüstzeit 10 min": "Teile mit 0,8 je Minute, 1 min je Teil, 10 min Rüsten: bis 40 Teile je Los ist die Station überlastet.",
    "Los zu klein": "Q = 43, knapp über der Grenze: die Warteschlange vor der Station ist lang.",
    "Los zu groß": "Q = 200: kaum Warteschlange, aber jedes Teil wartet lange auf sein Los und dessen Bearbeitung.",
    "Kurze Rüstzeit: Einzelstück gewinnt": "30 % ohne Rüsten, 1 min Rüsten: hier ist das Einzelstück am schnellsten.",
    "Auftragslose statt gesammelter Teile": "Ganze Lose kommen als Poisson-Strom an, Bearbeitung unverändert: das Minimum liegt bei Q = 81.",
    "Die verwechselte Formel": "Q = 77 wählt die Formel für Poisson-Lose, angewandt auf gesammelte Teile.",
    "Streuende Rüstzeit": "Die Rüstzeit streut exponentiell um 10 min (gleiches Mittel).",
    "EOQ nicht ausführbar": "Kostenverhältnis 30: die EOQ-Menge liegt unter der Grenze (Abschnitt „Trifft die EOQ-Menge?“).",
    "Teures Rüsten: EOQ über dem Optimum": "Kostenverhältnis 300: die EOQ-Menge ist größer als die kostenoptimale Losgröße "
                                           "(Abschnitt „Trifft die EOQ-Menge?“).",
    "16 Varianten": "16 Produkte teilen sich die Station, je Produkt ein eigenes Los (vorgerechnete Simulation). Die Variantenzahl "
                    "wirkt im Abschnitt „Mehrere Varianten“ weiter unten; die Kennzahlen oben gelten für ein Produkt (hier mit Q = 43).",
}
