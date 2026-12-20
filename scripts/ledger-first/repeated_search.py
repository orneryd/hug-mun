"""Choose source handles before opening the blind evaluation records."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from role_match import order
from role_match_boost import candidates
from role_match_inputs import bundles
from timeline_axes import index, keywords

STUDY = "temporal-repeated-events"
PREV = "temporal-actor-context"
BASES = ("protected", "turns", "all", "words")
PAIRS = {m: m + "_fields" for m in BASES[:-1]}
METHODS = (*BASES, *PAIRS.values())
COMP = (
    ("protected", "protected_fields"),
    ("protected", "turns"),
    ("protected", "all"),
    ("turns", "all"),
    ("words", "all"),
    ("turns", "turns_fields"),
    ("all", "all_fields"),
    ("protected", "all_fields"),
)


def shortlist(scores, visible):
    base = {a: x + y for a, (x, y) in scores.items()}
    return {
        "turns": order({a: v for a, v in base.items() if a[0] in visible})[:3],
        "all": order(base)[:3],
        "words": order({a: x for a, (x, _) in scores.items()})[:3],
    }


def search(s, notes, base, axes, packets, actor, out):
    verify(notes, actor, "protected-seal.csv", PREV)
    frozen = load(actor / "choices.json")
    result = {}
    texts = set()
    for scope, views in bundles(s, notes, base, axes, packets):
        bank = {
            int(k): v for k, v in load(base / "graph" / (scope + ".json"))[1].items()
        }
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        want = {
            w
            for q, draft, _ in views.values()
            for t in [q, *draft]
            for w in keywords(t)
        }
        idx = index(bank, want)
        for key, (q, draft, mat) in views.items():
            item = blind[int(key.rsplit("_", 1)[0].rsplit("-", 1)[1]) - 1]
            assert item["question"] == q and len(item["ranks"]) <= 24
            ranks = {int(k[1:]): i for i, k in enumerate(item["ranks"], 1)}
            visible = {int(k[1:]) for k in mat}
            rows = {"protected": frozen.pop(key)["protected"]}
            for i, query in enumerate([q, *draft]):
                texts.add(query)
                for t, j in rows["protected"][i]:
                    texts.add(mat["u" + str(t)][j][2])
                for m, picks in shortlist(
                    candidates(query, *idx, ranks), visible
                ).items():
                    rows.setdefault(m, []).append(picks)
                    if m in PAIRS:
                        texts.update(bank[t][j][2] for t, j in picks)
            result[key] = rows
        print(scope, len(texts), flush=True)
    assert len(result) == 4000 and not frozen
    for r in csv_rows(notes / STUDY / "controls.csv"):
        texts.update(r[k] for k in ("query", "first", "second"))
    texts.update(r["text"] for r in csv_rows(notes / "temporal-agreement/reports.csv"))
    for name, obj in (("texts.json", sorted(texts)), ("shortlist.json", result)):
        (out / name).write_text(json.dumps(obj, separators=(",", ":")))
    save(
        out / "inputs.csv",
        [{"file": k, "sha256": sha(out / k)} for k in ("texts.json", "shortlist.json")],
    )


if __name__ == "__main__":
    search(*map(Path, sys.argv[1:]))
