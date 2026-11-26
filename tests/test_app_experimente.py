"""AppTest je Experiment: jede Aufgabe, beide Regeln, jeder Schlüssel, Verbote, Permalink, PDF; keine Fehlermeldung."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import umk_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**query) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for key, value in query.items():
        at.query_params[key] = value
    at.run()
    _check(at)
    return at


def _check(at):
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def _texts(at):
    return [e.value for kind in (at.success, at.info, at.warning) for e in kind]


@pytest.mark.parametrize("key", C.E1_TASKS)
def test_experiment_1_alle_aufgaben_erster_und_letzter_schritt(key):
    at = _app()
    for rule in C.RULE_LABELS:
        at.selectbox(key="e1").set_value(key)
        at.radio(key="e1_rule").set_value(rule)
        at.run()
        _check(at)
        at.slider(key="e1_step").set_value(int(at.slider(key="e1_step").max)).run()
        _check(at)
        assert any(C.TASK_LABELS[key] in t for t in _texts(at))


@pytest.mark.parametrize("key", C.E2_TASKS)
def test_experiment_2_jede_aufgabe_und_regel(key):
    at = _app()
    for rule in C.RULE_LABELS:
        at.selectbox(key="e2").set_value(key)
        at.radio(key="e2_rule").set_value(rule)
        at.run()
        _check(at)
        assert any(C.TASK_LABELS[key] in t and "Knoten" in t for t in _texts(at))


def test_experiment_2_jede_merkregel():
    at = _app()
    for store in C.STORE_LABELS:
        at.selectbox(key="e2_store").set_value(store).run()
        _check(at)
        assert any(f"Gewählt „{C.STORE_LABELS[store]}“" in m.value for m in at.markdown)


def test_experiment_3_alle_bretter_regeln_und_teile():
    at = _app()
    for board in C.E3_BOARDS:
        for rule in C.RULE_LABELS:
            at.selectbox(key="e3_board").set_value(board)
            at.radio(key="e3_rule").set_value(rule)
            at.run()
            _check(at)
    for k in (C.E3_K_MIN, C.E3_K_MAX):
        at.slider(key="e3_k").set_value(k).run()
        _check(at)


def test_experiment_3_zufalls_seed_button():
    at = _app()
    before = at.number_input(key="e3_seed").value
    at.button(key="seed_button").click().run()
    _check(at)
    after = at.number_input(key="e3_seed").value
    assert 0 <= after <= C.SEED_MAX
    assert any(f"Zufalls-Seed {int(after)}" in m.value for m in at.markdown), (before, after)


@pytest.mark.parametrize("key", C.E4_TASKS)
def test_experiment_4_jede_aufgabe_regel_und_schluessel(key):
    at = _app()
    for rule in C.RULE_LABELS:
        for mode in C.KEY_LABELS:
            at.selectbox(key="e4").set_value(key)
            at.radio(key="e4_rule").set_value(rule)
            at.radio(key="e4_key").set_value(mode)
            at.run()
            _check(at)
            assert any(C.TASK_LABELS[key] in t for t in _texts(at))


@pytest.mark.parametrize("key", C.E5_TASKS)
def test_experiment_5_verbote_ziehen_und_alles_verbieten(key):
    at = _app()
    at.selectbox(key="e5").set_value(key).run()
    _check(at)
    at.multiselect(key="e5_forbid").set_value([0, 3]).run()
    _check(at)
    at.button(key="draw_button").click().run()
    _check(at)
    n_options = len(at.multiselect(key="e5_forbid").options)
    at.multiselect(key="e5_forbid").set_value(list(range(min(n_options, 30)))).run()
    _check(at)
    assert any("keine Lösung mehr" in t or "bleiben" in t for t in _texts(at))


def test_experiment_5_aufgabenwechsel_loescht_verbote():
    at = _app()
    at.multiselect(key="e5_forbid").set_value([1]).run()
    at.selectbox(key="e5").set_value("q8").run()
    _check(at)
    assert at.multiselect(key="e5_forbid").value == []


def test_permalink_wird_uebernommen_und_begrenzt():
    at = _app(aufgabe="mut66", teile="99", verbot="2,500", haeufig="dom66", schritt="9999", merken="falsch")
    assert at.selectbox(key="e2").value == "mut66" and at.slider(key="e3_k").value == C.E3_K_MAX
    assert at.multiselect(key="e5_forbid").value == [2]          # 500 gibt es bei 60 Optionen nicht
    assert at.selectbox(key="e2_store").value == "all"
    assert at.slider(key="e1_step").value == at.slider(key="e1_step").max


def test_pdf_erst_auf_klick():
    at = _app()
    assert not at.get("download_button")
    at.button(key="pdf_button").click().run()
    _check(at)
    assert at.get("download_button")


def test_je_formelblock_eine_abgesetzte_gleichung():
    at = _app()
    text = " ".join(m.value for m in at.markdown)
    assert "$$" in text
    for block in [m.value for m in at.markdown if "$$" in m.value]:
        assert block.count("$$") == 2                         # je Block genau eine abgesetzte Gleichung
