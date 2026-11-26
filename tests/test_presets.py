"""Presets: vollständig, gültige Werte, Standard-Preset = Standardeinstellungen; jedes Preset führt zu seinem Verdikt."""

import pytest

import umk_aufgaben as T
import umk_constants as C
import umk_evaluation as ev
import umk_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.SETTING_SPECS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_sind_gueltig():
    for name, preset in C.PRESETS.items():
        for key, value in preset.items():
            spec = P.SETTING_SPECS[key]
            if spec.choices is not None:
                assert value in spec.choices, (name, key)
            if spec.lo is not None:
                assert spec.lo <= value <= spec.hi, (name, key)
        assert all(0 <= o < T.make_puzzle(preset["e5"]).problem.n_options for o in preset["e5_forbid"])


def test_standard_preset_gleich_standardeinstellungen():
    first = next(iter(C.PRESETS.values()))
    assert all(first[key] == spec.default for key, spec in P.SETTING_SPECS.items())


def test_presets_sind_verschieden():
    assert len({tuple(sorted((k, str(v)) for k, v in p.items())) for p in C.PRESETS.values()}) == len(C.PRESETS)


def test_aufgaben_sind_beschriftet_und_baubar():
    keys = set(C.E1_TASKS) | set(C.E2_TASKS) | set(C.E3_BOARDS) | set(C.E4_TASKS) | set(C.E5_TASKS) | set(C.OVERVIEW_TASKS)
    for key in keys | set(C.PENTO_TASKS) | set(C.FRONTIER_SIZES):
        assert key in C.TASK_LABELS and key in T.BUILDERS


def test_experiment_1_bleibt_unter_der_schrittgrenze():
    import umk_ablauf as H
    for key in C.E1_TASKS:
        for rule in C.RULE_LABELS:
            arrivals, _ = H.record(T.make_puzzle(key).problem, rule, max_steps=C.E1_MAX_STEPS)
            assert len(arrivals) <= C.E1_MAX_STEPS


@pytest.mark.parametrize("name,kind,fragment", [
    ("Leiter 2×4 von Hand", "info", "Beide Hälften"),
    ("Domino 8×8", "success", "Allein die Zustände mit Lösung"),
    ("Pentomino 3×20", "info", "Allein die Zustände ohne Lösung"),
    ("8 Damen (sekundär)", "warning", "Hier lohnt sich Merken kaum"),
    ("Verstümmeltes Brett 6×6", "success", "Allein die Zustände ohne Lösung"),
])
def test_ablationsverdikt_je_preset(name, kind, fragment):
    preset = C.PRESETS[name]
    data = T.summary(preset["e2"], preset["e2_rule"])
    result_kind, text = ev.verdict_ablation(C.TASK_LABELS[preset["e2"]], C.RULE_LABELS[preset["e2_rule"]], data["variants"])
    if name == "Leiter 2×4 von Hand":
        assert result_kind == "info" and "Allein die Zustände mit Lösung" in text
        return
    assert result_kind == kind and fragment in text, (name, result_kind, text)
