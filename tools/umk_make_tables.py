"""Erzeugt umk_tabellen.json: die großen Läufe, die die App vorgerechnet zeigt.

Aufruf (im Repo-Ordner):
    python tools/umk_make_tables.py            schreibt umk_tabellen.json neu
    python tools/umk_make_tables.py --check    rechnet alles neu und vergleicht (Rückgabewert 1 bei Abweichung)

Alle Werte sind ganzzahlige Zählungen (die Statistik über die Nummerierungen höchstens halbzahlig), keine Zeiten. Der größte
Lauf (6×10 mit der festen Item-Folge) speichert über zwei Millionen Zustände und braucht entsprechend Arbeitsspeicher."""

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.setrecursionlimit(100000)

import umk_aufgaben as T  # noqa: E402
import umk_constants as C  # noqa: E402


def log(text):
    print(text, flush=True)


def frozen_summaries() -> dict:
    """Alle vorgerechneten Läufe: die Übersicht (Regel „kleinste Liste“), beide Regeln an den Pentomino-Rechtecken und die in
    E2_FROZEN genannten Paare."""
    pairs = [(key, "smallest") for key in C.OVERVIEW_TASKS]
    for pair in [(key, rule) for key in C.PENTO_TASKS for rule in C.RULE_LABELS] + list(C.E2_FROZEN):
        if pair not in pairs:
            pairs.append(pair)
    result = {}
    for key, rule in pairs:
        t = time.time()
        result[f"{key}:{rule}"] = T.summary(key, rule)
        log(f"  {key} {rule}: {time.time() - t:.1f} s")
    return result


def numbering() -> dict:
    result = {}
    for board in C.E3_BOARDS:
        for rule in C.RULE_LABELS:
            t = time.time()
            natural = T.summary(board, rule)["variants"]["all"][1]
            values = [T.numbering_run(board, rule, seed, C.E3_LIMIT)["states"] for seed in C.E3_SEEDS]
            result[f"{board}:{rule}"] = {"natural": natural, "values": values,
                                         "stats": T.numbering_statistics(values, C.E3_LIMIT)}
            log(f"  {board} {rule}: {time.time() - t:.1f} s")
    return result


def build() -> dict:
    log("Nummerierung (20 Zufalls-Seeds je Brett und Regel)")
    numbers = numbering()
    log("Läufe")
    runs = frozen_summaries()
    return {"seeds": list(C.E3_SEEDS), "limit": C.E3_LIMIT, "numbering": numbers, "runs": runs}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="neu rechnen und mit der vorhandenen Datei vergleichen")
    args = parser.parse_args()
    fresh = json.loads(json.dumps(build()))
    if args.check:
        old = json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))
        if old == fresh:
            log("--check: umk_tabellen.json stimmt mit der Neuberechnung überein")
            return 0
        for section in sorted(set(old) | set(fresh)):
            if old.get(section) != fresh.get(section):
                log(f"--check: Abweichung im Abschnitt {section}")
        return 1
    C.TABLES_PATH.write_text(json.dumps(fresh, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    log(f"geschrieben: {C.TABLES_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
