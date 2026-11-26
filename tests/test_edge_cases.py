"""Randfälle: leere Eingaben, Aufgaben ohne Lösung, Verbot von allem, große Zahlen, Eingaben aus der Adresszeile."""

import pytest

import umk_aufgaben as T
import umk_presets as P
from umk_core import Problem, make_problem
from umk_memo import ablation, memo_search
from umk_zdd import EMPTY, UNIT, count, counts, family, marginals, minimize, unrank


def test_keine_optionen():
    run = memo_search(Problem(("a",), 1, ()))
    assert (run.count, run.nodes, run.states, run.dead_states, run.root) == (0, 0, 1, 1, EMPTY)
    assert ablation(run)["dead"] == (0, 1, 1, 0)


def test_kein_primaeres_item():
    """Die leere Auswahl ist die einzige Lösung: ZDD ⊤, kein Zustand gespeichert."""
    run = memo_search(Problem((), 0, ()))
    assert (run.count, run.nodes, run.states, run.root) == (1, 0, 0, UNIT)
    assert family(run.zdd, run.root) == [()] and unrank(run.zdd, counts(run.zdd), run.root, 0) == ((), 0)
    assert ablation(run) == {"none": (0, 0, 0, 0), "dead": (0, 0, 0, 0), "alive": (0, 0, 0, 0), "all": (0, 0, 0, 0)}


def test_eine_option_ein_item():
    run = memo_search(make_problem(("a",), (), (("a",),)))
    assert (run.count, run.nodes, run.states, run.zdd.size) == (1, 1, 1, 1)


def test_zwei_gleiche_optionen_sind_zwei_loesungen():
    run = memo_search(make_problem(("a", "b"), (), (("a", "b"), ("a", "b"))))
    assert run.count == 2 and sorted(family(run.zdd, run.root)) == [(0,), (1,)]


def test_alle_optionen_verbieten(h1):
    run = memo_search(h1)
    banned = set(range(10))
    assert count(run.zdd, run.root, banned) == 0 and marginals(run.zdd, run.root, 10, banned) == [0] * 10
    with pytest.raises(ValueError):
        unrank(run.zdd, counts(run.zdd, banned), run.root, 0, banned)


def test_zahlen_ueber_64_bit_bleiben_exakt():
    """28 unabhängige 2×4-Bretter, blockweise: 5^28 Lösungen (größer als 2^63)."""
    run = memo_search(T.direct_sum(T.make_puzzle("lad24"), 28, "block").problem)
    assert run.count == 5 ** 28 > 2 ** 63 and run.states == 7 * 28
    node_counts = counts(run.zdd)
    last, _ = unrank(run.zdd, node_counts, run.root, run.count - 1)
    assert len(last) == 28 * 4
    assert minimize(run.zdd, run.root, [1] * len(T.direct_sum(T.make_puzzle("lad24"), 28, "block").problem.options))[1] == run.count


def test_verbot_aus_der_adresszeile():
    assert P.parse_forbidden("7,3,3,-1") == (3, 7)
    assert P.parse_forbidden("") == ()
    spec = P.SETTING_SPECS["e5_forbid"]
    assert P.parse_value(spec, "a,b") is None and P.parse_value(spec, "5,1") == [1, 5]
    assert P.url_value([3, 7]) == "3,7"


def test_ungueltige_werte_aus_der_adresszeile():
    assert P.parse_value(P.SETTING_SPECS["e2"], "gibtsnicht") is None
    assert P.parse_value(P.SETTING_SPECS["e3_k"], "99") == 8 and P.parse_value(P.SETTING_SPECS["e3_k"], "-3") == 1
    assert P.parse_value(P.SETTING_SPECS["e3_seed"], "x") is None
