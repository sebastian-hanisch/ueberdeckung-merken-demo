"""Plotly-Abbildungen und Tabellen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm
hängen bleiben. Gleichartige Dinge (Bretter, die beiden Nummerierungen, die vier Merkregeln) werden gleich gezeichnet."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
from plotly.subplots import make_subplots

import umk_constants as C
from umk_core import bits
from umk_evaluation import fmt_big, fmt_dec, fmt_int, fmt_per_state, fmt_pct, fmt_share_saved
from umk_zdd import EMPTY, UNIT, reachable

MODES = ("none", "dead", "alive", "all")
MODE_SHORT = {"none": "nichts", "dead": "nur ohne Lösung", "alive": "nur mit Lösung", "all": "alle"}


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height, legend=False):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", showlegend=legend,
                      legend=dict(orientation="h", y=-0.18))
    return lock_axes(fig)


def option_label(puzzle, o: int) -> str:
    """„O3 (Felder 3, 5)“; bei den Damen das Feld, sonst die Item-Namen."""
    if puzzle.kind in ("domino", "sum"):
        return f"O{o + 1} (Felder {', '.join(str(i + 1) for i in puzzle.problem.options[o])})"
    if puzzle.kind == "queens":
        r, c = puzzle.option_cells(o)[0]
        return f"O{o + 1} Dame {r + 1}/{c + 1}"
    if puzzle.kind == "polyomino":
        return f"O{o + 1} Teil {puzzle.option_piece(o)}"
    return f"O{o + 1} {{{', '.join(puzzle.problem.items[i] for i in puzzle.problem.options[o])}}}"


# ----------------------------------------------------------------------------------------------------------------- Bretter

def _grid_figure(rows: int, cols: int, shapes, annotations, height=None):
    background = [dict(type="rect", x0=c, x1=c + 1, y0=r, y1=r + 1, fillcolor=C.COLOR_EMPTY,
                       line=dict(color="rgba(128,128,128,0.55)", width=1), layer="below")
                  for r in range(rows) for c in range(cols)]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, cols], y=[0, rows], mode="markers", marker=dict(opacity=0), hoverinfo="skip"))
    fig.update_layout(shapes=background + list(shapes), annotations=list(annotations))
    fig.update_xaxes(visible=False, constrain="domain")
    fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x", constrain="domain")
    _base(fig, height or min(330, 44 * rows + 24))
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4))
    return fig


def _text(r, c, label, size=12, color=None):
    font = dict(size=size) if color is None else dict(size=size, color=color)
    return dict(x=c + 0.5, y=r + 0.5, text=label, showarrow=False, font=font)


def build_domino_board(puzzle, chosen=(), numbers=True, height=None, gaps=()):
    """Brett mit Feldnummern (Item-Nummer ab 1); gesetzte Dominos farbig. `gaps`: fehlende Felder werden dunkel gezeichnet."""
    shapes, annotations = [], []
    for k, o in enumerate(chosen):
        cells = [puzzle.cells[i] for i in puzzle.problem.options[o]]
        (r0, c0), (r1, c1) = min(cells), max(cells)
        shapes.append(dict(type="rect", x0=c0 + 0.07, x1=c1 + 0.93, y0=r0 + 0.07, y1=r1 + 0.93,
                           fillcolor=C.DOMINO_COLORS[k % len(C.DOMINO_COLORS)], line=dict(color="rgba(40,40,40,0.6)", width=1)))
    present = set(puzzle.cells)
    for r in range(puzzle.rows):
        for c in range(puzzle.cols):
            if (r, c) not in present:
                shapes.append(dict(type="rect", x0=c, x1=c + 1, y0=r, y1=r + 1, fillcolor="rgba(90,90,90,0.75)",
                                   line=dict(width=0)))
    if numbers:
        covered = {puzzle.cells[i] for o in chosen for i in puzzle.problem.options[o]}
        for i, (r, c) in enumerate(puzzle.cells):
            annotations.append(_text(r, c, str(i + 1), 12, "#111" if (r, c) in covered else None))
    return _grid_figure(puzzle.rows, puzzle.cols, shapes, annotations, height)


def build_queens_board(puzzle, solution, height=None):
    shapes, annotations = [], []
    for o in solution:
        r, c = puzzle.option_cells(o)[0]
        shapes.append(dict(type="rect", x0=c, x1=c + 1, y0=r, y1=r + 1, fillcolor=C.COLOR_CHOSEN, line=dict(width=0)))
        annotations.append(_text(r, c, "♛", 18, "#fff"))
    return _grid_figure(puzzle.rows, puzzle.cols, shapes, annotations, height)


def build_sum_numbering(base_cells, rows, cols, k, layout, height=None):
    """Die k Kopien nebeneinander, in jedem Feld seine Item-Nummer (ab 1) unter dieser Nummerierung; Kopien farbig."""
    shapes, annotations = [], []
    shown = min(k, 4)
    n = len(base_cells)
    for j in range(shown):
        offset = j * (cols + 1)
        for i, (r, c) in enumerate(base_cells):
            number = (j * n + i if layout == "block" else i * k + j) + 1
            shapes.append(dict(type="rect", x0=offset + c, x1=offset + c + 1, y0=r, y1=r + 1,
                               fillcolor=C.DOMINO_COLORS[j % len(C.DOMINO_COLORS)], opacity=0.55,
                               line=dict(color="rgba(40,40,40,0.6)", width=1)))
            annotations.append(_text(r, offset + c, str(number), 12))
    width = shown * (cols + 1) - 1
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, width], y=[0, rows], mode="markers", marker=dict(opacity=0), hoverinfo="skip"))
    fig.update_layout(shapes=shapes, annotations=annotations)
    fig.update_xaxes(visible=False, constrain="domain")
    fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x", constrain="domain")
    _base(fig, height or 110)
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4))
    return fig


# ------------------------------------------------------------------------------------------------ Experiment 2: Merkregeln

def build_ablation(variants: dict, selected: str):
    """Knoten (logarithmisch), gespeicherte Zustände und ersparte Knoten je Zustand für die vier Merkregeln; die gewählte
    Regel mit dunklem Rand."""
    labels = [MODE_SHORT[m] for m in MODES]
    colors = [C.MODE_COLORS[m] for m in MODES]
    widths = [3 if m == selected else 0 for m in MODES]
    plain = variants["none"][0]
    nodes = [variants[m][0] for m in MODES]
    states = [variants[m][1] for m in MODES]
    per_state = [(plain - variants[m][0]) / variants[m][1] if variants[m][1] else 0 for m in MODES]
    fig = make_subplots(rows=1, cols=3, subplot_titles=("Knoten (logarithmisch)", "gespeicherte Zustände (Speicher)",
                                                         "ersparte Knoten je Zustand"), horizontal_spacing=0.08)
    for col, (values, texts) in enumerate((
            (nodes, [fmt_int(v) for v in nodes]), (states, [fmt_int(v) for v in states]),
            (per_state, [fmt_per_state(v) if v else "0" for v in per_state])), start=1):
        fig.add_trace(go.Bar(x=labels, y=values, marker=dict(color=colors, line=dict(color="#222", width=widths)),
                             text=texts, textposition="outside", cliponaxis=False,
                             hovertemplate="%{x}: %{text}<extra></extra>"), row=1, col=col)
    fig.update_yaxes(type="log", row=1, col=1)
    fig.update_yaxes(rangemode="tozero")
    _base(fig, 330)
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig


def ablation_table(variants: dict) -> pd.DataFrame:
    rows = []
    for mode in MODES:
        nodes, states, dead_states, hits = variants[mode]
        rows.append({"gemerkt wird": C.STORE_LABELS[mode], "Knoten": fmt_int(nodes), "gespeicherte Zustände": fmt_int(states),
                     "davon ohne Lösung": fmt_int(dead_states), "Treffer": fmt_int(hits)})
    return pd.DataFrame(rows)


def overview_table(runs: dict, keys) -> pd.DataFrame:
    rows = []
    for key in keys:
        run = runs[f"{key}:smallest"]
        variants = run["variants"]
        plain, nodes, states, dead_states = variants["none"][0], variants["all"][0], variants["all"][1], variants["all"][2]
        rows.append({"Aufgabe": C.TASK_LABELS[key], "Lösungen": fmt_big(run["solutions"]), "Knoten ohne Gedächtnis": fmt_int(plain),
                     "Knoten mit": fmt_int(nodes), "weniger": fmt_share_saved((plain - nodes) / plain) if plain else "0,0 %",
                     "gespeicherte Zustände": fmt_int(states),
                     "davon ohne Lösung": fmt_pct(dead_states / states) if states else "0,0 %", "ZDD-Knoten": fmt_int(run["zdd"])})
    return pd.DataFrame(rows)


def pento_table(runs: dict, keys) -> pd.DataFrame:
    """Beide Regeln an den Pentomino-Rechtecken: Knoten ohne und mit Gedächtnis, gespeicherte Zustände."""
    rows = []
    for key in keys:
        for rule in ("smallest", "first"):
            variants = runs[f"{key}:{rule}"]["variants"]
            rows.append({"Aufgabe": C.TASK_LABELS[key], "Regel": C.RULE_LABELS[rule],
                         "Knoten ohne Gedächtnis": fmt_int(variants["none"][0]), "Knoten mit": fmt_int(variants["all"][0]),
                         "gespeicherte Zustände": fmt_int(variants["all"][1])})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ Experiment 3: Reihenfolge

def build_numbering(cloud: dict, limit: int, rule: str, seed_value):
    """20 vorgerechnete zufällige Nummerierungen je Regel (Punkte; Abbruch als Kreuz auf der Grenze), die spaltenweise
    Nummerierung als Raute, der eigene Zufalls-Seed als Stern (nur für die gewählte Regel)."""
    fig = go.Figure()
    labels = [C.RULE_LABELS[r] for r in ("smallest", "first")]
    for r, label in zip(("smallest", "first"), labels):
        values = cloud[r]["values"]
        done = [v for v in values if v is not None]
        aborted = len(values) - len(done)
        color = C.COLOR_LINE if r == "smallest" else C.COLOR_LINE2
        if done:
            fig.add_trace(go.Box(y=done, x=[label] * len(done), boxpoints="all", jitter=0.5, pointpos=0, fillcolor="rgba(0,0,0,0)",
                                 line=dict(color="rgba(0,0,0,0)"), marker=dict(color=color, size=7), hoverinfo="y",
                                 name="zufällig"))
        if aborted:
            fig.add_trace(go.Scatter(x=[label], y=[limit], mode="markers+text", marker=dict(symbol="x", size=13, color=color),
                                     text=[f"{aborted} Abbrüche"], textposition="middle right", hoverinfo="skip",
                                     name="Abbruch"))
        fig.add_trace(go.Scatter(x=[label], y=[cloud[r]["natural"]], mode="markers+text",
                                 marker=dict(symbol="diamond", size=12, color="#222", line=dict(color="#fff", width=1)),
                                 text=["spaltenweise"], textposition="middle left",
                                 hovertemplate="spaltenweise: %{y}<extra></extra>", name="spaltenweise"))
        if r == rule:
            shown = limit if seed_value is None else seed_value
            fig.add_trace(go.Scatter(x=[label], y=[shown], mode="markers",
                                     marker=dict(symbol="star", size=15, color=C.COLOR_HIT),
                                     hovertemplate=("Ihr Zufalls-Seed: Abbruch<extra></extra>" if seed_value is None
                                                    else "Ihr Zufalls-Seed: %{y}<extra></extra>"), name="Ihr Zufalls-Seed"))
    fig.add_hline(y=limit, line_dash="dot", line_color="rgba(128,128,128,0.8)", annotation_text="Abbruchgrenze",
                  annotation_position="top left")
    fig.update_yaxes(type="log", title_text="gespeicherte Zustände")
    return _base(fig, 360)


def build_sum_chart(rows: list, k: int):
    """Gespeicherte Zustände über die Zahl der Kopien: blockweise und verschränkt, je beide Regeln."""
    styles = {("block", "smallest"): (C.COLOR_LINE, "solid"), ("block", "first"): (C.COLOR_LINE, "dot"),
              ("interleaved", "smallest"): (C.COLOR_LINE2, "solid"), ("interleaved", "first"): (C.COLOR_LINE2, "dot")}
    names = {"block": "blockweise", "interleaved": "verschränkt"}
    fig = go.Figure()
    for (layout, rule), (color, dash) in styles.items():
        points = [r for r in rows if r["layout"] == layout and r["rule"] == rule]
        fig.add_trace(go.Scatter(x=[r["k"] for r in points], y=[r["states"] for r in points], mode="lines+markers",
                                 line=dict(color=color, dash=dash, width=2), name=f"{names[layout]}, {C.RULE_LABELS[rule]}",
                                 hovertemplate="k = %{x}: %{y} Zustände<extra></extra>"))
    fig.add_vline(x=k, line_color="rgba(128,128,128,0.6)", line_dash="dash")
    fig.update_xaxes(title_text="Zahl der unabhängigen Teile k", dtick=1)
    fig.update_yaxes(type="log", title_text="gespeicherte Zustände")
    return _base(fig, 340, legend=True)


# ---------------------------------------------------------------------------------------------------- Experiment 4: ZDD

def zdd_layout(z, root: int) -> dict:
    """Lage je Knoten: Ebene = längster Weg von der Wurzel, Reihenfolge je Ebene nach dem mittleren Platz der Eltern;
    ⊤ eine Ebene unter dem tiefsten Knoten."""
    nodes = reachable(z, root)
    if not nodes:
        return {}
    depth = {root: 0}
    parents: dict = {}
    for k in sorted(nodes, reverse=True):           # Eltern haben größere Nummern als Kinder
        for child in (z.lo[k], z.hi[k]):
            if child >= 2:
                depth[child] = max(depth.get(child, 0), depth[k] + 1)
                parents.setdefault(child, []).append(k)
    layers: dict = {}
    for k in nodes:
        layers.setdefault(depth[k], []).append(k)
    position: dict = {}
    for level in sorted(layers):
        members = layers[level]
        members.sort(key=lambda k: (sum(position[p][0] for p in parents.get(k, [])) / len(parents[k]) if parents.get(k) else 0, k))
        n = len(members)
        for i, k in enumerate(members):
            position[k] = ((i + 0.5) / n, level)
    position[UNIT] = (0.5, max(layers) + 1)
    return position


def build_zdd(puzzle, z, root: int, node_counts):
    """Das ZDD: durchgezogen „mit“ (Option gewählt), gestrichelt „ohne“; Kanten nach ⊥ sind weggelassen."""
    position = zdd_layout(z, root)
    nodes = reachable(z, root)
    fig = go.Figure()
    for kind, children, dash, color in (("mit", z.hi, "solid", C.COLOR_CHOSEN), ("ohne", z.lo, "dash", "#8a8a8a")):
        xs, ys = [], []
        for k in nodes:
            child = children[k]
            if child == EMPTY:
                continue
            xs += [position[k][0], position[child][0], None]
            ys += [position[k][1], position[child][1], None]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=color, width=2 if kind == "mit" else 1.4, dash=dash),
                                 name=kind, hoverinfo="skip"))
    hover = [f"{option_label(puzzle, z.var[k])}<br>Lösungen darunter: {node_counts[k]}" for k in nodes]
    fig.add_trace(go.Scatter(x=[position[k][0] for k in nodes], y=[position[k][1] for k in nodes], mode="markers+text",
                             marker=dict(size=26, color="#f4f4f4", line=dict(color="#333", width=1.2)),
                             text=[f"O{z.var[k] + 1}" for k in nodes], textfont=dict(size=10, color="#111"),
                             customdata=hover, hovertemplate="%{customdata}<extra></extra>", name="Knoten", showlegend=False))
    fig.add_trace(go.Scatter(x=[position[UNIT][0]], y=[position[UNIT][1]], mode="markers+text",
                             marker=dict(size=26, symbol="square", color=C.COLOR_ALIVE), text=["⊤"],
                             textfont=dict(color="#fff"), hovertemplate="⊤: Lösung vollständig<extra></extra>", name="⊤",
                             showlegend=False))
    fig.update_xaxes(visible=False, range=[-0.02, 1.02])
    fig.update_yaxes(visible=False, autorange="reversed")
    levels = max(p[1] for p in position.values()) + 1
    return _base(fig, min(900, max(320, int(48 * levels))), legend=True)


# ---------------------------------------------------------------------------------------------- Experiment 5: Häufigkeiten

def build_domino_shares(puzzle, shares: list, forbidden):
    """Je Steinlage eine Strecke zwischen den beiden Feldern, gefärbt nach ihrem Anteil an den erlaubten Lösungen; verbotene
    Lagen rot gestrichelt."""
    top = max(shares) if shares and max(shares) > 0 else 1.0
    fig = go.Figure()
    hover_x, hover_y, hover_text = [], [], []
    for o, option in enumerate(puzzle.problem.options):
        (r0, c0), (r1, c1) = (puzzle.cells[i] for i in option)
        ax, ay, bx, by = c0 + 0.5, r0 + 0.5, c1 + 0.5, r1 + 0.5
        ax, bx = ax + 0.14 * (bx - ax), bx - 0.14 * (bx - ax)
        ay, by = ay + 0.14 * (by - ay), by - 0.14 * (by - ay)
        if o in forbidden:
            line = dict(color=C.COLOR_FORBIDDEN, width=3, dash="dot")
        else:
            color = sample_colorscale("Viridis", [shares[o] / top])[0]
            line = dict(color=color, width=2 + 9 * shares[o] / top)
        fig.add_trace(go.Scatter(x=[ax, bx], y=[ay, by], mode="lines", line=line, hoverinfo="skip"))
        hover_x.append((ax + bx) / 2)
        hover_y.append((ay + by) / 2)
        hover_text.append(f"{option_label(puzzle, o)}: " + ("verboten" if o in forbidden else fmt_pct(shares[o])))
    fig.add_trace(go.Scatter(x=hover_x, y=hover_y, mode="markers", marker=dict(size=14, opacity=0), customdata=hover_text,
                             hovertemplate="%{customdata}<extra></extra>"))
    shapes = [dict(type="rect", x0=c, x1=c + 1, y0=r, y1=r + 1, fillcolor=C.COLOR_EMPTY,
                   line=dict(color="rgba(128,128,128,0.45)", width=1), layer="below")
              for r in range(puzzle.rows) for c in range(puzzle.cols)]
    fig.update_layout(shapes=shapes)
    fig.update_xaxes(visible=False, constrain="domain", range=[0, puzzle.cols])
    fig.update_yaxes(visible=False, scaleanchor="x", constrain="domain", range=[puzzle.rows, 0])
    _base(fig, min(420, 48 * puzzle.rows + 20))
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4))
    return fig


def build_queens_shares(puzzle, shares: list, forbidden):
    """Je Damenfeld der Anteil an den erlaubten Lösungen (Farbe und Zahl in Prozent); verbotene Felder mit ✕."""
    top = max(shares) if shares and max(shares) > 0 else 1.0
    shapes, annotations = [], []
    for o in range(puzzle.problem.n_options):
        r, c = puzzle.option_cells(o)[0]
        if o in forbidden:
            shapes.append(dict(type="rect", x0=c, x1=c + 1, y0=r, y1=r + 1, fillcolor="rgba(225,87,89,0.35)",
                               line=dict(color=C.COLOR_FORBIDDEN, width=2)))
            annotations.append(_text(r, c, "✕", 16, C.COLOR_FORBIDDEN))
        else:
            level = shares[o] / top
            color = sample_colorscale("Viridis", [level])[0]
            shapes.append(dict(type="rect", x0=c, x1=c + 1, y0=r, y1=r + 1, fillcolor=color,
                               line=dict(color="rgba(255,255,255,0.7)", width=1)))
            annotations.append(_text(r, c, fmt_dec(100 * shares[o], 0), 11, "#111" if level > 0.6 else "#fff"))
    return _grid_figure(puzzle.rows, puzzle.cols, shapes, annotations, height=min(420, 48 * puzzle.rows + 20))


def covered_cells(state_covered: int, puzzle) -> str:
    """Die belegten Felder eines Zustands als Text (Feldnummern ab 1)."""
    numbers = [str(i + 1) for i in bits(state_covered)]
    return "{" + ", ".join(numbers) + "}" if numbers else "{} (nichts belegt)"
