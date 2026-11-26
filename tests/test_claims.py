"""Jede Zahl der README (und die Befundsätze der App) wird hier nachgerechnet. Kleine und mittlere Läufe werden neu gerechnet;
die größten (5×12, 6×10, 12 Damen mit fester Folge, die 20 Nummerierungen) kommen aus umk_tabellen.json, die
`tools/umk_make_tables.py --check` neu rechnet; hier stehen dazu Stichproben mit neu gerechneten Läufen. Alle Werte sind
ganzzahlige Zählungen und auf jeder Plattform gleich."""

import json
from pathlib import Path

import pytest

import umk_aufgaben as T
import umk_constants as C
from umk_instanzen import domino
from umk_memo import ablation, memo_search
from umk_zdd import is_ordered, option_order_key, some_order_exists

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
TABLES = json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))
_CACHE: dict = {}


def summary(key, rule="smallest"):
    if (key, rule) not in _CACHE:
        _CACHE[(key, rule)] = T.summary(key, rule)
    return _CACHE[(key, rule)]


def frozen(key, rule="smallest"):
    return TABLES["runs"][f"{key}:{rule}"]


def fmt(n):
    return f"{n:,}".replace(",", " ")


# --------------------------------------------------------------------------------------- welche Hälfte spart?

ABLATION = {   # Knoten, gespeicherte Zustände für nichts / nur ohne Lösung / nur mit Lösung / alle
    "dom66": ((25694, 0), (25694, 0), (363, 255), (363, 255)),
    "latin5": ((1701925, 0), (1701925, 0), (104080, 72941), (104080, 72941)),
    "p320": ((21802, 0), (18711, 17974), (21802, 22), (18711, 17996)),
    "mut66": ((944, 0), (169, 143), (944, 0), (169, 143)),
    "q8": ((1198, 0), (1196, 645), (1198, 453), (1196, 1098)),
    "q10": ((16447, 0), (16417, 11366), (16382, 4226), (16352, 15592)),
}


@pytest.mark.parametrize("key", list(ABLATION))
def test_tabelle_welche_haelfte_spart(key):
    v = summary(key)["variants"]
    got = tuple((v[m][0], v[m][1]) for m in ("none", "dead", "alive", "all"))
    assert got == ABLATION[key]


def test_damen_ersparnis_je_haelfte():
    saved = [(summary(k)['variants']['none'][0] - summary(k)['variants'][m][0]) for k in ('q8', 'q10') for m in ('dead', 'alive')]
    assert saved == [2, 0, 30, 65]


def test_verstuemmeltes_brett_leeres_zdd():
    s = summary("mut66")
    assert s["zdd"] == 0 and s["solutions"] == 0 and s["variants"]["all"][1] == 143


# -------------------------------------------------------------------------------------------- was gespeichert wird

STORED = {   # Lösungen, Knoten ohne, mit, Zustände, davon ohne Lösung, ZDD, Listeneinträge
    "dom88": (12988816, 50102175, 2316, 1627, 0, 2316, 415642112),
    "latin5": (161280, 1701925, 104080, 72941, 0, 104080, 4032000),
    "k18": (34459425, 83070857, 30510, 4180, 0, 30510, 310134825),
    "p320": (2, 21802, 18711, 17996, 17974, 23, 24),
    "p610": (2339, 1625066, 1223129, 1145293, 1135358, 12049, 28068),
    "q8": (92, 1198, 1196, 1098, 645, 467, 736),
    "q12": (14200, 327812, 324674, 309870, 224708, 72414, 170400),
}


def row(s):
    v = s["variants"]
    return (s["solutions"], v["none"][0], v["all"][0], v["all"][1], v["all"][2], s["zdd"], s["list_entries"])


@pytest.mark.parametrize("key", [k for k in STORED if k != "p610"])
def test_tabelle_was_gespeichert_wird(key):
    assert row(summary(key)) == STORED[key]


def test_vorgerechnetes_sechs_mal_zehn_und_anteile():
    s = frozen("p610")
    assert row(s) == STORED["p610"]
    assert round(100 * 1135358 / 1145293, 1) == 99.1
    assert round(100 * (1625066 - 1223129) / 1625066, 1) == 24.7                       # „ein Viertel“
    assert round(28068 / 12049, 1) == 2.3
    assert round(100 * (327812 - 324674) / 327812, 1) == 1.0                           # 12 Damen


@pytest.mark.parametrize("key,rule", [("p320", "smallest"), ("dom88", "smallest"), ("q10", "smallest")])
def test_vorgerechnet_stimmt_mit_neu_gerechnet_stichprobe(key, rule):
    if f"{key}:{rule}" in TABLES["runs"]:
        assert frozen(key, rule) == json.loads(json.dumps(summary(key, rule)))


def test_paarungen_zustaende():
    assert [(summary(k)["solutions"], summary(k)["variants"]["all"][1]) for k in ("k10", "k14", "k18")] == \
           [(945, 88), (135135, 609), (34459425, 4180)]


def test_domino_zustaende_ohne_loesung():
    dead = lambda key, rule="smallest": summary(key, rule)["variants"]["all"][2]
    assert [dead(k) for k in ("lad24", "dom44", "dom66", "dom82", "dom84", "dom88")] == [0] * 6
    assert [dead(k) for k in ("dom108", "dom1010", "dom1212")] == [11, 11, 184]
    assert dead("dom44", "first") == 2


def test_domino_schwelle_haengt_an_form_und_nummerierung():
    """Beide Seiten 2 bis 8: 40 Bretter mit gerader Fläche ohne tote Zustände; bei längeren Seiten hängt es an der Form."""
    def tot(rows, cols):
        return memo_search(domino(rows, cols).problem, "smallest", build_zdd=False).dead_states

    kurz = [(r, c) for r in range(2, 9) for c in range(2, 9) if r * c % 2 == 0]
    assert len(kurz) == 40 and not any(tot(r, c) for r, c in kurz)
    assert [tot(10, 5), tot(10, 8), tot(10, 10), tot(12, 12), tot(8, 10)] == [11, 11, 11, 184, 0]
    assert "keines der 40 vollen Bretter mit beiden Seiten von 2 bis 8" in README
    assert "(10×5: 11, 10×8 und 10×10: je 11, 12×12: 184; beim 8×10 dagegen 0)" in README


# ---------------------------------------------------------------------------------------------------- Pentominos

PENTO = {  # ohne (kleinste, fest), mit (kleinste, fest), Zustände (kleinste, fest)
    "p320": ((21802, 39046), (18711, 15100), (17996, 12790)),
    "p415": ((380445, 834419), (277506, 198572), (262620, 146985)),
    "p512": ((871975, 3791680), (598686, 848526), (561052, 604067)),
    "p610": ((1625066, 11892061), (1223129, 3421542), (1145293, 2393732)),
}


@pytest.mark.parametrize("key", list(PENTO))
def test_tabelle_pentominos(key):
    small, first = (frozen(key, r)["variants"] for r in ("smallest", "first"))
    assert (small["none"][0], first["none"][0]) == PENTO[key][0]
    assert (small["all"][0], first["all"][0]) == PENTO[key][1]
    assert (small["all"][1], first["all"][1]) == PENTO[key][2]


@pytest.mark.parametrize("key,rule", [("p320", "first"), ("p415", "smallest"), ("p415", "first")])
def test_pentominos_neu_gerechnet(key, rule):
    assert json.loads(json.dumps(T.summary(key, rule))) == frozen(key, rule)


def test_pentomino_faktoren():
    keys = ("p320", "p415", "p512", "p610")
    assert [round(PENTO[k][0][0] / PENTO[k][1][0], 2) for k in keys] == [1.17, 1.37, 1.46, 1.33]
    assert [round(PENTO[k][0][0] / min(PENTO[k][1]), 2) for k in keys] == [1.44, 1.92, 1.46, 1.33]
    assert [PENTO[k][1][1] < PENTO[k][1][0] for k in keys] == [True, True, False, False]


# ------------------------------------------------------------------------------------------------- Nummerierung

NUMBERING = {  # spaltenweise, Median, kleinster, größter, Abbrüche
    "dom66:smallest": (255, 805.5, 368, 1484, 0),
    "dom66:first": (266, 41283.0, 16299, 167627, 0),
    "dom88:smallest": (1627, 25707.0, 11724, 48723, 0),
    "dom88:first": (1693, None, None, None, 20),
}


@pytest.mark.parametrize("name", list(NUMBERING))
def test_tabelle_nummerierung(name):
    natural, median, low, high, aborts = NUMBERING[name]
    data = TABLES["numbering"][name]
    s = data["stats"]
    assert (data["natural"], s["median"], s["min"], s["max"], s["aborts"]) == (natural, median, low, high, aborts)
    assert s == json.loads(json.dumps(T.numbering_statistics(data["values"], C.E3_LIMIT)))
    assert len(data["values"]) == 20 and TABLES["seeds"] == list(range(100, 120)) and TABLES["limit"] == 200_000


def test_nummerierung_faktoren_und_immer_mehr_als_spaltenweise():
    assert round(805.5 / 255, 1) == 3.2 and round(25707 / 1627, 1) == 15.8 and round(41283 / 266) == 155
    for name in ("dom66:smallest", "dom88:smallest"):
        data = TABLES["numbering"][name]
        assert all(v > data["natural"] for v in data["values"])


@pytest.mark.parametrize("name,seed_index", [("dom66:smallest", 0), ("dom66:smallest", 18), ("dom66:first", 12),
                                             ("dom88:smallest", 1), ("dom88:first", 3)])
def test_nummerierung_stichproben_neu_gerechnet(name, seed_index):
    board, rule = name.split(":")
    got = T.numbering_run(board, rule, C.E3_SEEDS[seed_index], C.E3_LIMIT)["states"]
    assert got == TABLES["numbering"][name]["values"][seed_index]


def test_unabhaengige_teile():
    run = {(k, l, r): T.sum_run(k, l, r) for k in (2, 4, 8) for l in T.SUM_LAYOUTS for r in C.RULE_LABELS}
    assert [run[(k, "block", r)]["states"] for k in (2, 4, 8) for r in C.RULE_LABELS] == [14, 14, 28, 28, 56, 56]
    assert [run[(k, "interleaved", "smallest")]["states"] for k in (2, 4, 8)] == [25, 167, 4339]
    assert [run[(k, "interleaved", "first")]["states"] for k in (2, 4, 8)] == [26, 190, 5630]
    inter, block = run[(8, "interleaved", "smallest")], run[(8, "block", "smallest")]
    assert (inter["plain"], inter["nodes"], block["plain"], block["nodes"]) == (1562241, 5873, 1464840, 80)


# --------------------------------------------------------------------------------------------------------- ZDD

SAME = {  # fest: Knoten, Zustände, ZDD; kleinste Liste: Knoten, Zustände, ZDD
    "dom82": ((120, 87, 120), (23, 16, 23)),
    "dom44": ((50, 35, 48), (47, 33, 47)),
    "dom66": ((389, 266, 363), (363, 255, 363)),
    "dom84": ((826, 574, 680), (528, 376, 528)),
    "dom88": ((2504, 1693, 2298), (2316, 1627, 2316)),
    "dom108": ((10696, 7211, 9385), (9458, 6695, 9447)),
    "dom1010": ((14476, 9731, 13159), (13561, 9539, 13550)),
}


@pytest.mark.parametrize("key", list(SAME))
def test_tabelle_frontier(key):
    for rule, expected in zip(("first", "smallest"), SAME[key]):
        s = summary(key, rule)
        assert (s["variants"]["all"][0], s["variants"]["all"][1], s["zdd"]) == expected
    assert summary(key, "first")["zdd"] == C.FRONTIER_SIZES[key][1] and summary(key, "first")["ordered"]


@pytest.mark.parametrize("key,exists", [("dom44", False), ("dom66", False), ("dom84", False), ("dom88", False),
                                        ("dom108", False), ("dom1010", False), ("q8", False), ("q10", False),
                                        ("lad24", True), ("dom82", True), ("p320", True), ("q6", True)])
def test_kleinste_liste_ordnung(key, exists):
    puzzle, run = T.zdd_run(key, "smallest")
    assert some_order_exists(run.zdd, run.root) is exists
    if not exists:
        assert not is_ordered(run.zdd, run.root, option_order_key(puzzle.problem))


@pytest.mark.parametrize("n,covered,options,zdd,merges_covered,merges_options", [
    ("q8", 1098, 971, 467, 77, 5), ("q10", 15592, 13572, 4035, 913, 81), ("q12", 309870, 253831, 72414, 26917, 3685)])
def test_zweiter_schluessel(n, covered, options, zdd, merges_covered, merges_options):
    a = T.zdd_run(n, "smallest", "covered")[1]
    b = T.zdd_run(n, "smallest", "options")[1]
    assert (a.states, b.states, a.zdd.size, b.zdd.size, a.zdd.merges, b.zdd.merges) == \
           (covered, options, zdd, zdd, merges_covered, merges_options)
    if n == "q12":
        assert (a.nodes, b.nodes) == (324674, 288638) and round(100 * (a.nodes - b.nodes) / a.nodes, 1) == 11.1


# ------------------------------------------------------------------------------------------------ ohne neue Suche

@pytest.mark.parametrize("key,low,high,solutions", [("dom88", 17.0, 50.0, 12988816), ("q8", 4.3, 19.6, 92)])
def test_haeufigkeiten(key, low, high, solutions):
    puzzle, run = T.zdd_run(key, "smallest")
    total, per = T.option_shares(run, puzzle.problem.n_options)
    assert total == solutions
    assert (round(100 * min(per) / total, 1), round(100 * max(per) / total, 1)) == (low, high)


def test_leiter_2x4_wie_in_der_readme():
    run = memo_search(T.make_puzzle("lad24").problem, "first")
    assert (run.plain_nodes, run.nodes, run.states, run.hits, run.zdd.size) == (15, 10, 7, 2, 10)
    assert ablation(run)["alive"].nodes == 10


@pytest.mark.parametrize("number", [
    12988816, 2316, 50102175, 1627, 1145293, 1625066, 1223129, 309870, 324674, 327812, 415642112, 4032000, 310134825,
    1135358, 224708, 28068, 12049, 170400, 3421542, 2393732, 11892061, 25707, 48723, 11724, 167627, 41283, 5630,
    4339, 1562241, 1464840, 5873, 288638, 253831, 26917, 3685, 13572, 13550, 13561, 13159, 14476, 9731, 200000])
def test_zahlen_stehen_in_der_readme(number):
    assert fmt(number) in README


@pytest.mark.parametrize("rule", list(C.RULE_LABELS))
@pytest.mark.parametrize("k", [2, 4])
def test_verschraenkt_entstehen_zustaende_mit_mehreren_angefangenen_teilen(rule, k):
    """„Verschränkt springt die Suche zwischen den Teilen“: nur dort gibt es gespeicherte Zustände, in denen mehrere Kopien
    angefangen, aber nicht fertig sind; blockweise ist immer höchstens eine Kopie angefangen."""
    base = T.make_puzzle("lad24")
    n = base.problem.n_items
    for layout, expect_mixed in (("block", False), ("interleaved", True)):
        run = memo_search(T.direct_sum(base, k, layout).problem, rule)
        mixed = False
        for covered in run.memo:
            started = 0
            for j in range(k):
                items = [j * n + i if layout == "block" else i * k + j for i in range(n)]
                filled = sum(covered >> i & 1 for i in items)
                started += 0 < filled < n
            mixed |= started >= 2
        assert mixed is expect_mixed, layout
