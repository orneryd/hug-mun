"""Audit the published proxy, using reference information only after evaluation."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from line_evidence_audit import maximum, words
from measure import save
from role_match_score import records
from sequence_score import ordered
from timeline_axes import keywords


def audit(groups, bank, ref):
    turns = {option[0] for group in groups for option in group if len(option) == 1}
    evidence = {int(k[1:]): [keywords(x[2]) for x in bank[k]] for k in turns}
    combined = {k: set().union(*parts) for k, parts in evidence.items()}
    single = []
    pooled = []
    for item in ref:
        terms = words(item)
        need = max(2, (len(terms) + 1) // 2)
        single.append(
            {
                k
                for k, parts in evidence.items()
                if any(len(ws & terms) >= need for ws in parts)
            }
        )
        pooled.append({k for k, ws in combined.items() if len(ws & terms) >= need})
    n = len(ref)
    one = ordered(single)
    union = ordered(pooled)
    distinct = maximum(pooled)
    any_turn = sum(bool(x) for x in pooled)
    assert one <= union <= distinct <= min(len(turns), any_turn) <= n
    if one == n:
        reason = "complete"
    elif len(turns) < n:
        reason = "too_few_turns"
    elif any_turn < n:
        reason = "missing_words"
    elif distinct < n:
        reason = "turn_reuse"
    elif union < n:
        reason = "discussion_order"
    else:
        reason = "split_text"
    return {
        "targets": n,
        "turns": len(turns),
        "one": one,
        "pooled": union,
        "distinct": distinct,
        "any_turn": any_turn,
        "reason": reason,
    }


def run(s, out):
    old = {
        r["name"]: int(r["order"])
        for r in csv_rows(out / "question-order.csv")
        if r["stage"] == "full"
    }
    rows = []
    for name, _, w, _, _, bank, _, groups, ref in records(
        s, s / "event-spans-v1", s / "selective-open-v1/trial"
    ):
        if w != 192 or groups is None:
            continue
        row = audit(groups, bank, ref)
        assert row["one"] == old.pop(name)
        rows.append({"name": name, **row})
    assert len(rows) == 200 and not old
    save(out / "limits.csv", rows)
    print(Counter(r["reason"] for r in rows))
    print(
        {
            k: sum(r[k] for r in rows)
            for k in ("targets", "one", "pooled", "distinct", "any_turn")
        }
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
