"""Konstanten: Aufgaben der Experimente, Regler-Grenzen, Farben und Presets."""

from pathlib import Path

TABLES_PATH = Path(__file__).resolve().parent / "umk_tabellen.json"

RULE_LABELS = {"smallest": "kleinste Liste", "first": "kleinstes offenes Item"}
STORE_LABELS = {"none": "nichts", "dead": "nur Zustände ohne Lösung", "alive": "nur Zustände mit Lösung", "all": "alle Zustände"}
KEY_LABELS = {"covered": "belegte Items", "options": "offene Primär-Items und wählbare Optionen"}

# Aufgaben: Schlüssel -> Beschriftung. Pflasterungen: Felder spaltenweise nummeriert (bei „a×b“ je Spalte a Felder).
TASK_LABELS = {
    "lad22": "Leiter 2×2", "lad23": "Leiter 2×3", "lad24": "Leiter 2×4", "lad25": "Leiter 2×5", "lad26": "Leiter 2×6",
    "dom44": "Domino 4×4", "dom66": "Domino 6×6", "dom82": "Domino 8×2", "dom84": "Domino 8×4", "dom88": "Domino 8×8",
    "dom108": "Domino 10×8", "dom1010": "Domino 10×10", "dom1212": "Domino 12×12",
    "mut66": "Verstümmeltes Brett 6×6", "h2": "Handbeispiel mit sekundären Items",
    "latin4": "Lateinisches Quadrat 4×4", "latin5": "Lateinisches Quadrat 5×5",
    "k10": "Paarungen im vollständigen Graphen K10", "k14": "Paarungen im vollständigen Graphen K14",
    "k18": "Paarungen im vollständigen Graphen K18",
    "q6": "6 Damen", "q8": "8 Damen", "q10": "10 Damen", "q11": "11 Damen", "q12": "12 Damen",
    "p320": "Pentomino 3×20 (V in einer Lage)", "p415": "Pentomino 4×15 (V in einer Lage)",
    "p512": "Pentomino 5×12 (V in einer Lage)", "p610": "Pentomino 6×10 (V in einer Lage)",
}

# Experiment 1: dieselbe Teilaufgabe zweimal (nur kleine Aufgaben, jeder Zustand wird gezeigt)
E1_TASKS = ("lad22", "lad23", "lad24", "lad25", "lad26", "dom44")
E1_MAX_STEPS = 200                      # Obergrenze des Schritt-Reglers (4×4 mit fester Folge: 51 Ankünfte)
# Experiment 2: wann lohnt sich Merken?
E2_TASKS = ("lad24", "dom44", "dom66", "dom88", "dom1010", "dom1212", "latin4", "latin5", "k10", "k14", "k18", "mut66",
            "p320", "p415", "p512", "p610", "q8", "q10", "q11", "q12")
# (Aufgabe, Regel): vorgerechnet, weil sie live mehrere Sekunden oder viele hunderttausend Zustände brauchen
E2_FROZEN = (("p512", "smallest"), ("p512", "first"), ("p610", "smallest"), ("p610", "first"), ("q12", "first"))
E2_SLOW = {("p415", "smallest"): "einige Sekunden, je nach Rechner", ("dom1212", "smallest"): "einige Sekunden, je nach Rechner",
           ("dom1212", "first"): "wenige Sekunden, je nach Rechner", ("q12", "smallest"): "einige Sekunden, je nach Rechner"}
# Zeilen der Übersichtstabelle (Regel kleinste Liste), alle vorgerechnet
OVERVIEW_TASKS = ("lad24", "dom66", "dom88", "dom1010", "dom1212", "latin5", "k18", "mut66", "p320", "p415", "p512", "p610",
                  "q8", "q10", "q12")
# Vergleich der beiden Regeln an den vier Pentomino-Rechtecken (vorgerechnet)
PENTO_TASKS = ("p320", "p415", "p512", "p610")
# Experiment 3: Nummerierung
E3_BOARDS = ("dom66", "dom88")
E3_LIMIT = 200_000                      # so viele Zustände darf ein Lauf mit zufälliger Nummerierung speichern
E3_SEEDS = tuple(range(100, 120))       # die 20 vorgerechneten Zufalls-Seeds
SEED_MAX, DEFAULT_SEED = 999999, 100
E3_K_MIN, E3_K_MAX, DEFAULT_K = 1, 8, 4
E3_SUM_BASE = "lad24"
# Experiment 4: ZDD
E4_TASKS = ("lad24", "h2", "dom44", "dom66", "dom82", "dom84", "dom88", "dom108", "dom1010", "mut66", "q6", "q8", "q10", "p320")
E4_DRAW_LIMIT = 60                      # bis zu so vielen Knoten wird das ZDD gezeichnet
# Knotenzahlen des Entscheidungsdiagramms für Dominopflasterungen aus frontier-diagramm-demo (sechs stehen in deren README,
# 4×8 ist mit deren Verfahren nachgerechnet; tests/test_oracle_* rechnet alle sieben mit eigenem Verfahren nach)
# (dort Zeilen×Spalten zeilenweise: 2×8, 4×4, 6×6, 4×8, 8×8, 8×10, 10×10 sind hier die transponierten Bretter)
FRONTIER_SIZES = {"dom82": ("2×8", 120), "dom44": ("4×4", 48), "dom66": ("6×6", 363), "dom84": ("4×8", 680),
                  "dom88": ("8×8", 2298), "dom108": ("8×10", 9385), "dom1010": ("10×10", 13159)}
FRONTIER_RECOMPUTED = ("dom84",)        # nicht in deren README: das Verdikt darf nicht „nennt“ sagen
# Experiment 5: ohne neue Suche
E5_TASKS = ("dom44", "dom66", "dom88", "dom1010", "q8")

REPO = "https://github.com/sebastian-hanisch/"

# Farben
COLOR_CHOSEN = "#2F6B65"
COLOR_EMPTY = "rgba(150,150,150,0.10)"
COLOR_ALIVE = "#59a14f"
COLOR_DEAD = "#e15759"
COLOR_HIT = "#e4572e"
COLOR_PLAIN = "#c9c9c9"
COLOR_LINE = "#4c78a8"
COLOR_LINE2 = "#f28e2b"
COLOR_FORBIDDEN = "#e15759"
MODE_COLORS = {"none": "#bab0ac", "dead": "#e15759", "alive": "#59a14f", "all": "#4c78a8"}
PIECE_COLORS = {
    "F": "#4e79a7", "I": "#f28e2b", "L": "#e15759", "N": "#76b7b2", "P": "#59a14f", "T": "#edc948",
    "U": "#b07aa1", "V": "#ff9da7", "W": "#9c755f", "X": "#bab0ac", "Y": "#1f77b4", "Z": "#8cd17d",
}
DOMINO_COLORS = ("#4e79a7", "#f28e2b", "#76b7b2", "#e15759", "#59a14f", "#edc948", "#b07aa1", "#ff9da7")

# Presets („Schnellstart“): jedes setzt die Einstellungen aller Experimente.
_BASE = {"e1": "lad24", "e1_rule": "first", "e1_step": 1, "e2": "lad24", "e2_rule": "smallest", "e2_store": "all",
         "e3_board": "dom66", "e3_rule": "smallest", "e3_seed": DEFAULT_SEED, "e3_k": DEFAULT_K,
         "e4": "lad24", "e4_rule": "first", "e4_key": "covered", "e5": "dom44", "e5_forbid": (), "e5_seed": 7}
PRESETS = {
    "Leiter 2×4 von Hand": dict(_BASE),
    "Domino 8×8": {**_BASE, "e2": "dom88", "e3_board": "dom88", "e4": "dom88", "e5": "dom88"},
    "Pentomino 3×20": {**_BASE, "e2": "p320", "e4": "p320", "e4_rule": "smallest"},
    "8 Damen (sekundär)": {**_BASE, "e2": "q8", "e4": "q8", "e4_rule": "smallest", "e5": "q8"},
    "Verstümmeltes Brett 6×6": {**_BASE, "e2": "mut66", "e4": "mut66", "e4_rule": "smallest"},
    "Zufällige Nummerierung": {**_BASE, "e2": "dom88", "e3_board": "dom88", "e3_rule": "first"},
    "Acht Teile verschränkt": {**_BASE, "e3_k": E3_K_MAX},
}
PRESET_HELP = {
    "Leiter 2×4 von Hand": "Acht Felder, zehn Steinlagen: zwei Restaufgaben entstehen je zweimal.",
    "Domino 8×8": "Viele Lösungen, wenige verschiedene Restaufgaben: hier wirkt der Merkspeicher stark.",
    "Pentomino 3×20": "Die zwölf Pentominos auf 3×20: gespart wird nur an wiederholten Sackgassen.",
    "8 Damen (sekundär)": "Mit sekundären Items: der Merkspeicher spart fast nichts, das ZDD legt Knoten zusammen.",
    "Verstümmeltes Brett 6×6": "Unlösbar: das ZDD ist leer, gemerkt werden nur Sackgassen.",
    "Zufällige Nummerierung": "Dasselbe Brett mit zufällig nummerierten Feldern, feste Item-Folge: der Speicher läuft über.",
    "Acht Teile verschränkt": "Acht unabhängige 2×4-Bretter in einer Matrix: blockweise oder reihum nummeriert.",
}
