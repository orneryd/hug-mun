"""Select source handles first. This stage has no rubric reader or date arithmetic."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots import choose, compare, motion, read, support, weights
from identity_slots_index import load_frames
from identity_slots_inputs import CONTROL, mask
from measure import save, sha
from recursive_reports import READERS, STUDY
from report_answers import prepare
from specialist_extract import fictional

ARMS = ("first", "qwen", "rank", "strict", "supported", "agree", "window")


def controls(lookup):
    sample = [lookup[mask(x)] for x in CONTROL]
    results = [compare(sample[0], x, weights(sample)) for x in sample]
    assert sample[0] == sample[1]
    assert [support(x, True) for x in results] == [
        True,
        True,
        False,
        False,
        False,
        True,
        False,
        False,
        False,
        True,
    ]
    assert results[2].conflict and results[7].negative
    assert not support(compare(sample[2], sample[-1], weights(sample)))
    assert not support(compare(sample[4], sample[-1], weights(sample)))
    return [
        {
            "case": i + 1,
            **r._asdict(),
            "supported": support(r),
            "strict": support(r, True),
        }
        for i, r in enumerate(results)
    ]


def select(s, notes, prior, lab):
    source = prior / "answer-decisions.csv"
    assert sha(source) == sha(notes / STUDY / source.name)
    fixed = {(x["name"], x["arm"], x["method"]): x for x in csv_rows(source)}
    lookup = read(lab)
    save(lab / "controls.csv", controls(lookup))
    choices = []
    links = []
    checks = []
    last = None
    graphs = {x["scope"]: x["sha"] for x in csv_rows(lab / "graphs.csv")}
    for n, arm, bank, targets, lists, _ in prepare(s, notes, prior, STUDY, READERS):
        scope = n.rsplit("-", 1)[0]
        if scope != last:
            file = lab / "frames" / (scope + ".json")
            assert sha(file) == graphs.pop(scope)
            frames = load_frames(file)
            last = scope
        records = [frames[x["turn"], x["start"], x["end"]] for x in bank]
        idf = weights(records)
        for side, target, ids in zip("ab", targets, lists, strict=True):
            meta = {"name": n, "arm": arm, "side": side}
            group = lookup[mask(target)]
            scores = [compare(group, x, idf) for x in records]
            short = [scores[i] for i in ids]
            first = int(fixed[n, arm, "first"][side]) - 1
            q = int(fixed[n, arm, "qwen"][side]) - 1
            assert first == (ids[0] if ids else -1) and (q < 0 or q in ids)
            for k, link in enumerate(scores):
                checks.append([*link[1:], support(link), support(link, True)])
                links.append(
                    {
                        **meta,
                        "id": k + 1,
                        "rank": ids.index(k) + 1 if k in ids else 0,
                        **{key: int(value) for key, value in link._asdict().items()},
                    }
                )
            best = choose(short)
            rank = ids[best] if best is not None else -1
            hard = choose(short, True)
            window = choose(scores)
            picks = {
                "first": first,
                "qwen": q,
                "rank": rank,
                "strict": ids[hard] if hard is not None else -1,
                "supported": q if q >= 0 and support(scores[q]) else -1,
                "agree": q if q == rank else -1,
                "window": window if window is not None else -1,
            }
            assert tuple(picks) == ARMS
            choices.append({**meta, **{k: v + 1 for k, v in picks.items()}})
    assert len(choices) == 800 and not graphs
    save(lab / "picks.csv", choices)
    save(lab / "link-flags.csv", links)
    (lab / "checks.jsonl").write_text("".join(json.dumps(x) + "\n" for x in checks))
    # Motion corroboration is report-level and can only veto an existing literal match.
    reports, _ = fictional(notes / "temporal-agreement")
    movement = {r["id"]: motion(lookup[mask(r["text"])]) for r in reports}
    prior_file = notes / "temporal-event-scope/local/police.csv"
    assert sha(prior_file) == next(
        row["sha256"]
        for row in csv_rows(notes / "temporal-event-scope/seal.csv")
        if row["file"] == "local/police.csv"
    )
    rows = [
        {
            **r,
            "subject": int(movement[r["report"]]),
            "checked": r["move"] if movement[r["report"]] else "0",
        }
        for r in csv_rows(prior_file)
    ]
    save(lab / "police.csv", rows)
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in (
                "masked.json",
                "doc.jsonl",
                "graphs.csv",
                "controls.csv",
                "picks.csv",
                "link-flags.csv",
                "checks.jsonl",
                "police.csv",
            )
        ],
    )


if __name__ == "__main__":
    select(*map(Path, sys.argv[1:]))
