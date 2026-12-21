"""A shorter budget can close only if the recorded walk closed within it."""

from pathlib import Path
import json, sys, math
from collections import Counter
from fresh import panel


def truth(c):
    q = c["req"]
    return sorted(
        r["id"]
        for e in c["archive"]
        for r in [e["row"]]
        if r["scope"] == q["scope"]
        and r["predicate"] == q["predicate"]
        and r["recorded"] <= q["known"]
        and (q["rule"] == "strict_order" or r["subject"] == q["subject"])
    )


def closed(t, b):
    return t["end"] in ("cutoff", "seal") and len(t["path"]) <= b


def sign(a, b):
    w = len(a - b)
    l = len(b - a)
    n = w + l
    return dict(
        gains=w,
        losses=l,
        p=min(1, 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2**n),
    )


def grade(path):
    data = list(map(json.loads, path.read_text().splitlines()))
    cases = list(panel())
    assert [d["i"] for d in data] == list(range(len(cases)))
    output = dict(
        target=Counter(c["key"][0] for c in cases),
        size=Counter(len(truth(c)) for c in cases),
        arms={},
    )
    wins = {}
    for arm in ("cursor", "fixed", "fixed_next", "learned", "stock"):
        hits = [set() for _ in range(4)]
        costs = [0] * 4
        by = Counter()
        ends = Counter()
        solo = [0, 0]
        changes = missing = bad = overrides = headers = 0
        for i, (c, d) in enumerate(zip(cases, data, strict=True)):
            runs = d["runs"][arm]
            assert len(runs) == 2
            changes += runs[0]["path"] != runs[1]["path"]
            for j, r in enumerate(runs):
                steps = r["path"]
                assert len({k for k, n in steps}) == len(steps) <= 4
                assert r["end"] != "gap"
                overrides += r["override"]
                if closed(r, 4):
                    assert r["seen"] == truth(c)
                    assert r["decision"] == c["key"]
                else:
                    assert r["decision"] == ["unknown", [], []]
                for b in range(1, 5):
                    costs[b - 1] += min(b, len(steps))
                solo[j] += closed(r, 3)
                bad += bool(
                    r["decision"][2] and (r["decision"] != c["key"] or not closed(r, 4))
                )
                if arm == "cursor":
                    missing += any(k not in d["menu"] for k, _ in steps[:3])
                    headers += min(r["headers"], 4)
            for b in range(1, 5):
                if all(closed(r, b) and r["decision"] == c["key"] for r in runs):
                    hits[b - 1].add(i)
            if i in hits[2]:
                by[c["key"][0]] += 1
                ends[runs[0]["end"]] += 1
        wins[arm] = hits[2]
        output["arms"][arm] = dict(
            exact=list(map(len, hits)),
            reads=costs,
            each=solo,
            by=by,
            ends=ends,
            changes=changes,
            unsafe=bad,
            overrides=overrides,
            misses=sorted(set(range(len(cases))) - hits[2]),
        )
        if arm == "cursor":
            output.update(outside=missing // 2, headers=headers)
    output["paired"] = {
        k: sign(wins["cursor"], w) for k, w in wins.items() if k != "cursor"
    }
    return output


if __name__ == "__main__":
    print(json.dumps(grade(Path(sys.argv[1])), indent=1))
