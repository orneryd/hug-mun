"""Grade sealed delivery matrices. A depth of 255 means unread."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from cursor import wire
from dialogue_pack import chats
from dual_pack import flatten, sources
from evaluate_events import panels_for
from grade_cursor import bootstrap
from inventory import addresses
from measure import save
from read_review import snapshot

from preference import ARMS, DEPTH, EXTRA, LIMIT

CHECKS = {"32000": (1,), "128000": (1, 4, 16, 64, 128)}
HEADER = [
    len(wire([name, [], [], []])) for name in ("unverified", "disputed", "buffering")
]


def verify(depth, spent, fees, parents, groups, loc):
    assert np.all((depth <= len(spent)) | (depth == 255)) and max(spent) <= LIMIT
    # No challenged report or reply is visible before every required endpoint.
    challenge = 255
    for k, c in groups.items():
        assert all(depth[loc[k]] == depth[loc[x]] for x in c)
        challenge = min(challenge, depth[loc[k]])
    for k, p in parents.items():
        if p in groups:
            assert depth[loc[k]] >= depth[loc[p]]
    bills = np.bincount(depth, weights=fees, minlength=256)
    carry = 0
    buffered = 0
    for j, total in enumerate(spent.tolist(), 1):
        if not total:
            assert not any(spent[j:]) and not any(bills[j : len(spent) + 1])
            break
        if not bills[j]:
            assert total > HEADER[2]
            carry += total - HEADER[2]
            buffered += 1
        else:
            assert total + carry == bills[j] + HEADER[int(j >= challenge)]
            carry = 0
    return buffered


def run(s, out):
    coverage = defaultdict(Counter)
    counts = defaultdict(Counter)
    routing = defaultdict(Counter)
    paired = defaultdict(Counter)
    per_history = defaultdict(Counter)
    audit = defaultdict(Counter)
    misses = defaultdict(Counter)
    chats_by_id = {k: (ts, meta) for k, ts, meta in chats(s, True)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            scope = g["scope"]
            ts, meta = chats_by_id.pop(scope)
            _, docs, parents, _, groups, fees = snapshot(s, scope, ts)
            ix, _ = addresses(ts)
            values = defaultdict(list)
            for k, *entry in g["values"]:
                values[k].append(entry)
            corrected = json.loads(
                (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
            )
            questions = [
                (cat, q, alt)
                for cat, qs in ast.literal_eval(meta).items()
                for q, alt in zip(qs, corrected[cat], strict=True)
            ]
            with np.load(out / "depth" / (scope + ".npz")) as z:
                data = dict(z)
            ids = data["ids"].tolist()
            assert ids == list(docs)
            loc = {k: j for j, k in enumerate(ids)}
            costs = np.array([fees[k] for k in ids])
            for i, (cat, q, alt) in enumerate(questions):
                raw = q.get("source_chat_ids")
                assert (
                    raw == alt.get("source_chat_ids")
                    and q["question"] == alt["question"]
                )
                status, _ = sources(raw, ix)
                need = (
                    {ix[x][0] for x in flatten(raw)}
                    if status in ("valid", "nonuser")
                    else set()
                )
                options = (
                    [set(ix[x]) for x in set(flatten(raw))]
                    if status == "ambiguous"
                    else []
                )
                panels = panels_for(
                    [("original", q), ("corrected", alt)],
                    docs,
                    parents,
                    values,
                    need,
                    status,
                )
                cue = str(data["cues"][i])
                for cap, steps in CHECKS.items():
                    start = data[cap + "neutral"][i]
                    missing = [k for k in need if start[loc[k]]]
                    role = {docs[k]["role"] for k in missing}
                    label = (
                        ("mixed" if len(role) > 1 else next(iter(role)))
                        if role
                        else "complete"
                        if need
                        else "excluded"
                    )
                    routing[cap, cue, label].update(n=1, remaining=len(missing))
                    for arm in ARMS + EXTRA:
                        depth = data[cap + arm][i]
                        fee = data[cap + arm + "cost"][i]
                        assert np.array_equal(depth == 0, start == 0)
                        if cue == "both" and arm == "speaker":
                            assert np.array_equal(depth, start)
                        buffer = verify(depth, fee, costs, parents, groups, loc)
                        levels = {k: int(depth[loc[k]]) for k in need}
                        required_at = max(levels.values(), default=255)
                        extras = {
                            v + "_" + m: [
                                min(depth[loc[k]] for k, *_ in ties)
                                for ties in panel.values()
                            ]
                            for (v, m), panel in panels.items()
                            if panel
                        }
                        for step in steps:
                            seen = depth <= step
                            total = int(seen.sum())
                            counts[cap, step, arm].update(
                                requests=1,
                                extra_bytes=int(fee[:step].sum()),
                                messages=total,
                                complete_history=int(total == len(ids)),
                                ambiguous_all=int(
                                    bool(options)
                                    and all(
                                        all(seen[loc[k]] for k in a) for a in options
                                    )
                                ),
                                ambiguous_one=int(
                                    bool(options)
                                    and all(
                                        any(seen[loc[k]] for k in a) for a in options
                                    )
                                ),
                                buffer_pages=buffer if step == steps[-1] else 0,
                            )
                            if not need:
                                continue
                            done = int(required_at <= step)
                            if step in (4, 64, 128):
                                complete_history = total == len(ids)
                                assert not complete_history or done
                                gain = done and required_at > 64
                                audit[step, arm].update(
                                    scored=1,
                                    broad=int(data["broad"][i]),
                                    complete=done,
                                    whole=int(complete_history),
                                    new_over_64=int(gain),
                                    new_whole=int(gain and complete_history),
                                    below_half=int(done and 2 * total < len(ids)),
                                )
                            hits = sum(v <= step for v in levels.values())
                            for metric in ("full", cat):
                                coverage[cap, step, arm, metric].update(
                                    n=1, complete=done, hits=hits, required=len(need)
                                )
                            for m, items in extras.items():
                                coverage[cap, step, arm, m].update(
                                    n=1,
                                    complete=int(max(items) <= step),
                                    hits=sum(int(v <= step) for v in items),
                                    required=len(items),
                                )
                            if step in (64, DEPTH) and not done:
                                omitted = [k for k, d in levels.items() if d > step]
                                misses[step, arm, cat].update(
                                    questions=1,
                                    missing=len(omitted),
                                    reports=sum(k not in parents for k in omitted),
                                    replies=sum(k in parents for k in omitted),
                                )
                            if arm != "neutral":
                                baseline = int(all(start[loc[k]] <= step for k in need))
                                d = done - baseline
                                paired[cap, step, arm].update(
                                    won=int(d > 0), lost=int(d < 0), equal=int(not d)
                                )
                                per_history[scope][f"{cap}+{step}", arm, "neutral"] += d
    assert not chats_by_id and len(per_history) == 100
    assert all(
        any(cue == role and count["n"] for (_, cue, _), count in routing.items())
        for role in ("user", "assistant")
    )
    save(out / "audit.csv", [dict(page=p, arm=a, **x) for (p, a), x in audit.items()])
    bootstrap(per_history, out)
    save(
        out / "coverage.csv",
        [
            dict(cap=c, page=p, arm=a, metric=m, **x)
            for (c, p, a, m), x in coverage.items()
        ],
    )
    save(
        out / "delivery.csv",
        [dict(cap=c, page=p, arm=a, **x) for (c, p, a), x in counts.items()],
    )
    save(
        out / "roles.csv",
        [dict(cap=c, cue=a, missing=m, **x) for (c, a, m), x in routing.items()],
    )
    save(
        out / "changes.csv",
        [dict(cap=c, page=p, arm=a, **x) for (c, p, a), x in paired.items()],
    )
    save(
        out / "unread.csv",
        [dict(page=p, arm=a, category=b, **x) for (p, a, b), x in misses.items()],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
