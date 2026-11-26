"""Verdikte als reine Funktionen (Art, Text) aus gerechneten Werten, dazu die Zahlformate. Die App ruft `getattr(st, Art)(Text)`.

Jede Zahl im Verdikt kommt aus den Argumenten; ein Fall ohne Wirkung meldet keine Wirkung. Die Schwellen der Ampel in
Experiment 2 stehen hier als Konstanten und werden in App und README genannt."""

from __future__ import annotations

SHARE_STRONG = 0.5     # ab diesem gesparten Anteil der Knoten: „lohnt sich“ (grün)
SHARE_WEAK = 0.1       # unter diesem Anteil: „lohnt sich kaum“ (gelb)


def fmt_int(n: int) -> str:
    """Ganzzahl mit Leerzeichen als Tausendertrenner."""
    return f"{n:,}".replace(",", " ")


def fmt_dec(x: float, places: int = 2) -> str:
    return f"{x:.{places}f}".replace(".", ",")


def fmt_pct(share: float, places: int = 1) -> str:
    return f"{fmt_dec(100 * share, places)} %"


def fmt_big(n: int) -> str:
    """Bis 21 Stellen ausgeschrieben, darüber als Stellenzahl."""
    digits = len(str(n))
    return fmt_int(n) if digits <= 21 else f"eine Zahl mit {digits} Stellen"


def fmt_number(x: float) -> str:
    """Ganze Zahlen ohne Nachkommastellen, halbe (Median bei gerader Anzahl) mit einer."""
    return fmt_int(int(x)) if float(x).is_integer() else fmt_int(int(x)) + "," + f"{x:.1f}".split(".")[1]


def plural(n: int, one: str, many: str) -> str:
    return f"{fmt_int(n)} {one if n == 1 else many}"


def fmt_share_saved(share: float) -> str:
    """Anteil gesparter Knoten; knapp unter 100 % nie auf 100,0 % gerundet."""
    return "über 99,9 %" if 0.999 < share < 1 else fmt_pct(share)


def fmt_per_state(value: float) -> str:
    """Ersparte Knoten je Zustand: ab 100 ganzzahlig, ab 1 mit einer, darunter mit drei Nachkommastellen."""
    if value >= 100:
        return fmt_int(round(value))
    return fmt_dec(value, 1) if value >= 1 else fmt_dec(value, 3)


# ------------------------------------------------------------------------------------------ Experiment 1: dieselbe Teilaufgabe

def verdict_repeat(label: str, rule_label: str, plain: int, nodes: int, states: int, hits: int,
                   repeated_states: int) -> tuple[str, str]:
    """`repeated_states`: wie viele gespeicherte Zustände noch einmal erreicht werden."""
    head = f"**{label}, Regel „{rule_label}“:** "
    if not hits:
        return "info", (head + f"ohne Gedächtnis {plural(plain, 'gesetzte Option', 'gesetzte Optionen')}, mit "
                        f"{fmt_int(nodes)}. Kein Zustand wird zweimal erreicht, Merken spart hier nichts "
                        f"(gespeichert: {plural(states, 'Zustand', 'Zustände')}).")
    again = ("1 gespeicherter Zustand wird noch einmal erreicht" if repeated_states == 1
             else f"{fmt_int(repeated_states)} gespeicherte Zustände werden noch einmal erreicht")
    return "success", (head + f"ohne Gedächtnis {plural(plain, 'gesetzte Option', 'gesetzte Optionen')}, mit "
                       f"{fmt_int(nodes)}, bei {plural(states, 'gespeichertem Zustand', 'gespeicherten Zuständen')}. "
                       f"{again} ({plural(hits, 'Treffer', 'Treffer')}).")


# ------------------------------------------------------------------------------------------ Experiment 2: wann lohnt sich Merken?

def saving_parts(variants: dict) -> str:
    """Welche Hälfte des Merkspeichers spart? "none", "alive", "dead" oder "both" (Werte: [Knoten, Zustände, tot, Treffer])."""
    plain, dead, alive, full = (variants[m][0] for m in ("none", "dead", "alive", "all"))
    if full == plain:
        return "none"
    if alive == full and dead == plain:
        return "alive"
    if dead == full and alive == plain:
        return "dead"
    return "both"


def verdict_ablation(label: str, rule_label: str, variants: dict) -> tuple[str, str]:
    """`variants`: {Merkregel: [Knoten, gespeicherte Zustände, davon ohne Lösung, Treffer]}."""
    plain = variants["none"][0]
    nodes, states, dead_states, _ = variants["all"]
    head = f"**{label}, Regel „{rule_label}“:** "
    if nodes == plain:
        return "warning", (head + f"Merken spart nichts: {fmt_int(plain)} Knoten mit und ohne Gedächtnis, und trotzdem werden "
                           f"{plural(states, 'Zustand', 'Zustände')} gespeichert.")
    share = (plain - nodes) / plain
    text = (head + f"mit Merken aller Zustände {fmt_int(nodes)} statt {fmt_int(plain)} Knoten ({fmt_share_saved(share)} "
            f"weniger), dafür {plural(states, 'gespeicherter Zustand', 'gespeicherte Zustände')}, davon "
            f"{fmt_int(dead_states)} ohne Lösung ({fmt_pct(dead_states / states)}); je gespeichertem Zustand "
            f"{fmt_per_state((plain - nodes) / states)} ersparte Knoten. ")
    part = saving_parts(variants)
    if part == "alive":
        text += "**Allein die Zustände mit Lösung sparen:** nur Zustände ohne Lösung zu merken, spart keinen Knoten."
    elif part == "dead":
        text += ("**Allein die Zustände ohne Lösung (Sackgassen) sparen:** nur Zustände mit Lösung zu merken, spart keinen "
                 "Knoten.")
    else:
        dead_saved = plain - variants["dead"][0]
        alive_saved = plain - variants["alive"][0]
        text += (f"Beide Hälften sparen etwas: nur Zustände ohne Lösung {fmt_int(dead_saved)} Knoten, nur Zustände mit "
                 f"Lösung {fmt_int(alive_saved)}.")
    if share >= SHARE_STRONG:
        return "success", text
    if share >= SHARE_WEAK:
        return "info", text
    return "warning", text + " **Hier lohnt sich Merken kaum.**"


def verdict_mode(mode_label: str, variants: dict, mode: str) -> str:
    """Satz zur gewählten Merkregel (reiner Text unter dem Verdikt)."""
    nodes, states, dead_states, hits = variants[mode]
    plain = variants["none"][0]
    if mode == "none":
        return f"Gewählt „{mode_label}“: {fmt_int(nodes)} Knoten, kein Speicher."
    saved = plain - nodes
    effect = f"{fmt_int(saved)} Knoten gespart" if saved else "kein Knoten gespart"
    return (f"Gewählt „{mode_label}“: {fmt_int(nodes)} Knoten, {plural(states, 'gespeicherter Zustand', 'gespeicherte Zustände')}, "
            f"{plural(hits, 'Treffer', 'Treffer')}, {effect}.")


# ------------------------------------------------------------------------------------------------ Experiment 3: Reihenfolge

def verdict_numbering(label: str, rule_label: str, natural: int, stats: dict) -> tuple[str, str]:
    """`stats` aus umk_aufgaben.numbering_statistics."""
    runs, limit, aborts = stats["runs"], stats["limit"], stats["aborts"]
    head = f"**{label}, Regel „{rule_label}“:** spaltenweise nummeriert {fmt_int(natural)} gespeicherte Zustände. "
    if aborts == runs:
        return "warning", (head + f"Zufällig nummeriert brechen **alle {runs} Läufe** bei {fmt_int(limit)} Zuständen ab.")
    if stats["median"] is None:
        return "warning", (head + f"Zufällig nummeriert liegt der Median von {runs} Läufen über {fmt_int(limit)} Zuständen "
                           f"({aborts} Abbrüche).")
    factor = stats["median"] / natural
    low = "über " + fmt_int(limit) if stats["min"] is None else fmt_int(stats["min"])
    high = f"über {fmt_int(limit)} ({aborts} Abbrüche)" if aborts else fmt_int(stats["max"])
    text = (head + f"Zufällig nummeriert im Median von {runs} Läufen **{fmt_number(stats['median'])}** "
            f"({low} bis {high}), das {fmt_dec(factor, 1)}-Fache.")
    if factor >= 2:
        return "warning", text
    return "info", text


def verdict_seed(seed: int, states, limit: int, natural: int) -> str:
    """Satz zum eigenen Zufalls-Seed."""
    if states is None:
        return f"Zufalls-Seed {seed}: Abbruch bei {fmt_int(limit)} gespeicherten Zuständen."
    return f"Zufalls-Seed {seed}: {fmt_int(states)} gespeicherte Zustände ({fmt_dec(states / natural, 1)}-fach)."


def verdict_sum(k: int, rows: dict) -> tuple[str, str]:
    """`rows`: {(Nummerierung, Regel): {"states", "nodes", "plain"}} für ein k."""
    if k == 1:
        return "info", "Mit einer Kopie gibt es nichts zu verschränken: beide Nummerierungen sind dieselbe Aufgabe."
    block, inter = rows[("block", "smallest")], rows[("interleaved", "smallest")]
    first_inter = rows[("interleaved", "first")]
    text = (f"**{k} unabhängige 2×4-Bretter:** blockweise nummeriert {fmt_int(block['states'])} gespeicherte Zustände, "
            f"verschränkt {fmt_int(inter['states'])} (Regel „kleinste Liste“; „kleinstes offenes Item“: "
            f"{fmt_int(first_inter['states'])}). Ohne Gedächtnis wären es verschränkt {fmt_int(inter['plain'])} Knoten, mit "
            f"Gedächtnis {fmt_int(inter['nodes'])}.")
    if inter["states"] > block["states"]:
        return "warning", text
    return "info", text


# ---------------------------------------------------------------------------------------------------- Experiment 4: ZDD

def verdict_zdd(label: str, rule: str, rule_label: str, solutions: int, zdd_size: int, states: int, dead_states: int,
                merges: int, has_secondary: bool, ordered: bool, any_order: bool,
                frontier: tuple[str, int] | None, frontier_recomputed: bool = False) -> tuple[str, str]:
    """`ordered`: folgt jeder Weg der Folge (kleinstes Item, Optionsnummer)? `any_order`: gibt es irgendeine feste Folge?
    `frontier`: (Brett in der Schreibweise von frontier-diagramm, Knotenzahl dort) oder None. `frontier_recomputed`: die Zahl
    steht nicht in dessen README, sondern ist mit dessen Verfahren nachgerechnet."""
    head = f"**{label}, Regel „{rule_label}“:** "
    if not solutions:
        return "info", (head + "keine Lösung: das ZDD ist ⊥ ohne einen Knoten. Der Merkspeicher hält trotzdem "
                        f"{plural(states, 'Zustand', 'Zustände')} ohne Lösung, die das ZDD nicht kennt.")
    alive = states - dead_states
    text = (head + f"**{plural(zdd_size, 'ZDD-Knoten', 'ZDD-Knoten')}** für {fmt_big(solutions)} Lösungen; im Merkspeicher "
            f"{plural(states, 'Zustand', 'Zustände')}, davon {fmt_int(alive)} mit Lösung. ")
    if ordered:
        text += "Jeder Weg folgt der Folge (kleinstes Item, Optionsnummer): das ZDD ist geordnet. "
    elif any_order:
        text += ("Das ZDD folgt nicht der Folge (kleinstes Item, Optionsnummer), aber einer anderen festen Folge der "
                 "Optionen. ")
    else:
        text += "Das ZDD folgt keiner festen Folge der Optionen; es ist nur frei (jede Option höchstens einmal je Weg). "
    if has_secondary:
        text += (f"Mit sekundären Items legt die Eindeutigkeitstabelle {fmt_int(merges)}-mal gleiche Knoten zusammen."
                 if merges else "Hier legt die Eindeutigkeitstabelle trotz sekundärer Items nichts zusammen.")
    elif merges:
        return "error", text + f"Ohne sekundäre Items sollte nichts zusammengelegt werden, es waren {fmt_int(merges)}."
    else:
        text += "Ohne sekundäre Items legt die Eindeutigkeitstabelle nie etwas zusammen."
    if frontier is not None and rule == "first":
        board, size = frontier
        if zdd_size != size:
            source = "mit dem Verfahren von" if frontier_recomputed else "wie in"
            return "error", text + f" Erwartet waren {fmt_int(size)} Knoten {source} frontier-diagramm ({board})."
        if frontier_recomputed:
            text += (f" **{fmt_int(size)} Knoten**, dieselbe Zahl, die das Verfahren von frontier-diagramm für das Brett "
                     f"{board} liefert (nachgerechnet; dessen README nennt dieses Brett nicht).")
        else:
            text += f" **{fmt_int(size)} Knoten**, dieselbe Zahl wie das Diagramm für das Brett {board} in frontier-diagramm."
        return "success", text
    if frontier is not None:
        board, size = frontier
        if frontier_recomputed:
            source = (f"Mit dem Verfahren von frontier-diagramm nachgerechnet hat das Brett {board} {fmt_int(size)} Knoten "
                      "(dessen README nennt es nicht)")
        else:
            source = f"frontier-diagramm nennt für das Brett {board} {fmt_int(size)} Knoten"
        text += f" Zum Vergleich: {source}; dieselbe Folge ergibt sich hier erst mit der Regel „kleinstes offenes Item“."
    return "info", text


# ---------------------------------------------------------------------------------------------- Experiment 5: ohne neue Suche

def verdict_reuse(label: str, noun: str, total: int, remaining: int, n_forbidden: int, low_share: float,
                  high_share: float) -> tuple[str, str]:
    """`noun`: „Steinlage“ oder „Damenfeld“; die Anteile beziehen sich auf die erlaubten Lösungen."""
    head = f"**{label}:** "
    if not remaining:
        return "warning", head + (f"Ohne die {plural(n_forbidden, 'verbotene Option', 'verbotenen Optionen')} gibt es keine "
                                  "Lösung mehr.")
    if not n_forbidden:
        return "success", head + (f"jede {noun} liegt in {fmt_pct(low_share)} bis {fmt_pct(high_share)} aller "
                                  f"{fmt_big(total)} Lösungen. Die Zahlen kommen aus zwei Durchläufen über das ZDD, ohne neue Suche.")
    return "info", head + (f"ohne {plural(n_forbidden, 'verbotene Option', 'verbotene Optionen')} bleiben "
                           f"**{fmt_big(remaining)}** von {fmt_big(total)} Lösungen, wieder ohne neue Suche.")
