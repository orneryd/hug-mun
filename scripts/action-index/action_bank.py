"""Question-blind action mentions. No event identity or occurrence is asserted."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from independent_search import normalize
from linked_actions import HEADS, KINDS
from measure import save, sha
from packet import bank_for, checks
from timeline_axes import keywords

WORD = re.compile(r"(?<![\w-])[a-zA-Z]+(?![\w-])")
# These determine local context, never the boundaries of an asserted event.
STOP = re.compile(
    r"[;!?|\n]|\.(?:\s|$)|\b(?:but|whereas|while|and|then)\b", re.IGNORECASE
)
EXCLUDE = {
    "something",
    "nothing",
    "anything",
    "everything",
    "during",
    "being",
    "including",
    "according",
    "regarding",
    "using",
    "based",
    "needed",
    "following",
    "related",
    "instead",
}


def mentions(text):
    found = []
    for m in WORD.finditer(text):
        token = m[0].lower()
        if token in KINDS:
            term, kind = KINDS[token], "verb"
        elif token in HEADS:
            term, kind = normalize(token), "noun"
        elif len(token) >= 5 and token.endswith(("ed", "ing")) and token not in EXCLUDE:
            term, kind = normalize(token), "suffix"
        else:
            continue
        a, b = m.span()
        left = STOP.split(text[max(0, a - 80) : a])[-1]
        right = STOP.split(text[b : b + 80])[0]
        local = sorted(keywords(left + " " + right))
        found.append([a, b, term, kind, local])
    return found


def actions(bank, index, k, j):
    raw = bank[k][j][2]
    return [
        {
            "Start": a,
            "End": b,
            "Raw": raw[a:b],
            "Predicate": term,
            "Kind": kind,
            "Context": local,
            "Qualified": bool(bank[k][j][4]),
        }
        for a, b, term, kind, local in index[k][j]
    ]


def build(s, notes, out):
    graphs, _ = checks(notes)
    folder = out / "actions"
    folder.mkdir()
    locks = []
    counts = []
    for scope in sorted(graphs):
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        data = {}
        count = Counter()
        for k, rows in bank.items():
            groups = [mentions(r[2]) for r in rows]
            data[k] = groups
            count["reports"] += 1
            count["multiple_statements"] += sum(bool(g) for g in groups) > 1
            for r, items in zip(rows, groups, strict=True):
                count["assertions"] += 1
                count["multi"] += len(items) > 1
                count["any"] += bool(items)
                count["qualified"] += len(items) * bool(r[4])
                for a, b, term, kind, _ in items:
                    assert 0 <= a < b <= len(r[2]) and term
                    count[kind] += 1
        path = folder / (scope + ".json")
        path.write_text(json.dumps(data, separators=(",", ":")))
        locks.append({"file": str(path.relative_to(out)), "sha256": sha(path)})
        counts.append(
            {
                "scope": scope,
                **{
                    k: count[k]
                    for k in (
                        "reports",
                        "multiple_statements",
                        "assertions",
                        "any",
                        "multi",
                        "qualified",
                        "verb",
                        "noun",
                        "suffix",
                    )
                },
            }
        )
        print(scope, flush=True)
    save(out / "index.csv", locks)
    save(out / "ingestion.csv", counts)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
