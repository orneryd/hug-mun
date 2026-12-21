"""Question-specific observation requirements and bounded source continuations."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from cursor import LIMITS, wire
from dialogue_pack import chats
from follow import Follow
from inventory import addresses
from pack_source import dump
from pool_read import read_more
from read_slot import words

PAGE = 32000
DEPTH = 4
POLICIES = ("ordinary", "type", "anchored", "guided", "guided_stop")


def requirements(q):
    types = set(q["units"])
    if len(types) > 1:
        types.discard("amount")
    return {"unit/" + t for t in types} | {"time/" + t for t in q["temporal"]}


def bind(need, unit, roles, overlap, risk):
    types = {"unit/" + unit} & need
    when = {"time/" + r for r in roles} & need
    found = types | when
    local = (
        overlap
        and (types or not any(k.startswith("unit/") for k in need))
        and (when or not any(k.startswith("time/") for k in need))
    )
    return (
        found,
        found if local and not risk else set(),
        bool(overlap and found and risk),
    )


def inspect_read(need, marks, opened):
    loose = set()
    linked = set()
    hazard = False
    for k in opened:
        if k in marks:
            a, b, w = marks[k]
            loose.update(a)
            linked.update(b)
            hazard |= w
    assert linked <= loose <= need
    return {
        "type": bool(need and loose == need),
        "anchored": bool(need and linked == need and not hazard),
        "missing": sorted(need - linked),
        "flagged": hazard,
        "supported": bool(need),
    }


def evidence(f, qi, order):
    request = f.requests[qi]["request"]
    need = requirements(request)
    terms = words(f.questions[qi]["text"])
    marks = {}
    for i in order:
        if not need or i not in f.by:
            continue
        loose, linked, hazard = set(), set(), False
        for j in f.by[i]:
            a, b, w = bind(
                need, f.types[j], f.roles[j], bool(terms & f.terms[j]), f.risks[j]
            )
            loose.update(a)
            linked.update(b)
            hazard |= w
        if loose:
            marks[f.r.keys[i]] = (loose, linked, hazard)
    return need, marks


def priorities(f, order, marks, seen, missing):
    """Prefer a missing observation, its linked turns and unresolved challenges."""
    if not missing:
        return {}
    votes = defaultdict(int)
    seeds = [i for i in order if f.r.keys[i] in seen and f.r.keys[i] in marks][:12]
    neighbors = set()
    for i in seeds:
        for chain in f.joins.get(i, ()):
            neighbors.update(chain)
        for other, _ in f.r.challenges.get(f.r.keys[i], ()):
            votes[other] = max(votes[other], 3)
    for i in order:
        key = f.r.keys[i]
        loose, linked, _risk = marks.get(key, (set(), set(), False))
        if not (missing & loose):
            continue
        weight = 1 + int(i in neighbors) + 2 * int(bool(missing & linked))
        votes[key] = max(votes[key], weight)
        if f.r.replies[i] and (i in neighbors or key in seen):
            votes[f.r.replies[i]] = weight
    return votes


def trace(f, order, first, prices, need, marks, guided):
    pairs = [
        (pos, k)
        for pos, i in enumerate(order, 1)
        for k in (f.r.keys[i], f.r.replies[i])
        if k
    ]
    state = first
    result = []
    for depth in range(DEPTH + 1):
        seen = set(state["opened"])
        info = inspect_read(need, marks, seen)
        step = {"status": info, "bytes": state["bytes"], "n": len(seen)}
        result.append(step)
        if depth == DEPTH:
            break
        votes = (
            priorities(f, order, marks, seen, set(info["missing"])) if guided else {}
        )
        queue = [(p / (1 + votes.get(k, 0)), k) for p, k in pairs if k not in seen]
        nxt = read_more(state, prices, queue, PAGE, True)
        added = nxt["opened"][len(seen) :]
        assert sum(prices[k] for k in added) == nxt["bytes"] - state["bytes"] <= PAGE
        step.update(
            more=added,
            eligible=sum(k in votes for _, k in queue),
            favored=sum(k in votes for k in added),
        )
        state = nxt
    return result


def run(s, native, baseline, out):
    dest = out / "traces"
    dest.mkdir(parents=True)
    data = {k: ts for k, ts, _ in chats(s, False)}
    with (s / "field-observations-v1/final/fields.jsonl").open() as file:
        for g in map(json.loads, file):
            scope = g["scope"]
            f = Follow(s, native, g)
            _, docs = addresses(data.pop(scope))
            prices = {
                k: len(wire([k, t["role"], t["time_anchor"], t["content"]]))
                for k, t in docs.items()
            }
            name = scope + ".json"
            controls = json.loads((baseline / "results" / name).read_text())
            answers = []
            for qi, control in enumerate(controls):
                by_cap = {}
                for cap in LIMITS:
                    order = list(map(int, f.mention[qi][: cap // 128]))
                    need, marks = evidence(f, qi, order)
                    first = control[str(cap)]["protected"]
                    plain = trace(f, order, first, prices, need, marks, False)
                    guided = trace(f, order, first, prices, need, marks, True)
                    reference = control[str(cap)]["any_cost"]
                    assert first["opened"] + plain[0]["more"] == reference["opened"]
                    assert plain[1]["bytes"] == reference["bytes"]
                    by_cap[cap] = {
                        "first": first,
                        "ordinary": plain,
                        "guided": guided,
                        "decision": None,
                    }
                answers.append(by_cap)
            assert len(answers) == 20
            (dest / name).write_text(dump(answers))
            print(scope, flush=True)
    assert not data


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
