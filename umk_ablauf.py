"""Aufzeichnung für Experiment 1: jede Ankunft der Suche mit Merkspeicher als Schritt, samt dem Stand der Zustandstabelle."""

from __future__ import annotations

from dataclasses import dataclass

from umk_core import Problem
from umk_memo import MemoResult, memo_search

ARRIVAL_NEW = "neu"            # ein Zustand wird zum ersten Mal durchsucht
ARRIVAL_HIT = "treffer"        # ein schon gespeicherter Zustand wird wieder erreicht
ARRIVAL_SOLUTION = "loesung"   # alle primären Items sind belegt


@dataclass(frozen=True)
class Row:
    """Eine Zeile der Zustandstabelle in einem Schritt."""

    covered: int
    count: int | None      # Lösungen darunter; None, solange der Zustand noch durchsucht wird
    hits: int


@dataclass(frozen=True)
class Arrival:
    number: int                 # Schritt ab 1; Schritt 1 ist die Wurzel
    kind: str
    chosen: tuple[int, ...]     # gesetzte Optionen auf dem Weg hierher
    covered: int
    item: int | None
    options: tuple[int, ...]
    known: int | None           # bei einem Treffer: die gespeicherte Lösungszahl
    nodes: int                  # bis hier gesetzte Optionen
    table: tuple[Row, ...]      # Zustände in der Reihenfolge, in der sie zuerst erreicht wurden


def record(problem: Problem, rule: str, max_steps: int = 500) -> tuple[tuple[Arrival, ...], MemoResult]:
    """Alle Ankünfte der Suche (nur für kleine Aufgaben; über `max_steps` hinaus wird abgebrochen: ValueError)."""
    order: list[int] = []
    info: dict[int, list] = {}      # covered -> [count oder None, Treffer]
    arrivals: list[Arrival] = []

    def snapshot():
        return tuple(Row(c, info[c][0], info[c][1]) for c in order)

    def observer(event, chosen, state, data):
        if event == "gespeichert":
            info[state.covered][0] = data["entry"].count
            if arrivals:
                last = arrivals[-1]
                arrivals[-1] = Arrival(last.number, last.kind, last.chosen, last.covered, last.item, last.options, last.known,
                                       last.nodes, snapshot())
            return
        known = None
        if event == "neu":
            order.append(state.covered)
            info[state.covered] = [None, 0]
        elif event == "treffer":
            info[state.covered][1] += 1
            known = data["entry"].count
        if len(arrivals) >= max_steps:
            raise ValueError("zu viele Schritte für die Schritt-Ansicht")
        arrivals.append(Arrival(len(arrivals) + 1, event, chosen, state.covered, data.get("item"), data.get("options", ()), known,
                                len(arrivals), snapshot()))

    result = memo_search(problem, rule, observer=observer)
    return tuple(arrivals), result


def repeated_states(arrivals: tuple[Arrival, ...]) -> int:
    """Wie viele verschiedene gespeicherte Zustände mindestens einmal wieder erreicht werden."""
    return len({a.covered for a in arrivals if a.kind == ARRIVAL_HIT})
