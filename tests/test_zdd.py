"""Einheiten des ZDD an Handbeispielen."""

from fractions import Fraction

import pytest

from umk_memo import memo_search
from umk_zdd import (EMPTY, UNIT, Zdd, count, counts, family, is_ordered, marginals, minimize, option_order_key, reachable,
                     shared_nodes, some_order_exists, unrank)


def test_knoten_und_eindeutigkeitstabelle():
    z = Zdd()
    a = z.node(0, EMPTY, UNIT)
    assert z.node(0, EMPTY, UNIT) == a and z.merges == 1 and z.size == 1
    with pytest.raises(ValueError):
        z.node(1, UNIT, EMPTY)


def test_familie_von_hand():
    """(1: ohne ⊥, mit (2: ohne ⊤, mit ⊤)) enthält {1} und {1, 2}."""
    z = Zdd()
    inner = z.node(2, UNIT, UNIT)
    root = z.node(1, EMPTY, inner)
    assert sorted(family(z, root)) == [(1,), (1, 2)] and count(z, root) == 2
    assert count(z, root, {2}) == 1 and count(z, root, {1}) == 0


def test_h1_zehn_knoten_zaehlen_verbieten(h1):
    run = memo_search(h1, "first")
    z, root = run.zdd, run.root
    assert z.size == 10 == len(reachable(z, root)) and counts(z)[root] == 5
    assert count(z, root, {3}) == 3                          # ohne O4 = {3,4} (V1) bleiben 3 Pflasterungen
    # von Hand aus den fünf Pflasterungen: die waagerechten Paare in der Mitte (O5, O6) kommen nur gemeinsam einmal vor
    assert marginals(z, root, 10) == [3, 2, 2, 2, 1, 1, 2, 2, 2, 3]
    assert is_ordered(z, root, option_order_key(h1)) and some_order_exists(z, root) and shared_nodes(z, root) == 2


def test_h1_ziehen_ist_gleichverteilt(h1):
    run = memo_search(h1, "first")
    node_counts = counts(run.zdd)
    drawn = [unrank(run.zdd, node_counts, run.root, k)[0] for k in range(5)]
    assert len(set(drawn)) == 5 and all(len(s) == 4 for s in drawn)
    # Wahrscheinlichkeit jedes Wegs als Produkt der Zweigwahrscheinlichkeiten: 1/5
    z = run.zdd

    def paths(k, p, chosen, out):
        if k == UNIT:
            out.append((tuple(sorted(chosen)), p))
        if k < 2:
            return
        paths(z.lo[k], p * Fraction(node_counts[z.lo[k]], node_counts[k]), chosen, out)
        paths(z.hi[k], p * Fraction(node_counts[z.hi[k]], node_counts[k]), chosen + [z.var[k]], out)

    out = []
    paths(run.root, Fraction(1), [], out)
    assert sorted(s for s, _ in out) == sorted(drawn) and all(p == Fraction(1, 5) for _, p in out)
    # von Hand: O1 mit 3/5, danach O4 (senkrecht in Spalte 2) mit 2/3, dann O7 mit 1/2: 3/5 · 2/3 · 1/2 = 1/5
    assert Fraction(3, 5) * Fraction(2, 3) * Fraction(1, 2) == Fraction(1, 5)


def test_h1_kleinste_kosten(h1):
    """Senkrecht 2, waagerecht 3, die erste senkrechte Lage zusätzlich 4: Lösungskosten 10, 12, 12, 14, 14."""
    vertical = [abs(a - b) == 1 for a, b in h1.options]
    cost = [2 if v else 3 for v in vertical]
    cost[0] += 4
    run = memo_search(h1, "first")
    node_counts = counts(run.zdd)
    values = sorted(sum(cost[o] for o in unrank(run.zdd, node_counts, run.root, k)[0]) for k in range(5))
    assert values == [10, 12, 12, 14, 14]
    assert minimize(run.zdd, run.root, cost) == (10, 1)


def test_ohne_loesung(h3):
    run = memo_search(h3)
    assert minimize(run.zdd, run.root, [1, 1, 1]) == (None, 0) and family(run.zdd, run.root) == []
    with pytest.raises(ValueError):
        unrank(run.zdd, counts(run.zdd), run.root, 0)


def test_rangzahl_ausserhalb(h1):
    run = memo_search(h1)
    for rank in (-1, 5):
        with pytest.raises(ValueError):
            unrank(run.zdd, counts(run.zdd), run.root, rank)


def test_ziehen_mit_verbot(h1):
    run = memo_search(h1, "first")
    banned = {3}
    node_counts = counts(run.zdd, banned)
    drawn = {unrank(run.zdd, node_counts, run.root, k, banned)[0] for k in range(node_counts[run.root])}
    assert len(drawn) == 3 and all(3 not in s for s in drawn)


def test_keine_feste_folge_bei_einem_kreis():
    """Weg 1: erst 0, dann 1. Weg 2: erst 1, dann 0. Keine gemeinsame Folge möglich."""
    z = Zdd()
    a = z.node(1, EMPTY, UNIT)           # 1
    b = z.node(0, EMPTY, UNIT)           # 0
    left = z.node(0, EMPTY, a)           # 0 dann 1
    right = z.node(1, EMPTY, b)          # 1 dann 0
    root = z.node(2, left, right)
    assert not some_order_exists(z, root)
    assert some_order_exists(z, left)
