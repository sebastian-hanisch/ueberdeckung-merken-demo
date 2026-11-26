"""Eigenschaften, die für das Verfahren gelten müssen (Beweisskizzen stehen in der App unter „Mathematische Formulierung“)."""

from itertools import combinations

import pytest
from conftest import random_problem

import umk_aufgaben as T
from umk_core import Problem
from umk_instanzen import shuffled_items, shuffled_options
from umk_memo import memo_search
from umk_rng import SplitMix64
from umk_zdd import count, family, is_ordered, marginals, option_order_key


def test_umbenennen_aendert_die_anzahl_nie():
    for seed in range(40):
        problem = random_problem(100 + seed)
        base = memo_search(problem).count
        rng = SplitMix64(seed)
        assert memo_search(shuffled_options(problem, rng)).count == base
        assert memo_search(shuffled_items(problem, rng)).count == base


def test_alle_optionen_eines_primaeren_items_verbieten_gibt_null():
    for seed in range(40):
        problem = random_problem(200 + seed)
        run = memo_search(problem)
        for item in range(problem.n_primary):
            banned = {o for o, option in enumerate(problem.options) if item in option}
            assert count(run.zdd, run.root, banned) == 0


def test_haeufigkeiten_eines_primaeren_items_summieren_zur_anzahl():
    for seed in range(60):
        problem = random_problem(300 + seed)
        for rule in ("smallest", "first"):
            run = memo_search(problem, rule)
            m = marginals(run.zdd, run.root, problem.n_options)
            for item in range(problem.n_primary):
                assert sum(m[o] for o, option in enumerate(problem.options) if item in option) == run.count


def test_ohne_sekundaere_items_wird_nie_zusammengelegt_zufall():
    """Jede Lösung eines Knotens belegt genau die offenen Items seines Zustands: gleiche Knoten, gleicher Zustand."""
    for seed in range(200):
        problem = random_problem(400 + seed, secondary=False)
        for rule in ("smallest", "first"):
            assert memo_search(problem, rule).zdd.merges == 0


def test_ohne_sekundaere_items_wird_nie_zusammengelegt_alle_kleinen():
    """Alle 1 365 Aufgaben mit 4 Items und 4 verschiedenen nichtleeren Optionen."""
    subsets = [s for k in range(1, 5) for s in combinations(range(4), k)]
    cases = list(combinations(subsets, 4))
    assert len(cases) == 1365
    for options in cases:
        problem = Problem(tuple("abcd"), 4, options)
        for rule in ("smallest", "first"):
            assert memo_search(problem, rule).zdd.merges == 0


@pytest.mark.parametrize("key", ["lad24", "dom66", "dom88", "p320", "latin4", "k10", "mut66"])
def test_ohne_sekundaere_items_auch_auf_den_aufgaben_der_app(key):
    for rule in ("smallest", "first"):
        assert memo_search(T.make_puzzle(key).problem, rule).zdd.merges == 0


def test_mit_sekundaeren_items_kommt_zusammenlegen_vor():
    merged = sum(memo_search(random_problem(500 + seed)).zdd.merges > 0 for seed in range(200))
    assert merged > 0


def test_feste_folge_gibt_ein_geordnetes_zdd():
    for seed in range(150):
        problem = random_problem(600 + seed)
        run = memo_search(problem, "first")
        assert is_ordered(run.zdd, run.root, option_order_key(problem))


def test_zdd_ist_frei_jede_option_hoechstens_einmal_je_weg():
    for seed in range(100):
        problem = random_problem(700 + seed)
        run = memo_search(problem, "smallest")
        z = run.zdd

        def walk(k, seen):
            if k < 2:
                return
            assert z.var[k] not in seen
            walk(z.lo[k], seen | {z.var[k]})
            walk(z.hi[k], seen | {z.var[k]})

        walk(run.root, set())


def test_zweiter_schluessel_nie_mehr_zustaende_und_gleiche_familie():
    for seed in range(150):
        problem = random_problem(800 + seed)
        for rule in ("smallest", "first"):
            a = memo_search(problem, rule)
            b = memo_search(problem, rule, key_mode="options")
            assert b.states <= a.states and b.zdd.size == a.zdd.size
            assert sorted(family(a.zdd, a.root)) == sorted(family(b.zdd, b.root))


def test_ohne_sekundaere_items_sind_beide_schluessel_gleichwertig():
    for seed in range(100):
        problem = random_problem(950 + seed, secondary=False)
        a = memo_search(problem)
        b = memo_search(problem, key_mode="options")
        assert (a.states, a.nodes, a.hits) == (b.states, b.nodes, b.hits)


def test_merken_spart_nie_knoten_zuwenig():
    """Mit Gedächtnis nie mehr Knoten als ohne; jeder gespeicherte Zustand ist verschieden."""
    for seed in range(100):
        run = memo_search(random_problem(1100 + seed))
        assert run.nodes <= run.plain_nodes and len(run.memo) == run.states
