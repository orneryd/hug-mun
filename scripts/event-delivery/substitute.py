"""Use only the frozen ingestion index for substitution and keep all additional records intact."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from cursor import LIMITS, wire
from dialogue_pack import chats
from inventory import addresses
from measure import save
from pack_source import dump
from page import Reader

TESTS = ("review", "users", "indexed", "fixed", "notice")
ARMS = ("whole", *TESTS)


def allowed(cut, fields, challenged):
    return (
        bool(cut)
        and not challenged
        and all(cut[0] <= x < y <= cut[1] for x, y in fields)
    )


def notice(key, cut, actions):
    """An independently addressable JSON line, or a veto on shortening."""
    left, right = cut
    skipped = 0
    for action in actions:
        if left <= action[2] < action[3] <= right:
            continue
        if "negative_cue" in action[7]:
            return None
        skipped += 1
    return wire([key, "read_source", "omitted_predicates", skipped])


def choose(
    baseline,
    candidates,
    prices,
    extras,
    users,
    fields,
    challenged,
    cap,
    stats,
    actions=None,
):
    result = {"whole": baseline}
    opened = {k for k, _, _ in baseline}
    excerpts = {
        k: (price, span) for k, price, span in candidates if k in opened and span
    }
    for arm in TESTS:
        fixed = baseline if arm == "review" else result["review"]
        taken = {k for k, _, _ in fixed}
        rows = []
        room = cap
        for k, _, _ in fixed:
            fee, span = prices[k], None
            if (
                arm != "review"
                and k in excerpts
                and (arm == "users" and k in users or fields.get(k))
            ):
                p, cut = excerpts[k]
                if arm == "notice":
                    extra = (
                        notice(k, cut, actions[k])
                        if actions is not None and k in actions
                        else None
                    )
                    p = fee if extra is None else p + len(extra)
                if p < fee and allowed(cut, fields.get(k, ()), k in challenged):
                    fee, span = p, cut
            if fee <= room:
                rows.append([k, fee, span])
                room -= fee
        count = len(rows)
        assert arm == "review" or count == len(fixed)
        if arm != "fixed" and room >= 16:
            for k in [*(k for k, _, _ in baseline if k not in taken), *extras]:
                if k not in taken and prices[k] <= room:
                    rows.append([k, prices[k], None])
                    room -= prices[k]
                    if room < 16:
                        break
        stats[cap, arm].update(
            requests=1,
            substitutions=sum(bool(row[2]) for row in rows),
            base_missing=len(fixed) - count,
            added=len(rows) - count,
        )
        result[arm] = rows
    return result


def run(s, native, main, out):
    dest = out / "results"
    dest.mkdir(parents=True)
    disputes = json.loads((s / "action-rows-v1/replay/disputes.json").read_text())
    stats = defaultdict(Counter)
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        _, docs = addresses(ts)
        parents = {a: u for u, a in zip(r.keys, r.replies, strict=True) if a}
        users = set(r.keys)
        fields = defaultdict(list)
        for x in json.loads((native / "bindings" / name).read_text()):
            fields[x["Source"]].append((x["Lo"], x["Hi"]))
        challenged = set()
        fees = {}
        full = {}
        for k, t in docs.items():
            row = [k, t["role"], t["time_anchor"], t["content"]]
            full[k] = len(wire(row))
            links = disputes[scope].get(parents.get(k, k))
            if links:
                challenged.add(k)
                row.extend(["review", links])
            fees[k] = len(wire(row))
        actions = json.loads((s / "action-rows-v1/replay/spans" / name).read_text())[
            "spans"
        ]
        original = json.loads((main / "results" / name).read_text())
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranks = z["mention"]
        results = []
        for packet, seq in zip(original, ranks, strict=True):
            result = {}
            for cap in LIMITS:
                base = packet[str(cap)]
                opened = {k for k, _, _ in base["whole"]}
                rest = sorted(
                    (max(1, i - 2) * full[k], i, side, k)
                    for i, j in enumerate(seq[: cap // 128])
                    for side, k in enumerate((r.keys[j], r.replies[j]))
                    if k and k not in opened
                )
                result[cap] = choose(
                    base["whole"],
                    base["event"],
                    fees,
                    [x[-1] for x in rest],
                    users,
                    fields,
                    challenged,
                    cap,
                    stats,
                    actions,
                )
            results.append(result)
        (dest / name).write_text(dump(results))
    save(out / "activity.csv", [dict(cap=c, arm=a, **v) for (c, a), v in stats.items()])
    cases = json.loads((main / "incidents.json").read_text())
    assert len(cases) == 540 and all(not c["partial"] for c in cases)
    controls = {
        (r["stage"], r["cap"], r["source"]): r for r in cases if r["arm"] == "whole"
    }
    assert len(controls) == 108
    assert all(
        {**r, "arm": "whole"} == controls[r["stage"], r["cap"], r["source"]]
        for r in cases
    )
    (out / "incidents.json").write_text(
        json.dumps(
            [{**r, "arm": a} for r in controls.values() for a in ARMS], sort_keys=True
        )
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
