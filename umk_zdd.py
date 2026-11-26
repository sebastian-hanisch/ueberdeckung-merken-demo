"""ZDD (zero-suppressed decision diagram) einer Familie von Options-Mengen und die Auswertungen darauf (nur Standardbibliothek).

Knoten 0 (⊥) ist die leere Familie, Knoten 1 (⊤) die Familie, die nur die leere Menge enthält. Jeder weitere Knoten v hat eine
Option `var[v]`, ein Kind `lo[v]` (Option nicht gewählt) und ein Kind `hi[v]` (Option gewählt); seine Familie ist
F(lo) vereinigt mit {{var} vereinigt A : A in F(hi)}. Knoten mit hi = 0 werden nie angelegt, gleiche Tripel nur einmal
(Eindeutigkeitstabelle). Kinder werden vor ihren Eltern angelegt, also haben sie kleinere Nummern: Die meisten Auswertungen sind
eine einzige Schleife über die Knotennummern.

Jede Auswertung ist eine eigene Funktion mit expliziten Ein- und Ausgaben (DEMO-PLAYBOOK §1b)."""

from __future__ import annotations

from typing import Callable, Collection, Sequence

EMPTY = 0   # ⊥: keine Lösung
UNIT = 1    # ⊤: die leere Restauswahl


class Zdd:
    """Knotenspeicher mit Eindeutigkeitstabelle. `merges` zählt, wie oft ein Tripel schon vorhanden war."""

    def __init__(self):
        self.var = [-1, -1]
        self.lo = [EMPTY, UNIT]
        self.hi = [EMPTY, UNIT]
        self.unique: dict[tuple[int, int, int], int] = {}
        self.merges = 0

    def node(self, option: int, lo: int, hi: int) -> int:
        """Der Knoten (option, lo, hi); ein vorhandener wird wiederverwendet."""
        if hi == EMPTY:
            raise ValueError("ein Knoten mit hi = ⊥ wird nie angelegt (zero-suppressed)")
        key = (option, lo, hi)
        found = self.unique.get(key)
        if found is not None:
            self.merges += 1
            return found
        number = len(self.var)
        self.var.append(option)
        self.lo.append(lo)
        self.hi.append(hi)
        self.unique[key] = number
        return number

    @property
    def size(self) -> int:
        """Zahl der Knoten ohne ⊥ und ⊤."""
        return len(self.var) - 2


def reachable(z: Zdd, root: int) -> list[int]:
    """Die von `root` erreichbaren inneren Knoten, aufsteigend (Kinder vor Eltern)."""
    seen = {root}
    stack = [root]
    while stack:
        k = stack.pop()
        if k < 2:
            continue
        for child in (z.lo[k], z.hi[k]):
            if child not in seen:
                seen.add(child)
                stack.append(child)
    return sorted(k for k in seen if k >= 2)


def counts(z: Zdd, forbidden: Collection[int] = ()) -> list[int]:
    """Je Knoten die Zahl der Mengen seiner Familie, die keine verbotene Option enthalten (Python-ganzzahlig, exakt)."""
    result = [0, 1] + [0] * z.size
    for k in range(2, len(result)):
        result[k] = result[z.lo[k]] + (0 if z.var[k] in forbidden else result[z.hi[k]])
    return result


def count(z: Zdd, root: int, forbidden: Collection[int] = ()) -> int:
    return counts(z, forbidden)[root]


def family(z: Zdd, root: int) -> list[tuple[int, ...]]:
    """Die Familie ausgeschrieben (jede Menge als sortiertes Tupel); nur für kleine Familien."""
    if root == EMPTY:
        return []
    if root == UNIT:
        return [()]
    option = z.var[root]
    return family(z, z.lo[root]) + [tuple(sorted((option,) + s)) for s in family(z, z.hi[root])]


def unrank(z: Zdd, node_counts: Sequence[int], root: int, rank: int, forbidden: Collection[int] = ()) -> tuple[tuple[int, ...], int]:
    """Die Menge Nummer `rank` (ab 0) der erlaubten Familie und die Zahl der besuchten Knoten. Die Rangzahl läuft über
    0 .. Anzahl-1 und trifft jede Menge genau einmal; eine gleichverteilte Rangzahl gibt also eine gleichverteilte Menge."""
    if not 0 <= rank < node_counts[root]:
        raise ValueError("keine Lösung mit dieser Rangzahl")
    chosen: list[int] = []
    visited = 0
    k = root
    while k >= 2:
        visited += 1
        below = node_counts[z.lo[k]]
        if rank < below:
            k = z.lo[k]
        else:
            if z.var[k] in forbidden:
                raise AssertionError("die Zählung passt nicht zu den verbotenen Optionen")
            rank -= below
            chosen.append(z.var[k])
            k = z.hi[k]
    if k != UNIT or rank:
        raise AssertionError("die Zählung passt nicht zum Diagramm")
    return tuple(sorted(chosen)), visited


def minimize(z: Zdd, root: int, cost: Sequence[int]) -> tuple[int | None, int]:
    """(kleinste Kostensumme, Zahl der billigsten Mengen) in einem Durchlauf von unten nach oben; ohne Lösung (None, 0)."""
    value: list[int | None] = [None, 0] + [None] * z.size
    number = [0, 1] + [0] * z.size
    for k in range(2, len(value)):
        without = value[z.lo[k]]
        taken = value[z.hi[k]]
        taken = None if taken is None else taken + cost[z.var[k]]
        candidates = [(v, n) for v, n in ((without, number[z.lo[k]]), (taken, number[z.hi[k]])) if v is not None]
        if candidates:
            best = min(v for v, _ in candidates)
            value[k] = best
            number[k] = sum(n for v, n in candidates if v == best)
    return value[root], number[root]


def marginals(z: Zdd, root: int, n_options: int, forbidden: Collection[int] = ()) -> list[int]:
    """Je Option: in wie vielen erlaubten Mengen sie vorkommt (Wege von oben mal Fortsetzungen unten)."""
    below = counts(z, forbidden)
    paths = [0] * len(below)
    paths[root] = 1
    result = [0] * n_options
    for k in range(root, 1, -1):
        if paths[k]:
            option = z.var[k]
            paths[z.lo[k]] += paths[k]
            if option not in forbidden:
                paths[z.hi[k]] += paths[k]
                result[option] += paths[k] * below[z.hi[k]]
    return result


def is_ordered(z: Zdd, root: int, order_key: Callable[[int], object]) -> bool:
    """Folgen die Optionen auf jedem Weg nach unten derselben festen Folge `order_key` (geordnetes ZDD)?"""
    for k in reachable(z, root):
        for child in (z.lo[k], z.hi[k]):
            if child >= 2 and not order_key(z.var[k]) < order_key(z.var[child]):
                return False
    return True


def some_order_exists(z: Zdd, root: int) -> bool:
    """Gibt es IRGENDEINE feste Folge der Optionen, der alle Wege folgen? Genau dann, wenn die Beziehung „Option eines Knotens
    vor Option seines Kindes“ keinen Kreis enthält (topologisches Sortieren)."""
    after: dict[int, set[int]] = {}
    for k in reachable(z, root):
        successors = after.setdefault(z.var[k], set())
        for child in (z.lo[k], z.hi[k]):
            if child >= 2:
                successors.add(z.var[child])
                after.setdefault(z.var[child], set())
    incoming = {v: 0 for v in after}
    for successors in after.values():
        for v in successors:
            incoming[v] += 1
    ready = [v for v, n in incoming.items() if not n]
    seen = 0
    while ready:
        v = ready.pop()
        seen += 1
        for w in after[v]:
            incoming[w] -= 1
            if not incoming[w]:
                ready.append(w)
    return seen == len(after)


def option_order_key(problem) -> Callable[[int], tuple[int, int]]:
    """Die Variablenfolge der festen Item-Folge: Optionen nach (kleinstes Item, Optionsnummer)."""
    return lambda option: (min(problem.options[option]), option)


def shared_nodes(z: Zdd, root: int) -> int:
    """Zahl der inneren Knoten mit mindestens zwei Eltern (gemeinsam benutzte Teilgraphen)."""
    parents: dict[int, int] = {}
    for k in reachable(z, root):
        for child in (z.lo[k], z.hi[k]):
            if child >= 2:
                parents[child] = parents.get(child, 0) + 1
    return sum(1 for number in parents.values() if number >= 2)
