"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Buttons. Die Regler stehen bei den
Experimenten; die Presets setzen sie alle."""

import random
from dataclasses import dataclass

import streamlit as st

import umk_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


def _choice(url_param, key, choices):
    return SettingSpec(url_param, str, C.PRESETS["Leiter 2×4 von Hand"][key], choices=tuple(choices))


def parse_forbidden(raw: str) -> tuple[int, ...]:
    """„3,7“ aus der Adresszeile -> (3, 7); Optionsnummern ab 0, aufsteigend, ohne Doppelte."""
    values = sorted({int(part) for part in str(raw).split(",") if part.strip() != ""})
    return tuple(v for v in values if v >= 0)


SETTING_SPECS = {
    "e1": _choice("a", "e1", C.E1_TASKS),
    "e1_rule": _choice("regel1", "e1_rule", C.RULE_LABELS),
    "e1_step": SettingSpec("schritt", int, 1, 1, C.E1_MAX_STEPS),
    "e2": _choice("aufgabe", "e2", C.E2_TASKS),
    "e2_rule": _choice("regel2", "e2_rule", C.RULE_LABELS),
    "e2_store": _choice("merken", "e2_store", C.STORE_LABELS),
    "e3_board": _choice("brett", "e3_board", C.E3_BOARDS),
    "e3_rule": _choice("regel3", "e3_rule", C.RULE_LABELS),
    "e3_seed": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "e3_k": SettingSpec("teile", int, C.DEFAULT_K, C.E3_K_MIN, C.E3_K_MAX),
    "e4": _choice("zdd", "e4", C.E4_TASKS),
    "e4_rule": _choice("regel4", "e4_rule", C.RULE_LABELS),
    "e4_key": _choice("schluessel", "e4_key", C.KEY_LABELS),
    "e5": _choice("haeufig", "e5", C.E5_TASKS),
    "e5_forbid": SettingSpec("verbot", parse_forbidden, ()),
    "e5_seed": SettingSpec("zug", int, 7, 0, C.SEED_MAX),
}
PRESET_KEYS = {key: key for key in SETTING_SPECS}


def default_value(spec: SettingSpec):
    return list(spec.default) if isinstance(spec.default, tuple) else spec.default


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = default_value(spec)


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse_value(spec: SettingSpec, raw):
    """Ein Wert aus der Adresszeile: umgewandelt, auf die Grenzen begrenzt; ungültig -> None."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None and value not in spec.choices:
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return list(value) if isinstance(value, tuple) else value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def url_value(value) -> str:
    return ",".join(str(v) for v in value) if isinstance(value, (list, tuple)) else str(value)


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = url_value(value)
    except Exception:
        pass


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            value = C.PRESETS[name][key]
            st.session_state[state_key] = list(value) if isinstance(value, tuple) else value


def _same(a, b) -> bool:
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        return list(a) == list(b)
    return a == b


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            _same(st.session_state.get(state_key, spec.default), preset.get(preset_key_of.get(state_key), spec.default))
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel in alle Experimente laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def reset_step():
    """Beim Wechsel der Aufgabe oder Regel in Experiment 1 beginnt der Ablauf von vorn."""
    st.session_state["e1_step"] = 1


def reset_forbidden():
    """Beim Wechsel der Aufgabe in Experiment 5 gelten die Verbote nicht mehr (die Optionen sind andere)."""
    st.session_state["e5_forbid"] = []


def randomize_seed():
    st.session_state["e3_seed"] = random.randint(0, C.SEED_MAX)


def randomize_draw():
    st.session_state["e5_seed"] = random.randint(0, C.SEED_MAX)
