"""Gemeinsame Fixtures und unabhängige Referenzen (nur für die Tests).

Die Mini-Instanzen (DEMO-PLAYBOOK §1b) sind von Hand nachrechenbar:
* H1, die Leiter 2×4: Felder spaltenweise 1 bis 8 (im Code 0 bis 7); die zehn Steinlagen in Optionsfolge
  O1={1,2}, O2={1,3}, O3={2,4}, O4={3,4}, O5={3,5}, O6={4,6}, O7={5,6}, O8={5,7}, O9={6,8}, O10={7,8}. Fünf Pflasterungen.
* H2: a, b primär, x, y sekundär; Optionen {a,x}, {a,y}, {b}.
* H3: Items a bis d, Optionen {a,b}, {a,c}, {a,d}: keine Lösung."""

import sys
from itertools import combinations
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import umk_aufgaben as T  # noqa: E402
from umk_core import Problem  # noqa: E402
from umk_rng import SplitMix64  # noqa: E402


@pytest.fixture
def h1() -> Problem:
    return T.make_puzzle("lad24").problem


@pytest.fixture
def h2() -> Problem:
    return T.example_secondary().problem


@pytest.fixture
def h3() -> Problem:
    return T.example_unsolvable().problem


# ------------------------------------------------------------------------------------------- unabhängige Referenzen

def brute_force(problem: Problem) -> list:
    """Alle Teilmengen der Optionen (ohne Bitmasken): die exakten Überdeckungen als sortierte Tupel, sortiert."""
    found = []
    for k in range(problem.n_options + 1):
        for selection in combinations(range(problem.n_options), k):
            used = [i for o in selection for i in problem.options[o]]
            if len(used) == len(set(used)) and set(range(problem.n_primary)) <= set(used):
                found.append(selection)
    return sorted(found)


def set_memo(problem: Problem, rule: str = "smallest", store: str = "all"):
    """Algorithmus X mit Merkspeicher auf Python-Mengen, ohne den Kern und ohne ZDD: (Lösungen, Knoten,
    gespeicherte Zustände, davon ohne Lösung, Treffer). Schlüssel: Menge der belegten Items."""
    memo = {}
    stats = dict(nodes=0, states=0, dead=0, hits=0)

    def visit(covered: frozenset) -> int:
        open_items = [i for i in range(problem.n_primary) if i not in covered]
        if not open_items:
            return 1
        if covered in memo:
            stats["hits"] += 1
            return memo[covered]
        free = [o for o in problem.options if not covered & set(o)]
        if rule == "first":
            item = open_items[0]
        else:
            item = min(open_items, key=lambda i: (sum(i in o for o in free), i))
        total = 0
        for option in free:
            if item in option:
                stats["nodes"] += 1
                total += visit(covered | frozenset(option))
        if store == "all" or (store == "dead" and not total) or (store == "alive" and total):
            memo[covered] = total
            stats["states"] += 1
            stats["dead"] += not total
        return total

    solutions = visit(frozenset())
    return solutions, stats["nodes"], stats["states"], stats["dead"], stats["hits"]


def random_problem(seed: int, secondary: bool = True) -> Problem:
    """Kleine Zufallsaufgabe: 3 bis 6 primäre, bis 2 sekundäre Items, bis 12 verschiedene Optionen mit je höchstens drei
    Items und mindestens einem primären."""
    rng = SplitMix64(seed)
    n_primary = 3 + rng.below(4)
    n_items = n_primary + (rng.below(3) if secondary else 0)
    options = set()
    for _ in range(4 + rng.below(9)):
        option = {rng.below(n_primary)}
        for _ in range(rng.below(3)):
            option.add(rng.below(n_items))
        options.add(tuple(sorted(option)))
    options = sorted(options)
    rng.shuffle(options)
    return Problem(tuple(f"i{i}" for i in range(n_items)), n_primary, tuple(options))
