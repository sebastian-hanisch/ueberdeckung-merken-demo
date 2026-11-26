"""Einheiten des Merkspeichers an den Handbeispielen H1 bis H3 (DEMO-PLAYBOOK §1b)."""

import pytest
from conftest import random_problem

import umk_aufgaben as T
from umk_core import State, build_masks, root_state, solve, apply_option
from umk_memo import SOLVED, Variant, ablation, memo_search, saved_per_state, saved_share, should_store, state_key


def test_state_key_belegt_und_optionen(h2):
    masks = build_masks(h2)
    root = root_state(masks)
    after_ax = apply_option(masks, root, 0)                  # {a, x}
    after_ay = apply_option(masks, root, 1)                  # {a, y}
    assert state_key(masks, after_ax) == 0b0101 and state_key(masks, after_ay) == 0b1001
    # beide Restaufgaben: Pflicht-Item b offen, wählbar nur {b}
    assert state_key(masks, after_ax, "options") == state_key(masks, after_ay, "options") == (0b0010, 0b100)
    with pytest.raises(ValueError):
        state_key(masks, State(0, 0), "irgendwas")


@pytest.mark.parametrize("store,solutions,expected", [("all", 0, True), ("all", 3, True), ("none", 0, False),
                                                      ("none", 3, False), ("dead", 0, True), ("dead", 3, False),
                                                      ("alive", 0, False), ("alive", 3, True)])
def test_merkregel(store, solutions, expected):
    assert should_store(store, solutions) is expected


def test_unbekannte_regel_und_unbekannte_merkregel(h1):
    with pytest.raises(ValueError):
        should_store("halb", 1)
    with pytest.raises(ValueError):
        memo_search(h1, store="halb")


@pytest.mark.parametrize("rule", ["smallest", "first"])
def test_h1_von_hand(h1, rule):
    """Ohne Gedächtnis 15 gesetzte Optionen, mit 10; 7 Zustände; {1..4} und {1..6} werden je einmal wieder erreicht."""
    run = memo_search(h1, rule)
    assert (run.count, run.plain_nodes, run.nodes, run.states, run.dead_states, run.hits_alive, run.hits_dead) == \
           (5, 15, 10, 7, 0, 2, 0)
    covered = lambda cells: sum(1 << (c - 1) for c in cells)   # Feldnummern ab 1
    table = {key: entry.count for key, entry in run.memo.items()}
    assert table == {covered([]): 5, covered([1, 2]): 3, covered([1, 3]): 2, covered([1, 2, 3, 4]): 2,
                     covered([1, 2, 3, 5]): 1, covered([1, 2, 3, 4, 5, 6]): 1, covered([1, 2, 3, 4, 5, 7]): 1}
    assert run.zdd.size == 10 and run.zdd.merges == 0


def test_h1_ohne_gedaechtnis_wie_der_kern(h1):
    run = memo_search(h1, "first", store="none")
    assert (run.nodes, run.states, run.hits) == (15, 0, 0) == (solve(h1, "first").nodes, 0, 0)


def test_h2_zwei_zustaende_mit_dem_zweiten_schluessel(h2):
    covered = memo_search(h2, "first")
    assert (covered.count, covered.states, covered.zdd.size, covered.zdd.merges) == (2, 3, 3, 1)
    options = memo_search(h2, "first", key_mode="options")
    assert (options.count, options.states, options.zdd.size, options.zdd.merges, options.hits) == (2, 2, 3, 0, 1)


def test_h3_keine_loesung(h3):
    """Kleinste Liste: b (Länge 1, kleinste Nummer vor c und d); ein Knoten, zwei gemerkte Sackgassen, ZDD ⊥."""
    run = memo_search(h3, "smallest")
    assert (run.count, run.nodes, run.states, run.dead_states, run.zdd.size, run.root) == (0, 1, 2, 2, 0, 0)


def test_loesungsblaetter_werden_nicht_gespeichert(h1):
    run = memo_search(h1)
    assert SOLVED.count == 1 and all(entry is not SOLVED for entry in run.memo.values())


def test_ablation_h1_und_h3_von_hand(h1, h3):
    v = ablation(memo_search(h1, "first"))
    assert v == {"none": Variant(15, 0, 0, 0), "dead": Variant(15, 0, 0, 0), "alive": Variant(10, 7, 0, 2),
                 "all": Variant(10, 7, 0, 2)}
    v3 = ablation(memo_search(h3))
    assert v3 == {"none": Variant(1, 0, 0, 0), "dead": Variant(1, 2, 2, 0), "alive": Variant(1, 0, 0, 0),
                  "all": Variant(1, 2, 2, 0)}
    assert saved_per_state(v, "all") == pytest.approx(5 / 7) and saved_share(v, "all") == pytest.approx(5 / 15)
    assert saved_per_state(v, "none") == 0.0


def test_ablation_braucht_einen_vollstaendigen_lauf(h1):
    with pytest.raises(ValueError):
        ablation(memo_search(h1, store="dead"))
    with pytest.raises(ValueError):
        ablation(memo_search(h1, state_limit=2))


@pytest.mark.parametrize("key", ["lad24", "dom44", "dom66", "dom82", "mut66", "q6", "q8", "latin4", "k10"])
@pytest.mark.parametrize("rule", ["smallest", "first"])
def test_ausgerechnete_merkregeln_gleich_den_gelaufenen_aufgaben_der_app(key, rule):
    problem = T.make_puzzle(key).problem
    variants = ablation(memo_search(problem, rule))
    for mode in ("none", "dead", "alive", "all"):
        real = memo_search(problem, rule, store=mode)
        assert (real.nodes, real.states, real.dead_states, real.hits) == tuple(variants[mode]), (key, rule, mode)


@pytest.mark.parametrize("key_mode", ["covered", "options"])
def test_ausgerechnete_merkregeln_gleich_den_gelaufenen_zufall(key_mode):
    for seed in range(80):
        problem = random_problem(900 + seed)
        rule = "smallest" if seed % 2 else "first"
        variants = ablation(memo_search(problem, rule, key_mode=key_mode))
        for mode in ("none", "dead", "alive", "all"):
            real = memo_search(problem, rule, store=mode, key_mode=key_mode)
            assert (real.nodes, real.states, real.dead_states, real.hits) == tuple(variants[mode]), (seed, rule, mode)


def test_zustandsbudget(h1):
    run = memo_search(h1, state_limit=3)
    assert run.aborted and run.count is None and run.plain_nodes is None and run.zdd is None and run.states == 4
    assert not memo_search(h1, state_limit=7).aborted             # die Grenze gilt inklusive


def test_ohne_zdd_bauen(h1):
    run = memo_search(h1, build_zdd=False)
    assert run.zdd is None and run.count == 5
