"""Aufgaben der Demo und die Läufe, die App und Tabellen gemeinsam benutzen (nur Standardbibliothek und eigene Module).

Zusätzlich zu den kopierten Aufgabenbauern (umk_instanzen.py): lateinische Quadrate, perfekte Paarungen im vollständigen
Graphen, unabhängige Teile (blockweise oder verschränkt nummeriert), zufällige Neunummerierung und die Handbeispiele mit
sekundären Items bzw. ohne Lösung."""

from __future__ import annotations

from umk_core import Problem, make_problem
from umk_instanzen import Puzzle, domino, pentomino, queens, renumber_items
from umk_memo import ablation, memo_search
from umk_rng import SplitMix64
from umk_zdd import counts, is_ordered, marginals, option_order_key, shared_nodes

SUM_LAYOUTS = ("block", "interleaved")


# --------------------------------------------------------------------------------------------------------- Aufgabenbauer

def latin(n: int) -> Puzzle:
    """Leeres lateinisches Quadrat der Ordnung n. Items: erst die Felder (zeilenweise), dann Zeile-Symbol, dann Spalte-Symbol;
    Optionen nach Zeile, Spalte, Symbol."""
    items = ([f"F{r + 1}/{c + 1}" for r in range(n) for c in range(n)]
             + [f"Z{r + 1}={s + 1}" for r in range(n) for s in range(n)]
             + [f"S{c + 1}={s + 1}" for c in range(n) for s in range(n)])
    options = tuple((r * n + c, n * n + r * n + s, 2 * n * n + c * n + s)
                    for r in range(n) for c in range(n) for s in range(n))
    return Puzzle(Problem(tuple(items), len(items), options), "latin", n, n)


def complete_graph(n: int) -> Puzzle:
    """Perfekte Paarungen im vollständigen Graphen: n Knoten sind Items, jede Kante (a, b) mit a < b ist eine Option."""
    items = tuple(f"v{i + 1}" for i in range(n))
    return Puzzle(Problem(items, n, tuple((a, b) for a in range(n) for b in range(a + 1, n))), "graph")


def mutilated_board(n: int) -> Puzzle:
    """Das n×n-Brett ohne zwei gegenüberliegende Ecken (gleicher Farbe), mit Dominos zu pflastern."""
    return domino(n, n, ((0, 0), (n - 1, n - 1)))


def example_secondary() -> Puzzle:
    """Handbeispiel mit sekundären Items: a und b primär, x und y sekundär; Optionen {a,x}, {a,y}, {b}."""
    return Puzzle(make_problem(("a", "b"), ("x", "y"), (("a", "x"), ("a", "y"), ("b",))), "matrix")


def example_unsolvable() -> Puzzle:
    """Handbeispiel ohne Lösung: Items a bis d, Optionen {a,b}, {a,c}, {a,d}."""
    return Puzzle(make_problem(tuple("abcd"), (), (("a", "b"), ("a", "c"), ("a", "d"))), "matrix")


def direct_sum(base: Puzzle, k: int, layout: str) -> Puzzle:
    """k unabhängige Kopien von `base` in einer Matrix. "block": die Items von Kopie j liegen zusammen (j·n + i);
    "interleaved": reihum nummeriert (i·k + j). Die Optionen stehen in beiden Fällen Kopie für Kopie."""
    if layout not in SUM_LAYOUTS:
        raise ValueError(f"unbekannte Nummerierung {layout}")
    p = base.problem
    if p.n_primary != p.n_items:
        raise ValueError("nur für Aufgaben ohne sekundäre Items")

    def number(copy: int, item: int) -> int:
        return copy * p.n_items + item if layout == "block" else item * k + copy

    names = [""] * (k * p.n_items)
    for j in range(k):
        for i in range(p.n_items):
            names[number(j, i)] = f"T{j + 1} {p.items[i]}"
    options = tuple(tuple(sorted(number(j, i) for i in option)) for j in range(k) for option in p.options)
    return Puzzle(Problem(tuple(names), len(names), options), "sum", base.rows, base.cols)


def random_order(n: int, seed: int) -> list[int]:
    """Eine zufällige Folge der alten Item-Nummern (SplitMix64): das alte Item order[k] bekommt die Nummer k."""
    order = list(range(n))
    SplitMix64(seed).shuffle(order)
    return order


def renumbered(puzzle: Puzzle, seed: int) -> Puzzle:
    """Dieselbe Aufgabe ohne sekundäre Items mit zufällig neu nummerierten Items (die Optionsfolge bleibt)."""
    p = puzzle.problem
    if p.n_primary != p.n_items:
        raise ValueError("nur für Aufgaben ohne sekundäre Items")
    order = random_order(p.n_items, seed)
    cells = tuple(puzzle.cells[old] for old in order) if puzzle.cells else ()
    return Puzzle(renumber_items(p, order), puzzle.kind, puzzle.rows, puzzle.cols, cells, puzzle.pieces)


# ------------------------------------------------------------------------------------------------------------- Register

def _dom(rows, cols):
    return lambda: domino(rows, cols)


BUILDERS = {
    "lad22": _dom(2, 2), "lad23": _dom(2, 3), "lad24": _dom(2, 4), "lad25": _dom(2, 5), "lad26": _dom(2, 6),
    "dom44": _dom(4, 4), "dom66": _dom(6, 6), "dom82": _dom(8, 2), "dom84": _dom(8, 4), "dom88": _dom(8, 8),
    "dom108": _dom(10, 8), "dom1010": _dom(10, 10), "dom1212": _dom(12, 12),
    "mut66": lambda: mutilated_board(6),
    "h2": example_secondary,
    "latin4": lambda: latin(4), "latin5": lambda: latin(5),
    "k10": lambda: complete_graph(10), "k14": lambda: complete_graph(14), "k18": lambda: complete_graph(18),
    "q6": lambda: queens(6), "q8": lambda: queens(8), "q10": lambda: queens(10), "q11": lambda: queens(11),
    "q12": lambda: queens(12),
    "p320": lambda: pentomino(3, 20), "p415": lambda: pentomino(4, 15), "p512": lambda: pentomino(5, 12),
    "p610": lambda: pentomino(6, 10),
}


def make_puzzle(key: str) -> Puzzle:
    return BUILDERS[key]()


# ----------------------------------------------------------------------------------------------- Läufe für App und Tabellen

def summary(key: str, rule: str) -> dict:
    """Ein vollständiger Lauf mit Merkspeicher, verdichtet (nur Zahlen, damit man ihn zwischenspeichern und einfrieren kann):
    Lösungen, alle vier Merkregeln, ZDD-Größe, Zusammenlegungen, gemeinsame Knoten, geordnet ja/nein."""
    puzzle = make_puzzle(key)
    run = memo_search(puzzle.problem, rule)
    z = run.zdd
    variants = {mode: list(v) for mode, v in ablation(run).items()}
    entries = sum(marginals(z, run.root, puzzle.problem.n_options)) if run.count else 0
    return {
        "items": puzzle.problem.n_items, "primary": puzzle.problem.n_primary, "options": puzzle.problem.n_options,
        "solutions": run.count, "variants": variants, "zdd": z.size, "merges": z.merges,
        "shared": shared_nodes(z, run.root), "ordered": is_ordered(z, run.root, option_order_key(puzzle.problem)),
        "list_entries": entries,
    }


def numbering_run(key: str, rule: str, seed: int, limit: int) -> dict:
    """Zufällige Nummerierung: gespeicherte Zustände (None bei Abbruch über `limit`) und Knoten."""
    run = memo_search(renumbered(make_puzzle(key), seed).problem, rule, state_limit=limit, build_zdd=False)
    return {"states": None if run.aborted else run.states, "nodes": None if run.aborted else run.nodes,
            "solutions": run.count}


def numbering_statistics(values: list, limit: int) -> dict:
    """Kleinster, Median, größter Wert und Zahl der Abbrüche; ein Abbruch zählt als „größer als die Grenze“. Bei gerader Zahl
    ist der Median das Mittel der beiden mittleren Werte; liegt er über der Grenze, ist er None."""
    ordered = sorted((limit + 1 if v is None else v) for v in values)
    n = len(ordered)
    middle = (ordered[(n - 1) // 2] + ordered[n // 2]) / 2
    aborts = sum(v is None for v in values)
    return {"min": ordered[0] if ordered[0] <= limit else None, "median": None if middle > limit else middle,
            "max": None if aborts else ordered[-1], "aborts": aborts, "runs": n, "limit": limit}


def sum_run(k: int, layout: str, rule: str, base_key: str = "lad24") -> dict:
    """Unabhängige Teile: Knoten ohne und mit Gedächtnis, gespeicherte Zustände, Lösungen."""
    run = memo_search(direct_sum(make_puzzle(base_key), k, layout).problem, rule)
    return {"k": k, "layout": layout, "rule": rule, "plain": run.plain_nodes, "nodes": run.nodes, "states": run.states,
            "zdd": run.zdd.size, "solutions": run.count}


def zdd_run(key: str, rule: str, key_mode: str = "covered") -> tuple:
    """Lauf für das ZDD-Experiment: (Puzzle, MemoResult)."""
    puzzle = make_puzzle(key)
    return puzzle, memo_search(puzzle.problem, rule, key_mode=key_mode)


def option_shares(run, n_options: int, forbidden=()) -> tuple[int, list[int]]:
    """(Zahl der erlaubten Lösungen, je Option in wie vielen davon sie vorkommt) – allein aus dem ZDD."""
    total = counts(run.zdd, forbidden)[run.root]
    return total, marginals(run.zdd, run.root, n_options, forbidden)
