"""Exact decision, assertion IDs and values required across both candidate orders."""

import math, json, sys
from collections import Counter
from pathlib import Path
from cases import cases


def matches(state, key):
    return [state["status"], state["basis"], state["values"]] == key


def sign(w, l):
    n = w + l
    return min(1, 2 * sum(math.comb(n, k) for k in range(min(w, l) + 1)) / 2**n)


def grade(path):
    data = list(map(json.loads, path.read_text().splitlines()))
    panel = cases()
    assert [r["i"] for r in data] == list(range(len(panel)))
    expected = [c["key"] for c in panel]
    summary = dict(targets=Counter(k[0] for k in expected), arms={})
    success = {}
    for arm in ["ask", "guided", "fixed", "learned", "qwen"]:
        ok = set()
        first = reads = bad = miss = order = override = early = disagree = useful = 0
        by = Counter()
        fail = []
        for i, (rec, key) in enumerate(zip(data, expected, strict=True)):
            runs = rec["runs"][arm]
            assert len(runs) == 2
            pair = []
            for r in runs:
                steps = r["states"]
                trail = r["opened"]
                assert (
                    len(set(trail)) == len(trail) <= 2 and len(steps) == len(trail) + 1
                )
                assert all(0 <= k < 4 for k in trail)
                assert all(s["left"] > 0 for s in steps[:-1])
                reads += len(trail)
                early += int(bool(steps[-1]["left"]) and len(trail) < 2)
                override += sum(s["overridden"] for s in steps)
                bad += sum(
                    s["status"] == "supported" and not matches(s, key) for s in steps
                )
                assert all(
                    not s["left"] or (s["status"] == "unknown" and not s["values"])
                    for s in steps
                )
                useful += steps[0]["left"] - steps[-1]["left"]
                pair.append(matches(steps[-1], key))
            order += runs[0]["opened"] != runs[1]["opened"]
            disagree += pair[0] != pair[1]
            first += all(
                matches(r["states"][min(1, len(r["opened"]))], key) for r in runs
            )
            if all(pair):
                ok.add(i)
                by[key[0]] += 1
            else:
                fail.append(i)
                miss += key[0] in ("contradiction", "paradox")
        success[arm] = ok
        summary["arms"][arm] = dict(
            exact=len(ok),
            first=first,
            by=by,
            reads=reads,
            mean=round(reads / (len(panel) * 2), 3),
            useful=useful,
            unsafe=bad,
            missed_dispute=miss,
            order_change=order,
            score_change=disagree,
            overrides=override,
            early=early,
            failed=fail,
        )
    a, b = success["learned"], success["fixed"]
    summary["paired"] = dict(
        gained=sorted(a - b), lost=sorted(b - a), p=sign(len(a - b), len(b - a))
    )
    return summary


if __name__ == "__main__":
    print(json.dumps(grade(Path(sys.argv[1])), indent=1))
