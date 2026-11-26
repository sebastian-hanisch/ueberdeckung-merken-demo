"""Orakel: unabhängige Rechenwege gegen Merkspeicher und ZDD.

* alle Teilmengen der Optionen (Lösungsfamilie, Zählen, Rangbijektion, Minimum, Häufigkeit, Verbot),
* eine zweite Suche mit Merkspeicher auf Python-Mengen (Knoten, Zustände, Treffer je Merkregel),
* Algorithmus X ohne Gedächtnis aus umk_core (Knoten ohne Gedächtnis),
* ein eigenes Entscheidungsdiagramm über eine Kantenfolge (Frontier-Methode) für Dominobretter,
* das reduzierte geordnete ZDD aus der ausgeschriebenen Lösungsfamilie,
* Produktformel von Kasteleyn, Temperley und Fisher und veröffentlichte Zählwerte,
* HiGHS (ganzzahliges Programm) für das kleinste Gewicht."""

import math

import numpy as np
import pytest
from conftest import brute_force, random_problem, set_memo

import umk_aufgaben as T
from umk_core import solve
from umk_memo import ablation, memo_search
from umk_rng import SplitMix64
from umk_zdd import counts, family, marginals, minimize, unrank


@pytest.mark.parametrize("secondary", [False, True])
def test_zdd_gegen_alle_teilmengen(secondary):
    for seed in range(100):
        problem = random_problem(2500 + seed + 1000 * secondary, secondary)
        expected = brute_force(problem)
        rng = SplitMix64(31 + seed)
        for rule in ("smallest", "first"):
            run = memo_search(problem, rule)
            assert run.count == len(expected), seed
            assert sorted(family(run.zdd, run.root)) == expected
            assert run.plain_nodes == solve(problem, rule).nodes
            if not expected:
                continue
            node_counts = counts(run.zdd)
            assert sorted(unrank(run.zdd, node_counts, run.root, k)[0] for k in range(len(expected))) == expected
            cost = [1 + rng.below(9) for _ in problem.options]
            values = [sum(cost[o] for o in s) for s in expected]
            assert minimize(run.zdd, run.root, cost) == (min(values), values.count(min(values)))
            assert marginals(run.zdd, run.root, problem.n_options) == [sum(o in s for s in expected)
                                                                      for o in range(problem.n_options)]
            banned = frozenset(o for o in range(problem.n_options) if rng.below(5) == 0)
            allowed = [s for s in expected if not banned & set(s)]
            assert counts(run.zdd, banned)[run.root] == len(allowed)
            assert marginals(run.zdd, run.root, problem.n_options, banned) == [sum(o in s for s in allowed)
                                                                              for o in range(problem.n_options)]
            if allowed:
                banned_counts = counts(run.zdd, banned)
                drawn = sorted(unrank(run.zdd, banned_counts, run.root, k, banned)[0] for k in range(len(allowed)))
                assert drawn == allowed


@pytest.mark.parametrize("store", ["all", "dead", "alive", "none"])
def test_knoten_gegen_zweite_suche_auf_mengen(store):
    for seed in range(80):
        problem = random_problem(7000 + seed)
        rule = "smallest" if seed % 2 else "first"
        run = memo_search(problem, rule, store=store)
        solutions, nodes, states, dead, hits = set_memo(problem, rule, store)
        assert (run.count, run.nodes, run.states, run.dead_states, run.hits) == (solutions, nodes, states, dead, hits), seed


@pytest.mark.parametrize("key", ["dom66", "mut66", "q8", "latin4", "k10"])
def test_aufgaben_gegen_zweite_suche_auf_mengen(key):
    problem = T.make_puzzle(key).problem
    variants = ablation(memo_search(problem))
    for store in ("dead", "alive", "all"):
        _, nodes, states, dead, hits = set_memo(problem, "smallest", store)
        assert (nodes, states, dead, hits) == tuple(variants[store]), (key, store)


# --------------------------------------------------------------------------------- Frontier-Methode (eigene Fassung)

def frontier_matching_zdd(rows: int, cols: int) -> tuple[int, int]:
    """Dominopflasterungen des rows×cols-Gitters über die Kantenfolge „je Knoten zeilenweise: erst rechts, dann unten“.
    Zustand: die schon gepaarten Knoten, die noch Kanten bekommen. Danach Reduktion zum ZDD. Gibt (ZDD-Knoten, Lösungen)."""
    edges = []
    for r in range(rows):
        for c in range(cols):
            if c + 1 < cols:
                edges.append((r * cols + c, r * cols + c + 1))
            if r + 1 < rows:
                edges.append((r * cols + c, (r + 1) * cols + c))
    last = {}
    for i, edge in enumerate(edges):
        for v in edge:
            last[v] = i
    layers = [{frozenset(): 0}]
    arcs = []
    for i, (a, b) in enumerate(edges):
        following: dict = {}
        arc = [None] * len(layers[-1])
        for state, index in layers[-1].items():
            children = []
            for take in (False, True):
                matched = set(state)
                if take:
                    if a in matched or b in matched:
                        children.append("nein")
                        continue
                    matched |= {a, b}
                if any(last[v] == i and v not in matched for v in (a, b)):
                    children.append("nein")
                    continue
                matched -= {v for v in (a, b) if last[v] == i}
                if i == len(edges) - 1:
                    children.append("ja")
                else:
                    children.append(following.setdefault(frozenset(matched), len(following)))
            arc[index] = tuple(children)
        arcs.append(arc)
        layers.append(following)
    unique: dict = {}
    values: dict = {}
    below = None
    ways_below = None
    for i in range(len(edges) - 1, -1, -1):
        ids, ways = [], []
        for lo, hi in arcs[i]:
            pair = []
            number = 0
            for child in (lo, hi):
                if child == "nein":
                    pair.append("nein")
                elif child == "ja":
                    pair.append("ja")
                    number += 1
                else:
                    pair.append(below[child])
                    number += ways_below[child]
            low, high = pair
            ways.append(number)
            if high == "nein":
                ids.append(low)
                continue
            key = (i, low, high)
            if key not in unique:
                unique[key] = ("z", len(unique))
            ids.append(unique[key])
        below, ways_below = ids, ways
        values[i] = ways
    return len(unique), values[0][0]


def kasteleyn(m: int, n: int) -> int:
    product = 1.0
    for j in range(1, (m + 1) // 2 + 1):
        for k in range(1, (n + 1) // 2 + 1):
            product *= 4 * math.cos(math.pi * j / (m + 1)) ** 2 + 4 * math.cos(math.pi * k / (n + 1)) ** 2
    return round(product)


def test_frontier_orakel_an_der_hand():
    """2×2: zwei Pflasterungen; Kanten (0,1), (0,2), (1,3), (2,3): zwei Wege mit je zwei Knoten."""
    assert frontier_matching_zdd(2, 2) == (4, 2)


# unsere Aufgabe (Zeilen×Spalten, spaltenweise nummeriert) gegen das transponierte Brett (zeilenweise)
SAME_DIAGRAM = [("dom82", 2, 8, 120), ("dom44", 4, 4, 48), ("dom66", 6, 6, 363), ("dom84", 4, 8, 680),
                ("dom88", 8, 8, 2298), ("dom108", 8, 10, 9385), ("dom1010", 10, 10, 13159)]


@pytest.mark.parametrize("key,rows,cols,size", SAME_DIAGRAM)
def test_feste_folge_gibt_das_frontier_diagramm(key, rows, cols, size):
    puzzle, run = T.zdd_run(key, "first")
    assert (puzzle.rows, puzzle.cols) == (cols, rows)
    nodes, solutions = frontier_matching_zdd(rows, cols)
    assert (run.zdd.size, nodes) == (size, size)
    assert run.count == solutions == kasteleyn(rows, cols)


# -------------------------------------------------------------------- reduziertes geordnetes ZDD aus der Liste

def canonical_zdd_size(sets: set, rank) -> int:
    """Teilt die ausgeschriebene Familie jeweils an der ersten vorkommenden Variable der Folge `rank`; gleiche Knoten einmal."""
    unique: dict = {}
    known: dict = {}

    def build(fam: frozenset):
        if not fam:
            return 0
        if fam == frozenset([frozenset()]):
            return 1
        if fam in known:
            return known[fam]
        v = min((x for s in fam for x in s), key=rank)
        with_v = frozenset(s - {v} for s in fam if v in s)
        without = frozenset(s for s in fam if v not in s)
        key = (v, build(without), build(with_v))
        if key not in unique:
            unique[key] = len(unique) + 2
        known[fam] = unique[key]
        return unique[key]

    build(frozenset(sets))
    return len(unique)


def domino_tilings(problem) -> list:
    """Alle Pflasterungen durch Rückverfolgung ohne Merkspeicher (kleinstes freies Feld)."""
    out = []

    def rec(covered, chosen):
        free = next((i for i in range(problem.n_items) if i not in covered), None)
        if free is None:
            out.append(frozenset(chosen))
            return
        for o, option in enumerate(problem.options):
            if free in option and not covered & set(option):
                rec(covered | set(option), chosen + [o])

    rec(frozenset(), [])
    return out


@pytest.mark.parametrize("key,size,solutions", [("dom44", 48, 36), ("dom66", 363, 6728)])
def test_zdd_gleich_dem_aus_der_liste_gebauten(key, size, solutions):
    puzzle, run = T.zdd_run(key, "first")
    tilings = domino_tilings(puzzle.problem)
    assert len(tilings) == solutions
    assert {frozenset(s) for s in family(run.zdd, run.root)} == set(tilings)
    assert canonical_zdd_size(set(tilings), lambda o: (min(puzzle.problem.options[o]), o)) == size == run.zdd.size


# ----------------------------------------------------------------------------------------- veröffentlichte Zahlen

@pytest.mark.parametrize("key,solutions", [
    ("dom88", 12_988_816),          # OEIS A004003 (Dominopflasterungen 2n×2n)
    ("latin5", 161_280),            # OEIS A002860
    ("latin4", 576),                # OEIS A002860
    ("q8", 92), ("q10", 724), ("q12", 14_200),   # OEIS A000170
    ("p320", 2), ("p415", 368),     # bis auf Symmetrie (Knuth, TAOCP, Vorabheft zu Dancing Links; V in einer Lage)
    ("mut66", 0),                   # Farbargument: 16 Felder der einen, 18 der anderen Farbe
])
def test_loesungszahlen(key, solutions):
    assert memo_search(T.make_puzzle(key).problem, build_zdd=False).count == solutions


@pytest.mark.parametrize("n,expected", [(10, 945), (14, 135_135), (18, 34_459_425)])
def test_paarungen_im_vollstaendigen_graphen(n, expected):
    assert expected == math.prod(range(1, n, 2))                    # (n-1)!!
    assert memo_search(T.complete_graph(n).problem, build_zdd=False).count == expected


def test_farbargument_am_verstuemmelten_brett():
    puzzle = T.make_puzzle("mut66")
    colors = [(r + c) % 2 for r, c in puzzle.cells]
    assert sorted((colors.count(0), colors.count(1))) == [16, 18]


# ------------------------------------------------------------------------------------------------------- HiGHS

def test_kleinstes_gewicht_gegen_highs():
    optimize = pytest.importorskip("scipy.optimize")
    puzzle, run = T.zdd_run("dom66", "smallest")
    problem = puzzle.problem
    matrix = np.zeros((problem.n_items, problem.n_options))
    for o, option in enumerate(problem.options):
        matrix[list(option), o] = 1
    rng = SplitMix64(99)
    for _ in range(5):
        cost = [1 + rng.below(99) for _ in problem.options]
        best, _ = minimize(run.zdd, run.root, cost)
        result = optimize.milp(np.array(cost, float), constraints=optimize.LinearConstraint(matrix, 1, 1),
                               integrality=np.ones(problem.n_options), bounds=optimize.Bounds(0, 1),
                               options={"mip_rel_gap": 0.0})
        assert result.status == 0 and result.fun == pytest.approx(best, abs=1e-6)
