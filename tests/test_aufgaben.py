"""Aufgabenbauer, Statistik, Schritt-Aufzeichnung und die Läufe, die App und Tabellen benutzen."""

import subprocess
import sys
from pathlib import Path

import pytest

import umk_ablauf as H
import umk_aufgaben as T
from umk_core import solve

ROOT = Path(__file__).resolve().parent.parent


def test_groessen_der_aufgaben():
    sizes = {k: (T.make_puzzle(k).problem.n_items, T.make_puzzle(k).problem.n_options)
             for k in ("lad24", "dom88", "mut66", "latin5", "k18", "p320")}
    assert sizes == {"lad24": (8, 10), "dom88": (64, 112), "mut66": (34, 56), "latin5": (75, 125), "k18": (18, 153),
                     "p320": (72, 1182)}


def test_h1_optionsfolge_spaltenweise(h1):
    """Felder spaltenweise; je Feld erst nach unten, dann nach rechts (Feldnummern hier ab 1)."""
    assert [tuple(i + 1 for i in o) for o in h1.options] == [(1, 2), (1, 3), (2, 4), (3, 4), (3, 5), (4, 6), (5, 6), (5, 7),
                                                             (6, 8), (7, 8)]


def test_lateinisches_quadrat_kleinste_ordnungen():
    assert [solve(T.latin(n).problem).solutions for n in (1, 2, 3)] == [1, 2, 12]


def test_unabhaengige_teile_von_hand():
    base = T.make_puzzle("lad22")                      # Felder 0..3; Optionen {0,1}, {0,2}, {1,3}, {2,3}
    block = T.direct_sum(base, 2, "block").problem
    assert block.options == ((0, 1), (0, 2), (1, 3), (2, 3), (4, 5), (4, 6), (5, 7), (6, 7))
    inter = T.direct_sum(base, 2, "interleaved").problem
    assert inter.options == ((0, 2), (0, 4), (2, 6), (4, 6), (1, 3), (1, 5), (3, 7), (5, 7))
    assert solve(block).solutions == solve(inter).solutions == 4
    with pytest.raises(ValueError):
        T.direct_sum(base, 2, "zickzack")


def test_neunummerierung_behaelt_loesungen_und_zeichnet_richtig():
    puzzle = T.make_puzzle("dom44")
    mixed = T.renumbered(puzzle, 5)
    assert sorted(mixed.cells) == sorted(puzzle.cells) and mixed.cells != puzzle.cells
    assert solve(mixed.problem).solutions == 36
    # jede Option belegt weiter dieselben Felder
    before = sorted(sorted(puzzle.cells[i] for i in o) for o in puzzle.problem.options)
    after = sorted(sorted(mixed.cells[i] for i in o) for o in mixed.problem.options)
    assert before == after
    with pytest.raises(ValueError):
        T.renumbered(T.make_puzzle("q6"), 1)


def test_gleicher_zufalls_seed_in_zwei_prozessen():
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import umk_aufgaben as T; "
            "print(T.numbering_run('dom66', 'smallest', 104, 200000)['states'])")
    outputs = set()
    for hash_seed in ("1", "2"):
        out = subprocess.run([sys.executable, "-c", code, str(ROOT)], capture_output=True, text=True, check=True,
                             env={**__import__("os").environ, "PYTHONHASHSEED": hash_seed}).stdout.strip()
        outputs.add(out)
    assert outputs == {str(T.numbering_run("dom66", "smallest", 104, 200_000)["states"])}


def test_statistik_von_hand():
    stats = T.numbering_statistics([10, 40, 20, 30], 100)
    assert (stats["min"], stats["median"], stats["max"], stats["aborts"], stats["runs"]) == (10, 25.0, 40, 0, 4)
    aborted = T.numbering_statistics([10, None, None, None], 100)
    assert (aborted["min"], aborted["median"], aborted["max"], aborted["aborts"]) == (10, None, None, 3)
    none = T.numbering_statistics([None, None], 100)
    assert (none["min"], none["median"], none["aborts"]) == (None, None, 2)


def test_abbruch_beim_budget():
    run = T.numbering_run("dom88", "first", 100, 500)
    assert run["states"] is None and run["nodes"] is None


def test_zusammenfassung_h1():
    s = T.summary("lad24", "first")
    assert s["solutions"] == 5 and s["variants"] == {"none": [15, 0, 0, 0], "dead": [15, 0, 0, 0], "alive": [10, 7, 0, 2],
                                                     "all": [10, 7, 0, 2]}
    assert (s["zdd"], s["merges"], s["ordered"], s["list_entries"]) == (10, 0, True, 20)


def test_schritte_h1():
    arrivals, result = H.record(T.make_puzzle("lad24").problem, "first")
    assert len(arrivals) == result.nodes + 1 == 11
    assert [a.kind for a in arrivals].count(H.ARRIVAL_HIT) == 2 and H.repeated_states(arrivals) == 2
    last = arrivals[-1]
    assert last.nodes == 10 and len(last.table) == 7 and all(r.count is not None for r in last.table)
    assert arrivals[0].table[0].count is None                      # die Wurzel wird am Anfang noch durchsucht
    assert last.table[0].count == 5


def test_schritt_obergrenze():
    with pytest.raises(ValueError):
        H.record(T.make_puzzle("lad24").problem, "first", max_steps=3)


def test_anteile_aus_dem_zdd():
    puzzle, run = T.zdd_run("lad24", "first")
    assert T.option_shares(run, 10) == (5, [3, 2, 2, 2, 1, 1, 2, 2, 2, 3])
    assert T.option_shares(run, 10, {3})[0] == 3
