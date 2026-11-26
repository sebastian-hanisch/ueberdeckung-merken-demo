"""Zählen mit Gedächtnis: wann sich Merken lohnt - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Fünf Experimente: dieselbe Restaufgabe zweimal, wann sich Merken lohnt (mit den halben Merkspeichern), was die Nummerierung
der Items ausmacht, vom Merkspeicher zum ZDD und Auswertungen ohne neue Suche.
Kern: umk_core.py (Algorithmus X), umk_memo.py (Merkspeicher), umk_zdd.py (ZDD), alles Standardbibliothek.

Lauffähig mit: streamlit run app.py
"""

import json

import streamlit as st

import umk_ablauf as H
import umk_aufgaben as T
import umk_constants as C
import umk_visualization as V
from umk_core import is_exact_cover
from umk_evaluation import (SHARE_STRONG, SHARE_WEAK, fmt_big, fmt_int, fmt_pct, verdict_ablation, verdict_mode,
                            verdict_numbering, verdict_repeat, verdict_reuse, verdict_seed, verdict_sum, verdict_zdd)
from umk_layout import dunkles_design, kopf_css
from umk_pdf_export import build_pdf
from umk_presets import (bounds, init_session_state_defaults, load_permalink_settings, randomize_draw, randomize_seed,
                         reset_forbidden, reset_step, sidebar_presets, sync_query_params)
from umk_rng import SplitMix64
from umk_zdd import counts, is_ordered, option_order_key, shared_nodes, some_order_exists, unrank

st.set_page_config(page_title="Zählen mit Gedächtnis – Sebastian Hanisch", layout="wide")

PLOT = {"config": {"displayModeBar": False}}


@st.cache_data(show_spinner=False)
def tables():
    return json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))


@st.cache_resource(show_spinner=False, max_entries=12)
def repeat_record(key, rule):
    puzzle = T.make_puzzle(key)
    arrivals, result = H.record(puzzle.problem, rule)
    return puzzle, arrivals, result


@st.cache_data(show_spinner=False)
def run_summary(key, rule):
    if (key, rule) in C.E2_FROZEN:
        return tables()["runs"][f"{key}:{rule}"]
    return T.summary(key, rule)


@st.cache_data(show_spinner=False)
def seed_run(board, rule, seed):
    return T.numbering_run(board, rule, seed, C.E3_LIMIT)


@st.cache_data(show_spinner=False)
def sum_rows():
    return [T.sum_run(k, layout, rule, C.E3_SUM_BASE) for k in range(C.E3_K_MIN, C.E3_K_MAX + 1)
            for layout in T.SUM_LAYOUTS for rule in C.RULE_LABELS]


@st.cache_resource(show_spinner=False, max_entries=12)
def zdd_data(key, rule, key_mode):
    puzzle, run = T.zdd_run(key, rule, key_mode)
    facts = {"ordered": is_ordered(run.zdd, run.root, option_order_key(puzzle.problem)),
             "any_order": some_order_exists(run.zdd, run.root), "shared": shared_nodes(run.zdd, run.root),
             "counts": counts(run.zdd)}
    return puzzle, run, facts


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def task_select(label, key, options, **kwargs):
    return st.selectbox(label, options, key=key, format_func=C.TASK_LABELS.__getitem__, **kwargs)


def rule_radio(label, key, **kwargs):
    return st.radio(label, list(C.RULE_LABELS), format_func=C.RULE_LABELS.__getitem__, key=key, horizontal=True, **kwargs)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in umk_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧠 Zählen mit Gedächtnis: wann sich Merken lohnt")
st.markdown(
    """
**Algorithmus X** sucht alle **exakten Überdeckungen**: Auswahlen von Optionen, in denen jedes Ding genau einmal vorkommt,
etwa Dominosteine auf einem Brett. Dabei kann er dieselbe Restaufgabe viele Male durchsuchen. **Merken** heißt: das Ergebnis
jeder Restaufgabe speichern und beim nächsten Mal nachschlagen; aus dem Speicher entsteht ein **ZDD**, ein Diagramm aller
Lösungen. Die Frage dieser Demo ist, **wann das Suche spart und wann es vor allem Speicher kostet**.

Weiter unten: fünf **🔬 Experimente**, der Abschnitt **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische
Formulierung**.
"""
)

with st.expander("So funktioniert das Merken", expanded=True):
    st.markdown(
        """
1. **Algorithmus X:** Sind alle Pflicht-Dinge gedeckt, ist eine Lösung gefunden. Sonst ein offenes Item wählen, jede Option
   seiner Liste nacheinander setzen, alles Kollidierende zudecken, weitersuchen und zurücknehmen. **Items** sind die Dinge,
   **Optionen** die Einzelentscheidungen (so nennt es Knuth; OR-Texte führen Items als **Zeilen** und Optionen als
   **Spalten** einer 0/1-Matrix). **Primäre** Items müssen genau einmal vorkommen, **sekundäre** höchstens einmal.
2. **Zustand:** die Menge der schon belegten Items. Hier bestimmt sie, was noch zu tun ist, egal auf welchem Weg man
   dorthin gekommen ist.
3. **Merken:** Nach dem Durchsuchen eines Zustands speichern, wie viele Lösungen darunter liegen (auch wenn es keine ist).
   Wird der Zustand wieder erreicht (**Treffer**), wird nicht neu gesucht.
4. **ZDD** (zero-suppressed decision diagram): Aus den Zuständen mit Lösung entsteht ein Diagramm aus Ja/Nein-Fragen
   „Option nehmen?“. Jeder Weg zum Ende ⊤ ist eine Lösung.

**Drei Einheiten, nie gegeneinander verrechnet:** **Knoten** = gesetzte Optionen ohne den Start; **gespeicherte Zustände**
= Einträge im Merkspeicher (der Speicherbedarf; wie viele Bytes ein Eintrag braucht, hängt an der Programmiersprache und wird
hier nicht gemessen); **ZDD-Knoten**.
        """
    )
    st.markdown(
        """
| Verfahren in dieser Demo | Was es ist |
|---|---|
| Regel **kleinste Liste** | das offene primäre Item mit den wenigsten wählbaren Optionen, bei Gleichstand die kleinste Nummer |
| Regel **kleinstes offenes Item** | feste Folge: immer das offene primäre Item mit der kleinsten Nummer |
| **Merken** (alle Zustände) | so wird der Kern von DXZ (Nishino u. a. 2017, nur der Abstract gelesen) und von Knuths Algorithmus Z (Vorabheft nicht eingesehen) beschrieben; eigene Fassung |
| **halbe Merkspeicher** | nur Zustände ohne Lösung oder nur Zustände mit Lösung speichern (Experiment 2) |
| **ZDD** | Entscheidungsdiagramm aus den Zuständen mit Lösung; darauf wird gezählt, verboten und gezogen (Experimente 4 und 5) |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.caption("Die Regler stehen direkt bei den Experimenten.")

# --- Experiment 1: dieselbe Restaufgabe zweimal -----------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Dieselbe Teilaufgabe zweimal")
col_task, col_rule = st.columns([1, 2])
with col_task:
    e1 = task_select("Aufgabe", "e1", C.E1_TASKS, on_change=reset_step)
with col_rule:
    e1_rule = rule_radio("Regel", "e1_rule", on_change=reset_step)
puzzle1, arrivals, result1 = repeat_record(e1, e1_rule)
if st.session_state["e1_step"] > len(arrivals):
    st.session_state["e1_step"] = len(arrivals)
step = st.slider("Schritt", 1, len(arrivals), key="e1_step",
                 help="Jeder Schritt ist eine Ankunft der Suche mit Merkspeicher: ein neuer Zustand, ein Treffer oder eine Lösung.")
arrival = arrivals[step - 1]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Knoten ohne Gedächtnis", fmt_int(result1.plain_nodes))
k2.metric("Knoten mit Gedächtnis", fmt_int(result1.nodes))
k3.metric("gespeicherte Zustände", fmt_int(result1.states))
k4.metric("Treffer", fmt_int(result1.hits))
path = ", ".join(f"O{o + 1}" for o in arrival.chosen) or "keine"
if arrival.kind == H.ARRIVAL_SOLUTION:
    what = "Alle Felder sind belegt: **eine Lösung**."
elif arrival.kind == H.ARRIVAL_HIT:
    what = (f"Dieser Zustand ist schon gespeichert: **Treffer**. Der Speicher sagt sofort: "
            f"{arrival.known} Lösung(en) darunter.")
else:
    options = ", ".join(f"O{o + 1}" for o in arrival.options) or "keine"
    what = f"**Neuer Zustand.** Gewählt wird Feld {arrival.item + 1}, Optionen: {options}."
st.markdown(f"**Schritt {arrival.number} von {len(arrivals)}** (bis hier {arrival.nodes} Knoten), gesetzt: {path}. "
            f"Belegt: {V.covered_cells(arrival.covered, puzzle1)}. {what}")
col_board, col_table = st.columns([2, 3])
with col_board:
    st.markdown("**Brett** (Feldnummer = Item-Nummer, spaltenweise)")
    st.plotly_chart(V.build_domino_board(puzzle1, arrival.chosen), width="stretch", key=f"e1_board_{e1}_{e1_rule}_{step}",
                    **PLOT)
with col_table:
    st.markdown("**Zustandstabelle** (in der Reihenfolge des ersten Erreichens)")
    rows = []
    for row in arrival.table:
        marker = "▶ " if row.covered == arrival.covered and arrival.kind != H.ARRIVAL_SOLUTION else ""
        rows.append({"belegte Felder": marker + V.covered_cells(row.covered, puzzle1),
                     "Lösungen darunter": "wird gerade durchsucht" if row.count is None else str(row.count),
                     "Treffer": str(row.hits)})
    st.dataframe(rows, hide_index=True, width="stretch")
repeat_verdict = verdict_repeat(C.TASK_LABELS[e1], C.RULE_LABELS[e1_rule], result1.plain_nodes, result1.nodes, result1.states,
                                result1.hits, H.repeated_states(arrivals))
show(repeat_verdict)
if st.button("PDF mit allen Schritten erstellen", key="pdf_button"):
    kinds = {H.ARRIVAL_NEW: "neuer Zustand", H.ARRIVAL_HIT: "Treffer", H.ARRIVAL_SOLUTION: "Lösung"}
    pdf_rows = [(str(a.number), V.covered_cells(a.covered, puzzle1), kinds[a.kind],
                 " ".join(f"O{o + 1}" for o in a.chosen) or "-") for a in arrivals]
    st.session_state["pdf"] = ((e1, e1_rule), build_pdf("Zählen mit Gedächtnis: die Schritte der Suche",
                                                        f"{C.TASK_LABELS[e1]}, Regel {C.RULE_LABELS[e1_rule]}",
                                                        repeat_verdict[1], pdf_rows))
if st.session_state.get("pdf", (None, None))[0] == (e1, e1_rule):
    st.download_button("PDF herunterladen", st.session_state["pdf"][1], file_name=f"merken-{e1}.pdf", mime="application/pdf",
                       key="pdf_download")

st.markdown("---")

# --- Experiment 2: wann lohnt sich Merken? ----------------------------------------------------------------------------

st.subheader("🔬 Experiment 2 (Kernfrage): Wann lohnt sich Merken?")
st.markdown(
    "Merken spart nur, wenn verschiedene Teilauswahlen dieselben Items belegen. Hier läuft die Suche über ganze Familien von "
    "Aufgaben, und der Merkspeicher darf auch nur zur Hälfte benutzt werden: nur **Zustände ohne Lösung** (Sackgassen) oder "
    "nur **Zustände mit Lösung**."
)
col_task, col_rule, col_store = st.columns([2, 2, 2])
with col_task:
    e2 = task_select("Aufgabe", "e2", C.E2_TASKS)
with col_rule:
    e2_rule = rule_radio("Regel", "e2_rule")
with col_store:
    e2_store = st.selectbox("Merken", list(C.STORE_LABELS), format_func=C.STORE_LABELS.__getitem__, key="e2_store")
frozen = (e2, e2_rule) in C.E2_FROZEN
if (e2, e2_rule) in C.E2_SLOW:
    with st.spinner(f"Suche mit Gedächtnis läuft ({C.E2_SLOW[(e2, e2_rule)]}) ..."):
        data = run_summary(e2, e2_rule)
else:
    with st.spinner("Suche mit Gedächtnis läuft ..."):
        data = run_summary(e2, e2_rule)
variants = data["variants"]
nodes, states, dead_states, hits = variants[e2_store]
m1, m2, m3, m4 = st.columns(4)
m1.metric("Knoten", fmt_int(nodes), delta=f"{fmt_int(variants['none'][0])} ohne Gedächtnis", delta_color="off")
m2.metric("gespeicherte Zustände", fmt_int(states))
m3.metric("davon ohne Lösung", fmt_int(dead_states))
m4.metric("Treffer", fmt_int(hits))
st.plotly_chart(V.build_ablation(variants, e2_store), width="stretch", key=f"e2_chart_{e2}_{e2_rule}_{e2_store}", **PLOT)
st.dataframe(V.ablation_table(variants), hide_index=True, width="stretch")
source = ("Vorgerechnet (tools/umk_make_tables.py). " if frozen else "Live gerechnet. ")
st.caption(source + f"Lösungen: {fmt_big(data['solutions'])}; Items {fmt_int(data['items'])}, Optionen "
           f"{fmt_int(data['options'])}. Gesucht wird einmal mit allen Zuständen; die drei anderen Zeilen werden daraus "
           "ausgerechnet (die Wahl hängt nur vom Zustand ab; die Tests vergleichen mit wirklich gelaufenen Suchen).")
show(verdict_ablation(C.TASK_LABELS[e2], C.RULE_LABELS[e2_rule], variants))
st.markdown(verdict_mode(C.STORE_LABELS[e2_store], variants, e2_store))
st.caption(f"Ampel: grün ab {fmt_pct(SHARE_STRONG, 0)} gesparter Knoten, blau ab {fmt_pct(SHARE_WEAK, 0)}, darunter gelb. Die "
           "Farbe bewertet nur Knoten; ob der Speicher das wert ist, steht in der Zahl der gespeicherten Zustände daneben. "
           "Laufzeiten vergleicht die Demo nicht.")
q12 = tables()["runs"]["q12:smallest"]["variants"]
p610 = tables()["runs"]["p610:smallest"]["variants"]
st.markdown(
    f"**Die Falle „Merken lohnt sich immer“:** Bei 12 Damen spart der volle Merkspeicher mit der kleinsten Liste nur "
    f"{fmt_pct((q12['none'][0] - q12['all'][0]) / q12['none'][0])} der Knoten und speichert dafür {fmt_int(q12['all'][1])} "
    f"Zustände. Beim Pentomino 6×10 (V in einer Lage) sind es {fmt_pct((p610['none'][0] - p610['all'][0]) / p610['none'][0])} "
    f"weniger Knoten bei {fmt_int(p610['all'][1])} Zuständen, von denen {fmt_pct(p610['all'][2] / p610['all'][1])} keine "
    "Lösung enthalten (beide Werte vorgerechnet)."
)
with st.expander("Übersicht und beide Regeln an den Pentominos (vorgerechnet)"):
    st.markdown("**Regel „kleinste Liste“**, Knoten mit und ohne Merken aller Zustände:")
    st.dataframe(V.overview_table(tables()["runs"], C.OVERVIEW_TASKS), hide_index=True, width="stretch")
    st.markdown("**Beide Regeln an den vier Pentomino-Rechtecken** (V in einer Lage): Mit Gedächtnis braucht die feste Folge "
                "beim 3×20 und 4×15 weniger Knoten als die kleinste Liste, beim 5×12 und 6×10 mehr.")
    st.dataframe(V.pento_table(tables()["runs"], C.PENTO_TASKS), hide_index=True, width="stretch")

st.markdown("---")

# --- Experiment 3: die Reihenfolge ist nicht weg ----------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Die Reihenfolge ist nicht weg")
st.markdown(
    "Die Suche mit Gedächtnis braucht keine Angabe, in welcher Folge die Felder abzuarbeiten sind. Aber die **Nummern** der "
    "Items wirken trotzdem: bei der festen Folge direkt, bei der kleinsten Liste über die Gleichstände."
)
st.markdown("**Teil a: dasselbe Brett, zufällig nummeriert**")
col_a, col_b, col_c, col_d = st.columns([1.4, 2, 1.3, 1.2])
with col_a:
    board = task_select("Brett", "e3_board", C.E3_BOARDS)
with col_b:
    e3_rule = rule_radio("Regel", "e3_rule")
with col_c:
    e3_seed = st.number_input("Zufalls-Seed", *bounds("e3_seed"), key="e3_seed", step=1)
with col_d:
    st.button("🎲 Neuer Zufalls-Seed", key="seed_button", on_click=randomize_seed)
numbering = tables()["numbering"]
frozen_run = numbering[f"{board}:{e3_rule}"]
with st.spinner("Suche mit zufälliger Nummerierung (wenige Sekunden, je nach Rechner) ..."):
    own = seed_run(board, e3_rule, int(e3_seed))
board_puzzle = T.make_puzzle(board)
col_left, col_right = st.columns(2)
with col_left:
    st.markdown(f"**Spaltenweise nummeriert:** {fmt_int(frozen_run['natural'])} gespeicherte Zustände")
    st.plotly_chart(V.build_domino_board(board_puzzle, height=300), width="stretch", key=f"e3_natural_{board}", **PLOT)
with col_right:
    own_text = f"Abbruch bei {fmt_int(C.E3_LIMIT)}" if own["states"] is None else f"{fmt_int(own['states'])}"
    st.markdown(f"**Zufalls-Seed {int(e3_seed)}:** {own_text} gespeicherte Zustände")
    st.plotly_chart(V.build_domino_board(T.renumbered(board_puzzle, int(e3_seed)), height=300), width="stretch",
                    key=f"e3_random_{board}_{e3_seed}", **PLOT)
cloud = {rule: numbering[f"{board}:{rule}"] for rule in C.RULE_LABELS}
st.plotly_chart(V.build_numbering(cloud, C.E3_LIMIT, e3_rule, own["states"]), width="stretch",
                key=f"e3_cloud_{board}_{e3_rule}_{e3_seed}", **PLOT)
st.caption(f"Vorgerechnet: 20 zufällige Nummerierungen je Regel (Zufalls-Seeds {C.E3_SEEDS[0]} bis {C.E3_SEEDS[-1]}); ein "
           f"Lauf bricht über {fmt_int(C.E3_LIMIT)} gespeicherten Zuständen ab. Der Stern ist Ihr Zufalls-Seed (live).")
show(verdict_numbering(C.TASK_LABELS[board], C.RULE_LABELS[e3_rule], frozen_run["natural"], frozen_run["stats"]))
st.markdown(verdict_seed(int(e3_seed), own["states"], C.E3_LIMIT, frozen_run["natural"]))

st.markdown("**Teil b: unabhängige Teile in einer Matrix**")
st.markdown("k 2×4-Bretter, die nichts miteinander zu tun haben, als eine Aufgabe: **blockweise** liegen die Nummern jedes "
            "Bretts zusammen, **verschränkt** wechseln sie reihum (Brett 1 Feld 1, Brett 2 Feld 1, ...).")
k = st.slider("Zahl der Teile k", *bounds("e3_k"), key="e3_k")
rows3 = sum_rows()
base = T.make_puzzle(C.E3_SUM_BASE)
col_left, col_right = st.columns(2)
for column, layout, title in ((col_left, "block", "blockweise"), (col_right, "interleaved", "verschränkt")):
    with column:
        st.markdown(f"**{title}** (gezeigt: die ersten {min(k, 4)} von {k} Brettern)")
        st.plotly_chart(V.build_sum_numbering(base.cells, base.rows, base.cols, k, layout), width="stretch",
                        key=f"e3_sum_board_{layout}_{k}", **PLOT)
st.plotly_chart(V.build_sum_chart(rows3, k), width="stretch", key=f"e3_sum_chart_{k}", **PLOT)
selected = {(r["layout"], r["rule"]): r for r in rows3 if r["k"] == k}
show(verdict_sum(k, selected))
st.caption("Eine konstruierte Aufgabe, nur an Kopien des 2×4-Bretts gemessen. Die kleinste Liste springt bei verschränkter "
           f"Nummerierung zwischen den Teilen; mehr zur Wahl des Items in [Welches Item zuerst?]({C.REPO}item-wahl-demo).")

st.markdown("---")

# --- Experiment 4: vom Merkspeicher zum ZDD ---------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Vom Merkspeicher zum ZDD")
st.markdown(
    "Jeder gespeicherte Zustand **mit Lösung** wird zu einer Kette von ZDD-Knoten, einer je erfolgreicher Option. Die "
    "**Eindeutigkeitstabelle** legt gleiche Knoten zusammen. Zustände ohne Lösung kommen im ZDD nicht vor."
)
col_a, col_b, col_c = st.columns([2, 2, 2.4])
with col_a:
    e4 = task_select("Aufgabe", "e4", C.E4_TASKS)
with col_b:
    e4_rule = rule_radio("Regel", "e4_rule")
with col_c:
    e4_key = st.radio("Schlüssel des Merkspeichers", list(C.KEY_LABELS), format_func=C.KEY_LABELS.__getitem__, key="e4_key")
with st.spinner("Baue das ZDD (wenige Sekunden, je nach Rechner) ..."):
    puzzle4, run4, facts4 = zdd_data(e4, e4_rule, e4_key)
    other_key = next(m for m in C.KEY_LABELS if m != e4_key)
    _, other4, _ = zdd_data(e4, e4_rule, other_key)
alive = run4.states - run4.dead_states
n1, n2, n3, n4 = st.columns(4)
n1.metric("ZDD-Knoten", fmt_int(run4.zdd.size))
n2.metric("gespeicherte Zustände", fmt_int(run4.states), delta=f"{fmt_int(alive)} mit Lösung", delta_color="off")
n3.metric("zusammengelegte Knoten", fmt_int(run4.zdd.merges))
n4.metric("Knoten mit mindestens zwei Eltern", fmt_int(facts4["shared"]))
key_rows = []
for mode, result in sorted(((e4_key, run4), (other_key, other4)), key=lambda pair: list(C.KEY_LABELS).index(pair[0])):
    key_rows.append({"Schlüssel": ("▶ " if mode == e4_key else "") + C.KEY_LABELS[mode], "Knoten": fmt_int(result.nodes),
                     "gespeicherte Zustände": fmt_int(result.states), "ZDD-Knoten": fmt_int(result.zdd.size),
                     "zusammengelegt": fmt_int(result.zdd.merges)})
st.dataframe(key_rows, hide_index=True, width="stretch")
st.caption("Der zweite Schlüssel erkennt auch Restaufgaben als gleich, die sich nur in belegten sekundären Items "
           "unterscheiden, die keine wählbare Option mehr betreffen. Ohne sekundäre Items sind beide Schlüssel gleichwertig.")
if run4.zdd.size and run4.zdd.size <= C.E4_DRAW_LIMIT:
    st.plotly_chart(V.build_zdd(puzzle4, run4.zdd, run4.root, facts4["counts"]), width="stretch",
                    key=f"e4_zdd_{e4}_{e4_rule}_{e4_key}", **PLOT)
    st.caption("Wurzel oben. Durchgezogen: Option nehmen; gestrichelt: nicht nehmen. Kanten zur leeren Familie ⊥ sind "
               "weggelassen, ⊤ heißt: Lösung vollständig. Die Maus zeigt die Felder jeder Option.")
elif run4.zdd.size:
    st.caption(f"Gezeichnet wird bis {C.E4_DRAW_LIMIT} Knoten; dieses ZDD hat {fmt_int(run4.zdd.size)}.")
else:
    st.caption("Die Aufgabe hat keine Lösung: Es gibt kein Diagramm zu zeichnen.")
show(verdict_zdd(C.TASK_LABELS[e4], e4_rule, C.RULE_LABELS[e4_rule], run4.count, run4.zdd.size, run4.states,
                 run4.dead_states, run4.zdd.merges, puzzle4.problem.n_primary < puzzle4.problem.n_items, facts4["ordered"],
                 facts4["any_order"], C.FRONTIER_SIZES.get(e4), e4 in C.FRONTIER_RECOMPUTED))
st.caption(f"[frontier-diagramm]({C.REPO}frontier-diagramm-demo) baut sein Diagramm Kante für Kante über eine vorgegebene "
           "Kantenfolge; hier entsteht es aus der Suche. Verglichen sind sieben Brettgrößen. Die Zustände dort (je "
           "Kantenschicht) sind eine andere Einheit als die gespeicherten Zustände hier.")

st.markdown("---")

# --- Experiment 5: ohne neue Suche ------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Ohne neue Suche")
st.markdown(
    "Auf dem fertigen ZDD lassen sich Fragen beantworten, ohne noch einmal zu suchen: In wie vielen Lösungen kommt jede "
    "Option vor? Wie viele bleiben, wenn man Optionen verbietet? Und eine **gleichverteilt gezogene** Lösung (jede mit "
    f"derselben Wahrscheinlichkeit); wie das funktioniert, zeigt [gleichverteilt-ziehen]({C.REPO}gleichverteilt-ziehen-demo)."
)
col_a, col_b = st.columns([2, 4])
with col_a:
    e5 = task_select("Aufgabe", "e5", C.E5_TASKS, on_change=reset_forbidden)
puzzle5, run5, _ = zdd_data(e5, "smallest", "covered")
n_options = puzzle5.problem.n_options
st.session_state["e5_forbid"] = [o for o in st.session_state["e5_forbid"] if 0 <= o < n_options]
with col_b:
    forbidden = st.multiselect("Verbotene Optionen", list(range(n_options)),
                               format_func=lambda o: V.option_label(puzzle5, o), key="e5_forbid")
total, per_option = T.option_shares(run5, n_options)
remaining, per_allowed = T.option_shares(run5, n_options, frozenset(forbidden))
shares = [m / remaining if remaining else 0.0 for m in per_allowed]
queens_task = puzzle5.kind == "queens"
col_heat, col_draw = st.columns([3, 2])
with col_heat:
    st.markdown("**Anteil der Lösungen mit jeder Option**")
    figure = (V.build_queens_shares(puzzle5, shares, set(forbidden)) if queens_task
              else V.build_domino_shares(puzzle5, shares, set(forbidden)))
    st.plotly_chart(figure, width="stretch", key=f"e5_heat_{e5}_{len(forbidden)}_{sum(forbidden)}", **PLOT)
    st.caption("Zahl je Feld: Anteil der erlaubten Lösungen mit einer Dame dort, in Prozent." if queens_task else
               "Dicke und Farbe je Steinlage: Anteil der erlaubten Lösungen mit diesem Stein; rot gepunktet: verboten.")
with col_draw:
    col_seed, col_button = st.columns([2, 1.4])
    with col_seed:
        e5_seed = st.number_input("Zufalls-Seed der Ziehung", *bounds("e5_seed"), key="e5_seed", step=1)
    with col_button:
        st.button("🎲 Neu ziehen", key="draw_button", on_click=randomize_draw)
    if remaining:
        rank = SplitMix64(int(e5_seed)).below(remaining)
        node_counts = counts(run5.zdd, frozenset(forbidden))
        solution, visited = unrank(run5.zdd, node_counts, run5.root, rank, frozenset(forbidden))
        if not is_exact_cover(puzzle5.problem, solution) or set(solution) & set(forbidden):
            st.error("Prüfung fehlgeschlagen: die gezogene Auswahl ist keine erlaubte exakte Überdeckung.")
        st.markdown(f"**Lösung Nummer {fmt_int(rank + 1)}** von {fmt_big(remaining)}, {visited} ZDD-Knoten besucht:")
        drawn = (V.build_queens_board(puzzle5, solution, height=300) if queens_task
                 else V.build_domino_board(puzzle5, solution, numbers=False, height=300))
        st.plotly_chart(drawn, width="stretch", key=f"e5_draw_{e5}_{e5_seed}_{len(forbidden)}_{sum(forbidden)}", **PLOT)
used = [m / total for m in per_option] if total else [0.0]
show(verdict_reuse(C.TASK_LABELS[e5], "Damenposition" if queens_task else "Steinlage", total, remaining, len(forbidden),
                   min(used), max(used)))
st.caption(f"ZDD dieser Aufgabe (Regel „kleinste Liste“): {fmt_int(run5.zdd.size)} Knoten für {fmt_big(total)} Lösungen. "
           "Die ausgeschriebene Liste hätte " + fmt_big(sum(per_option)) + " Einträge. Gerechnet wird exakt mit ganzen Zahlen.")

st.markdown("---")

# --- Grenzen ----------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
k10_states = run_summary("k10", "smallest")["variants"]["all"][1]
k18_states = run_summary("k18", "smallest")["variants"]["all"][1]
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| Teilauswahlen treffen oft dieselben Items | Sonst spart Merken wenig und kostet vor allem Speicher: bei 12 Damen{fmt_pct((q12['none'][0] - q12['all'][0]) / q12['none'][0])} weniger Knoten für {fmt_int(q12['all'][1])} Zustände (Experiment 2). | – |
| Die belegten Items bestimmen den Rest | Das gilt hier ohne Farben. Dürfen sekundäre Items mehrfach mit derselben Farbe vorkommen, gehört die gewählte Farbe zum Zustand. | [Farben (XCC)]({C.REPO}ueberdeckung-farben-demo) |
| Die Nummerierung ist günstig | An den Brettern 6×6 und 8×8 brauchten zufällige Nummerierungen mehr Speicher, bei der festen Folge am 8×8-Brett über die Abbruchgrenze (Experiment 3). | [Welches Item zuerst?]({C.REPO}item-wahl-demo) |
| Eine Lösung gibt es überhaupt | Am verstümmelten 6×6-Brett spart nur das Merken der Sackgassen, und das ZDD ist leer; mehr zum Brett in der verlinkten Demo. | [Was die Suche nicht sieht]({C.REPO}verstuemmeltes-brett-demo) |
| Der Speicher reicht | Die Zustände wachsen auch dort, wo Merken stark spart: bei den Paarungen im vollständigen Graphen von {fmt_int(k10_states)} (K10) auf {fmt_int(k18_states)} (K18). | – |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Problem.** Items $I = P \cup S$ (primär, sekundär), Optionen $o_1, \dots, o_m \subseteq I$, jede mit mindestens einem
primären Item. Gesucht ist die Menge aller Auswahlen $L \subseteq \{o_1, \dots, o_m\}$, in denen jedes primäre Item in genau
einer und jedes sekundäre in höchstens einer Option vorkommt.

**Zustand.** $U$ = Menge der belegten Items; wählbar sind die Optionen $A(U) = \{o : o \cap U = \emptyset\}$.

**Wahlregel.** Ist ein primäres Item offen, wählt die Regel $i = i(U) \in P \setminus U$: bei „kleinste Liste“ das mit dem
kleinsten $|\{o \in A(U) : i \in o\}|$ (Gleichstand: kleinste Nummer), bei „kleinstes offenes Item“ das mit der kleinsten
Nummer. Die Optionen $c_1 < c_2 < \dots < c_d$ sind die aus $A(U)$ mit $i$.

**Anzahl** der Lösungen unter $U$:
"""
    )
    st.markdown(r"""
$$ N(U) = 1 \quad \text{falls } P \subseteq U, \qquad N(U) = \sum_{j=1}^{d} N(U \cup c_j) \quad \text{sonst} $$
""")
    st.markdown(r"""
**Knoten des Suchbaums ohne Gedächtnis** unter $U$ (Zähleinheit gesetzte Optionen):
""")
    st.markdown(r"""
$$ B(U) = 0 \quad \text{falls } P \subseteq U, \qquad B(U) = \sum_{j=1}^{d} \bigl(1 + B(U \cup c_j)\bigr) \quad \text{sonst} $$
""")
    st.markdown(r"""
Beide Größen hängen nur von $U$ ab. **Merken** speichert sie je Zustand $U$; jeder Zustand wird dann genau einmal durchsucht,
und die Knoten mit Gedächtnis sind die Summe der $d$ über alle erreichten Zustände. Der zweite Schlüssel ist das Paar
$(P \setminus U, A(U))$: Auch die Wahlregel sieht nur dieses Paar.

**ZDD.** Je Zustand mit $N(U) > 0$ eine Kette von Knoten $v_j = (c_j, \text{ohne}, \text{mit})$ über die erfolgreichen
Optionen; „mit“ zeigt auf die Wurzel von $U \cup c_j$, „ohne“ auf den nächsten Knoten der Kette (am Ende auf ⊥). Die
Familie eines Knotens ist
""")
    st.markdown(r"""
$$ F(v) = F(v_{\text{ohne}}) \;\cup\; \{\, \{c\} \cup M : M \in F(v_{\text{mit}}) \,\}, \qquad F(\bot) = \emptyset, \quad F(\top) = \{\emptyset\} $$
""")
    st.markdown(r"""
**Warum ohne sekundäre Items nichts zusammengelegt wird:** Jede Lösung eines Knotens des Zustands $U$, auch eines Knotens
mitten in der Kette, belegt genau die Items $P \setminus U$. Zwei gleiche Knoten haben dieselbe Familie, also dasselbe $U$;
innerhalb einer Kette kommt jede Option nur einmal vor. Mit sekundären Items belegt eine Lösung nicht alle offenen Items,
dann können verschiedene Zustände dieselbe Familie haben.

**Warum die feste Folge ein geordnetes ZDD gibt:** Auf jeder „mit“-Kante wächst das kleinste offene Item, auf jeder
„ohne“-Kante die Optionsnummer bei gleichem kleinsten Item. Alle Wege folgen also der Folge (kleinstes Item,
Optionsnummer). Für ein spaltenweise nummeriertes Dominobrett ist das die Kantenfolge, mit der frontier-diagramm das
transponierte Brett zeilenweise abarbeitet; ein reduziertes geordnetes ZDD einer Familie ist bei fester Folge eindeutig.

**Gleichverteilt ziehen:** an jedem Knoten „mit“ mit Wahrscheinlichkeit
""")
    st.markdown(r"""
$$ \frac{|F(v_{\text{mit}})|}{|F(v)|} $$
""")
    st.markdown(r"""
**Häufigkeit** einer Option: über alle Knoten mit dieser Option die Zahl der Wege von der Wurzel dorthin mal
$|F(v_{\text{mit}})|$. **Verbot:** in der Zählung den „mit“-Zweig der verbotenen Optionen weglassen.

**Grenzen der Formeln:** Die Formeln beschreiben das vollständige Verfahren ohne Farben und Vielfachheiten; eine
Knotenschranke oder eine Aussage über die Größe des ZDD für allgemeine Aufgaben folgt daraus nicht.

**Literatur.** D. E. Knuth, Dancing Links, 2000 (arXiv:cs/0011047). M. Nishino, N. Yasuda, S. Minato, M. Nagata,
Dancing with Decision Diagrams: A Combined Approach to Exact Cover, AAAI 2017 (nur der Abstract gelesen). D. E. Knuth,
TAOCP, Vorabheft zu Dancing Links (2019; nicht eingesehen): Dort wird Algorithmus Z verortet.
        """
    )

sync_query_params({
    "e1": e1, "e1_rule": e1_rule, "e1_step": int(step), "e2": e2, "e2_rule": e2_rule, "e2_store": e2_store,
    "e3_board": board, "e3_rule": e3_rule, "e3_seed": int(e3_seed), "e3_k": int(k), "e4": e4, "e4_rule": e4_rule,
    "e4_key": e4_key, "e5": e5, "e5_forbid": list(forbidden), "e5_seed": int(e5_seed),
})

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html)."
)
