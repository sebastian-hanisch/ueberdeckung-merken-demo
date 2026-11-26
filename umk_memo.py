"""Algorithmus X mit Merkspeicher: gleiche Restaufgaben nur einmal durchsuchen und daraus ein ZDD der Lösungsmenge bauen
(nur Standardbibliothek). Die Suche ohne Gedächtnis steht in umk_core.py.

Zustand (Schlüssel):
* "covered": die Menge der belegten Items. Ohne Farben bestimmt sie das Restproblem, auch mit sekundären Items.
* "options": die offenen primären Items und die noch wählbaren Optionen. Er erkennt zusätzlich gleiche Restaufgaben, die sich nur
  in belegten sekundären Items unterscheiden, welche keine wählbare Option mehr betreffen.

Gespeichert wird je Zustand (ZDD-Wurzel, Lösungszahl, Knoten des Suchbaums ohne Gedächtnis darunter) und zwei Hilfszahlen, aus
denen sich die Suche mit nur halbem Merkspeicher ausrechnen lässt (`ablation`). Die Merkregel `store` ist ein Argument:
"all" (jeder Zustand), "dead" (nur Zustände ohne Lösung), "alive" (nur Zustände mit Lösung), "none" (nichts).

Zähleinheiten, nie gegeneinander verrechnet: **Knoten** (gesetzte Optionen ohne Wurzel), **gespeicherte Zustände** (Einträge
im Merkspeicher) und **ZDD-Knoten**. Der Zustand mit allen primären Items belegt (eine Lösung) wird nicht gespeichert.

Jede Regel ist eine eigene Funktion mit expliziten Ein- und Ausgaben (DEMO-PLAYBOOK §1b)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, NamedTuple

from umk_core import Masks, Problem, State, apply_option, build_masks, candidates, choose_item, is_solved, open_items, resolve_rule, root_state
from umk_zdd import EMPTY, UNIT, Zdd

STORE_MODES = ("none", "dead", "alive", "all")
KEY_MODES = ("covered", "options")


class Entry(NamedTuple):
    """Ein Eintrag des Merkspeichers (auch das Ergebnis eines Teilbaums)."""

    root: int          # ZDD-Wurzel (0 = keine Lösung, 1 = nichts mehr zu wählen)
    count: int         # Zahl der Lösungen darunter
    plain: int         # Knoten des Suchbaums darunter OHNE Gedächtnis
    alive_walk: int    # Knoten, die in Zuständen mit Lösung entstehen, wenn jeder davon ohne Gedächtnis neu durchsucht wird
    dead_entries: int  # wie oft dabei ein Zustand ohne Lösung betreten wird


SOLVED = Entry(UNIT, 1, 0, 0, 0)


def state_key(masks: Masks, state: State, key_mode: str = "covered"):
    """Der Schlüssel eines Zustands: die belegten Items oder die offenen primären Items samt wählbaren Optionen."""
    if key_mode == "covered":
        return state.covered
    if key_mode == "options":
        return (open_items(masks, state), state.active)
    raise ValueError(f"unbekannter Schlüssel {key_mode}")


def should_store(store: str, solutions: int) -> bool:
    """Die Merkregel: Wird ein Zustand mit dieser Lösungszahl gespeichert?"""
    if store not in STORE_MODES:
        raise ValueError(f"unbekannte Merkregel {store}")
    return store == "all" or (store == "dead" and not solutions) or (store == "alive" and solutions > 0)


@dataclass
class MemoResult:
    """Ergebnis eines Laufs. Bei `aborted` (Zustandsbudget) sind Anzahl, ZDD und die Knotenzahl ohne Gedächtnis unbekannt (None);
    `nodes` und `states` sind dann die Zahlen bis zum Abbruch."""

    store: str
    key_mode: str
    count: int | None
    nodes: int
    states: int            # gespeicherte Zustände
    dead_states: int       # davon ohne Lösung
    hits_alive: int        # Treffer auf gespeicherte Zustände mit Lösung
    hits_dead: int         # Treffer auf gespeicherte Zustände ohne Lösung
    plain_nodes: int | None
    aborted: bool
    zdd: Zdd | None
    root: int
    memo: dict = field(repr=False, default_factory=dict)
    # Summen über die verschiedenen Zustände (nur bei store = "all" aussagekräftig), für `ablation`
    alive_degrees: int = 0         # Summe der probierten Optionen über die Zustände mit Lösung
    alive_children: int = 0        # davon Kinder mit Lösung, die selbst gespeichert werden (ohne Lösungsblätter)
    dead_child_plain: int = 0      # Knoten ohne Gedächtnis unter den Kindern ohne Lösung
    dead_degrees: int = 0          # Summe der probierten Optionen über die Zustände ohne Lösung
    root_entry: Entry | None = None

    @property
    def hits(self) -> int:
        return self.hits_alive + self.hits_dead


class _Stop(Exception):
    pass


Observer = Callable[[str, tuple, State, dict], None]


def memo_search(problem: Problem, rule: str = "smallest", store: str = "all", key_mode: str = "covered",
                state_limit: int | None = None, build_zdd: bool = True, observer: Observer | None = None) -> MemoResult:
    """Algorithmus X mit Merkspeicher (nur Zusammensetzen der Einheiten). `state_limit`: höchstens so viele gespeicherte
    Zustände, danach Abbruch. `build_zdd`: nur bei store = "all" wird das ZDD gebaut (sonst entstünden Knoten mehrfach).
    `observer(Ereignis, gesetzte Optionen, Zustand, Angaben)` mit den Ereignissen "neu", "treffer", "loesung", "gespeichert"."""
    if store not in STORE_MODES:
        raise ValueError(f"unbekannte Merkregel {store}")
    masks = build_masks(problem)
    choose = resolve_rule(rule)
    z = Zdd() if (build_zdd and store == "all") else None
    memo: dict = {}
    stats = dict(nodes=0, states=0, dead=0, hits_alive=0, hits_dead=0, alive_degrees=0, alive_children=0, dead_child_plain=0,
                 dead_degrees=0)
    chosen: list[int] = []

    def visit(state: State) -> Entry:
        if is_solved(masks, state):
            if observer:
                observer("loesung", tuple(chosen), state, {})
            return SOLVED
        key = state_key(masks, state, key_mode)
        known = memo.get(key)
        if known is not None:
            if known.count:
                stats["hits_alive"] += 1
            else:
                stats["hits_dead"] += 1
            if observer:
                observer("treffer", tuple(chosen), state, {"entry": known, "key": key})
            return known
        item, length = choose_item(masks, state, choose)
        options = candidates(masks, state, item)
        if observer:
            observer("neu", tuple(chosen), state, {"item": item, "options": options, "key": key})
        branches = []                      # (Option, ZDD-Wurzel des Kindes) mit Lösung
        total = plain = walk = entries = 0
        alive_kids = alive_stored = alive_walk_sum = dead_entry_sum = dead_kids = dead_plain = 0
        for option in options:
            stats["nodes"] += 1
            chosen.append(option)
            child = visit(apply_option(masks, state, option))
            chosen.pop()
            total += child.count
            plain += 1 + child.plain
            if child.count:
                alive_kids += 1
                alive_stored += child is not SOLVED
                alive_walk_sum += child.alive_walk
                dead_entry_sum += child.dead_entries
                branches.append((option, child.root))
            else:
                dead_kids += 1
                dead_plain += child.plain
        degree = len(options)
        if total:
            walk = degree + alive_walk_sum
            entries = dead_kids + dead_entry_sum
        root = EMPTY
        if z is not None:
            for option, child_root in reversed(branches):
                root = z.node(option, root, child_root)
        entry = Entry(root, total, plain, walk, entries)
        if total:
            stats["alive_degrees"] += degree
            stats["alive_children"] += alive_stored
            stats["dead_child_plain"] += dead_plain
        else:
            stats["dead_degrees"] += degree
        if should_store(store, total):
            memo[key] = entry
            stats["states"] += 1
            stats["dead"] += not total
            if state_limit is not None and stats["states"] > state_limit:
                raise _Stop
        if observer:
            observer("gespeichert", tuple(chosen), state, {"entry": entry, "key": key, "stored": should_store(store, total)})
        return entry

    aborted = False
    entry = None
    try:
        entry = visit(root_state(masks))
    except _Stop:
        aborted = True
    return MemoResult(
        store=store, key_mode=key_mode, count=None if aborted else entry.count, nodes=stats["nodes"], states=stats["states"],
        dead_states=stats["dead"], hits_alive=stats["hits_alive"], hits_dead=stats["hits_dead"],
        plain_nodes=None if aborted else entry.plain, aborted=aborted, zdd=None if aborted else z,
        root=EMPTY if aborted else entry.root, memo=memo, alive_degrees=stats["alive_degrees"],
        alive_children=stats["alive_children"], dead_child_plain=stats["dead_child_plain"],
        dead_degrees=stats["dead_degrees"], root_entry=entry,
    )


class Variant(NamedTuple):
    """Die Zahlen einer Merkregel: Knoten, gespeicherte Zustände (davon ohne Lösung) und Treffer."""

    nodes: int
    states: int
    dead_states: int
    hits: int


def ablation(run: MemoResult) -> dict[str, Variant]:
    """Alle vier Merkregeln aus EINEM vollständigen Lauf mit store = "all" ausgerechnet (tests/test_memo.py vergleicht mit den
    wirklich gelaufenen Suchen). Gilt, weil die Wahl nur vom Zustand abhängt: Der Teilbaum unter einem Zustand ist immer gleich,
    nur wie oft er durchsucht wird, hängt an der Merkregel. Zustände unter einem Zustand ohne Lösung haben selbst keine.

    * "dead": Zustände mit Lösung werden so oft durchsucht, wie man sie erreicht (`alive_walk`), jeder ohne Lösung genau einmal.
    * "alive": jeder Zustand mit Lösung genau einmal, jeder Teilbaum ohne Lösung jedes Mal ganz (`plain`)."""
    if run.store != "all" or run.aborted:
        raise ValueError("dafür braucht es einen vollständigen Lauf mit store = 'all'")
    root = run.root_entry
    root_alive = root.count > 0
    solved_root = root is SOLVED
    alive_states = run.states - run.dead_states
    none = Variant(run.plain_nodes, 0, 0, 0)
    full = Variant(run.nodes, run.states, run.dead_states, run.hits)

    dead_visits = root.dead_entries + run.dead_degrees + (0 if root_alive else 1)
    dead = Variant(root.alive_walk + run.dead_degrees, run.dead_states, run.dead_states,
                   dead_visits - run.dead_states if run.dead_states else 0)

    if root_alive:
        alive_nodes = run.alive_degrees + run.dead_child_plain
        alive_hits = (0 if solved_root else 1) + run.alive_children - alive_states
    else:
        alive_nodes, alive_hits = run.plain_nodes, 0
    alive = Variant(alive_nodes, alive_states, 0, alive_hits)
    return {"none": none, "dead": dead, "alive": alive, "all": full}


def saved_per_state(variants: dict[str, Variant], mode: str) -> float:
    """Ersparte Knoten je gespeichertem Zustand gegenüber der Suche ohne Gedächtnis (ohne Zustände: 0)."""
    variant = variants[mode]
    return (variants["none"].nodes - variant.nodes) / variant.states if variant.states else 0.0


def saved_share(variants: dict[str, Variant], mode: str) -> float:
    """Anteil der Knoten, den die Merkregel gegenüber der Suche ohne Gedächtnis spart."""
    plain = variants["none"].nodes
    return (plain - variants[mode].nodes) / plain if plain else 0.0
