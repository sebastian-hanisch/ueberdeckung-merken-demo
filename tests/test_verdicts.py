"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier."""

import umk_evaluation as ev


def variants(plain, dead, alive, full, states=(0, 0), hits=1):
    total, dead_states = states
    return {"none": [plain, 0, 0, 0], "dead": [dead, dead_states, dead_states, 0],
            "alive": [alive, total - dead_states, 0, 0], "all": [full, total, dead_states, hits]}


def test_zahlformate():
    assert ev.fmt_int(1625066) == "1 625 066" and ev.fmt_pct(0.247) == "24,7 %"
    assert ev.fmt_number(805.5) == "805,5" and ev.fmt_number(25707.0) == "25 707"
    assert ev.fmt_big(10 ** 30) == "eine Zahl mit 31 Stellen"
    assert ev.fmt_share_saved(0.99999) == "über 99,9 %" and ev.fmt_share_saved(1.0) == "100,0 %"
    assert ev.fmt_per_state(30793.4) == "30 793" and ev.fmt_per_state(5.43) == "5,4" and ev.fmt_per_state(0.0018) == "0,002"


def test_wiederholung_ohne_treffer_ist_nur_hinweis():
    kind, text = ev.verdict_repeat("Leiter 2×2", "kleinste Liste", 4, 4, 3, 0, 0)
    assert kind == "info" and "Kein Zustand wird zweimal erreicht" in text and "3 Zustände" in text


def test_wiederholung_mit_treffern():
    kind, text = ev.verdict_repeat("Leiter 2×4", "kleinstes offenes Item", 15, 10, 7, 2, 2)
    assert kind == "success" and "ohne Gedächtnis 15 gesetzte Optionen, mit 10" in text
    assert "7 gespeicherten Zuständen" in text and "2 gespeicherte Zustände werden noch einmal erreicht (2 Treffer)" in text
    assert "1 gespeicherter Zustand wird noch einmal erreicht" in ev.verdict_repeat("x", "y", 8, 7, 5, 1, 1)[1]


def test_welche_haelfte_spart():
    assert ev.saving_parts(variants(100, 100, 100, 100)) == "none"
    assert ev.saving_parts(variants(100, 100, 40, 40)) == "alive"
    assert ev.saving_parts(variants(100, 40, 100, 40)) == "dead"
    assert ev.saving_parts(variants(100, 80, 90, 70)) == "both"


def test_ampel_schwellen_sind_inklusive():
    assert ev.verdict_ablation("A", "r", variants(100, 100, 50, 50, (10, 0)))[0] == "success"     # genau 50 %
    assert ev.verdict_ablation("A", "r", variants(100, 100, 51, 51, (10, 0)))[0] == "info"
    assert ev.verdict_ablation("A", "r", variants(100, 100, 90, 90, (10, 0)))[0] == "info"        # genau 10 %
    kind, text = ev.verdict_ablation("A", "r", variants(100, 100, 91, 91, (10, 0)))
    assert kind == "warning" and "Hier lohnt sich Merken kaum" in text


def test_ohne_wirkung_wird_keine_wirkung_gemeldet():
    kind, text = ev.verdict_ablation("A", "r", variants(944, 944, 944, 944, (12, 0)))
    assert kind == "warning" and "Merken spart nichts" in text and "944 Knoten mit und ohne" in text and "12 Zustände" in text


def test_zahlen_im_ablationsverdikt():
    kind, text = ev.verdict_ablation("Brett", "kleinste Liste", variants(944, 169, 944, 169, (143, 143)))
    assert kind == "success" and "169 statt 944 Knoten (82,1 % weniger)" in text
    assert "143 gespeicherte Zustände, davon 143 ohne Lösung (100,0 %)" in text and "5,4 ersparte Knoten" in text
    assert "Allein die Zustände ohne Lösung" in text
    alive = ev.verdict_ablation("A", "r", variants(100, 100, 40, 40, (10, 0)))[1]
    assert "Allein die Zustände mit Lösung sparen" in alive
    both = ev.verdict_ablation("A", "r", variants(100, 80, 90, 70, (10, 5)))[1]
    assert "nur Zustände ohne Lösung 20 Knoten, nur Zustände mit Lösung 10" in both


def test_satz_zur_gewaehlten_merkregel():
    v = variants(944, 169, 944, 169, (143, 143), hits=27)
    assert ev.verdict_mode("nichts", v, "none") == "Gewählt „nichts“: 944 Knoten, kein Speicher."
    assert "kein Knoten gespart" in ev.verdict_mode("alive", v, "alive")
    assert "775 Knoten gespart" in ev.verdict_mode("alle", v, "all") and "27 Treffer" in ev.verdict_mode("alle", v, "all")


def stats(low, median, high, aborts):
    return {"min": low, "median": median, "max": high, "aborts": aborts, "runs": 20, "limit": 200000}


def test_nummerierung():
    kind, text = ev.verdict_numbering("B", "r", 1693, stats(None, None, None, 20))
    assert kind == "warning" and "alle 20 Läufe" in text and "200 000" in text
    kind, text = ev.verdict_numbering("B", "r", 1627, stats(11724, 25707.0, 48723, 0))
    assert kind == "warning" and "**25 707** (11 724 bis 48 723), das 15,8-Fache" in text
    assert ev.verdict_numbering("B", "r", 100, stats(100, 199.0, 300, 0))[0] == "info"       # unter dem Doppelten
    assert ev.verdict_numbering("B", "r", 100, stats(100, 200.0, 300, 0))[0] == "warning"    # genau das Doppelte
    kind, text = ev.verdict_numbering("B", "r", 100, stats(150, None, None, 11))
    assert kind == "warning" and "Median von 20 Läufen über 200 000" in text and "(11 Abbrüche)" in text
    kind, text = ev.verdict_numbering("B", "r", 100, stats(150, 300.0, None, 3))
    assert "über 200 000 (3 Abbrüche)" in text


def test_eigener_zufalls_seed():
    assert "Abbruch bei 200 000" in ev.verdict_seed(5, None, 200000, 100)
    assert "423 gespeicherte Zustände (1,7-fach)" in ev.verdict_seed(100, 423, 200000, 255)


def test_unabhaengige_teile():
    row = lambda s: {"states": s, "nodes": 2 * s, "plain": 10 * s}
    one = {(l, r): row(7) for l in ("block", "interleaved") for r in ("smallest", "first")}
    assert ev.verdict_sum(1, one)[0] == "info"
    eight = {("block", "smallest"): row(56), ("interleaved", "smallest"): row(4339), ("block", "first"): row(56),
             ("interleaved", "first"): row(5630)}
    kind, text = ev.verdict_sum(8, eight)
    assert kind == "warning" and "56 gespeicherte Zustände" in text and "verschränkt 4 339" in text and "5 630" in text
    same = {**eight, ("interleaved", "smallest"): row(56)}
    assert ev.verdict_sum(8, same)[0] == "info"


def zdd_args(**changes):
    values = dict(label="L", rule="first", rule_label="r", solutions=5, zdd_size=10, states=7, dead_states=0, merges=0,
                  has_secondary=False, ordered=True, any_order=True, frontier=None)
    values.update(changes)
    return values


def test_zdd_ohne_loesung():
    kind, text = ev.verdict_zdd(**zdd_args(solutions=0, zdd_size=0, states=143, dead_states=143))
    assert kind == "info" and "⊥" in text and "143 Zustände ohne Lösung" in text


def test_zdd_ordnung_und_zusammenlegen():
    assert "ist geordnet" in ev.verdict_zdd(**zdd_args())[1]
    assert "einer anderen festen Folge" in ev.verdict_zdd(**zdd_args(ordered=False))[1]
    assert "keiner festen Folge" in ev.verdict_zdd(**zdd_args(ordered=False, any_order=False))[1]
    assert "nie etwas zusammen" in ev.verdict_zdd(**zdd_args())[1]
    assert "77-mal" in ev.verdict_zdd(**zdd_args(has_secondary=True, merges=77))[1]
    assert "nichts zusammen" in ev.verdict_zdd(**zdd_args(has_secondary=True))[1]
    assert ev.verdict_zdd(**zdd_args(merges=1))[0] == "error"          # ohne sekundäre Items darf das nie vorkommen


def test_zdd_vergleich_mit_frontier():
    kind, text = ev.verdict_zdd(**zdd_args(zdd_size=2298, frontier=("8×8", 2298)))
    assert kind == "success" and "dieselbe Zahl" in text and "8×8" in text
    assert ev.verdict_zdd(**zdd_args(zdd_size=2299, frontier=("8×8", 2298)))[0] == "error"
    kind, text = ev.verdict_zdd(**zdd_args(rule="smallest", zdd_size=2316, ordered=False, any_order=False,
                                           frontier=("8×8", 2298)))
    assert kind == "info" and "2 298 Knoten" in text and "erst mit der Regel" in text
    # nachgerechnete Zahl (4×8): das Verdikt darf frontier-diagramm nicht als Quelle der Zahl ausgeben
    for changes in (dict(zdd_size=680), dict(rule="smallest", zdd_size=700, ordered=False, any_order=False)):
        text = ev.verdict_zdd(**zdd_args(frontier=("4×8", 680), frontier_recomputed=True, **changes))[1]
        assert "680 Knoten" in text and "nachgerechnet" in text and "nennt für das Brett" not in text


def test_ohne_neue_suche():
    kind, text = ev.verdict_reuse("B", "Steinlage", 12988816, 12988816, 0, 0.1698, 0.5)
    assert kind == "success" and "17,0 % bis 50,0 % aller 12 988 816" in text
    kind, text = ev.verdict_reuse("B", "Steinlage", 36, 12, 2, 0.1, 0.5)
    assert kind == "info" and "ohne 2 verbotene Optionen bleiben **12** von 36" in text
    kind, text = ev.verdict_reuse("B", "Steinlage", 36, 0, 1, 0.1, 0.5)
    assert kind == "warning" and "keine Lösung mehr" in text and "1 verbotene Option" in text
