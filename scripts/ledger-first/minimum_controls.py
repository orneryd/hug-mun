"""Challenge the identifiability assumptions, then read a projected trusted change."""

import itertools
import sys
from pathlib import Path

from identity_history import replay
from measure import save
from minimum_evidence import field, item, mention, resolver, subsets, trial

RED = field("color", "red")
BLUE = field("color", "blue")
MTB = field("frame", "mountain")
ROAD = field("frame", "road")
KEY = field("id", "A")
BIKES = [item("A", [RED, MTB]), item("B", [RED, ROAD]), item("C", [BLUE, MTB])]


def controls(gate, out):
    a, _b, c = BIKES
    twin = item("D", a["attributes"])
    tag = field("shop_tag", "13")
    rows = []
    inputs = []

    def check(
        name, inventory, fs, expected=None, n=None, *, complete=True, truth="A", **meta
    ):
        inputs.append(mention(inventory, fs, complete=complete, **meta))
        rows.append(
            {"case": name, "truth": truth, "expected_key": expected, "expected_min": n}
        )

    check("red only", BIKES, [RED])
    check("mountain only", BIKES, [MTB])
    check("red mountain", BIKES, [RED, MTB], "A", 2)
    check("copy red ten times", BIKES, [RED] * 10)
    check("duplicate evidence", BIKES, [RED, MTB, RED], "A", 2)
    check("contradictory color", BIKES, [RED, BLUE])
    check("conflict despite key", BIKES, [KEY, BLUE])
    check("known key", BIKES, [KEY], "A", 1, complete=False)
    check(
        "key absent from registry", BIKES, [field("id", "D")], complete=False, truth="D"
    )
    check("unknown is not mismatch", [a, item("D")], [RED, MTB])
    check("identical twins", [a, twin], [RED, MTB])
    check("hidden twin open", [a], [RED, MTB], complete=False, truth="D")
    check("false completeness declaration", [a], [RED, MTB], "A", 0, truth="D")
    check("false key attestation", BIKES, [KEY], "A", 1, truth="B", complete=False)
    check("duplicate active key", [a, a], [KEY])
    check("blank fact", BIKES, [field("id", "")])
    check("other owner", [item("A", owner="visitor")], [KEY], complete=False)
    check("other scope", [item("A", scope="other")], [KEY], complete=False)
    check("other kind", [item("A", kind="car")], [KEY], complete=False)
    check("missing source", [a], [KEY], source="")
    check("owner absent", [a], [KEY], owner="")
    check("before lifetime", [item("A", since=3)], [KEY], day=2)
    check("start inclusive", [item("A", since=3)], [KEY], "A", 1, day=3, complete=False)
    check("end exclusive", [item("A", untilDay=3)], [KEY], day=3)
    check(
        "reissued tag without key",
        [item("A", [tag], untilDay=3), item("B", [tag], since=3), c],
        [tag],
        day=3,
        truth="B",
    )
    for r, got in zip(rows, gate(inputs)["mentions"], strict=True):
        assert (
            got["key"] == r["expected_key"] and got["minimum"] == r["expected_min"]
        ), (r, got)
        r["actual_key"] = got["key"]
        r["minimum"] = got["minimum"]
        r["false_confirmation"] = int(
            got["key"] is not None and got["key"] != r["truth"]
        )
    save(out / "controls.csv", rows)


def intersection(gate, out):
    # Both mentions share the same registry. The two independent, trusted
    # yes/no attributes select a different subset for each mention.
    sets = [s for s in subsets("ABC") if s]
    data = list(itertools.product(sets, repeat=2))
    tests = []
    for left, right in data:
        inventory = [
            item(k, [field("L", str(k in left)), field("R", str(k in right))])
            for k in "ABC"
        ]
        x = mention(inventory, [field("L", "True")], complete=True)
        y = mention(inventory, [field("R", "True")], complete=True, source="e2.0")
        tests.append(trial(x, y))
    results = gate(trials=tests)["trials"]
    rows = []
    for (left, right), r in zip(data, results, strict=True):
        possible = list(itertools.product(left, right))
        naive = len(set(left) & set(right)) == 1
        verified = r["verdict"] == "verified"
        same = sum(a == b for a, b in possible)
        assert verified == (same == len(possible))
        rows.append(
            {
                "left": "".join(left),
                "right": "".join(right),
                "worlds": len(possible),
                "same": same,
                "intersection_accepts": int(naive),
                "verified": int(verified),
                "intersection_errors": (len(possible) - same) * naive,
                "policy_errors": (len(possible) - same) * verified,
            }
        )
    save(out / "intersection.csv", rows)
    print({k: sum(r[k] for r in rows) for k in rows[0] if k not in ("left", "right")})


def relative(gate, out):
    universe = list(itertools.product(range(3), repeat=2))
    cases = list(subsets(universe))
    results = gate(relations=cases)["relations"]
    assert len(results) == 512 and results[0] is None
    summary = {}
    for worlds, decision in zip(cases[1:], results[1:], strict=True):
        same = sum(a == b for a, b in worlds)
        expected = True if same == len(worlds) else False if not same else None
        assert decision is expected
        named = len({a for a, b in worlds} | {b for a, b in worlds}) == 1
        count = summary.setdefault(
            len(worlds),
            {
                "alternatives": len(worlds),
                "relations": 0,
                "same": 0,
                "different": 0,
                "unknown": 0,
                "same_named": 0,
            },
        )
        count["relations"] += 1
        count[{True: "same", False: "different", None: "unknown"}[decision]] += 1
        count["same_named"] += int(named)
    save(out / "relative.csv", list(summary.values()))


def stored(gate, probe, out):
    texts = ["broken", "fixed"]
    corpus = {
        "scope": "test",
        "messages": [
            {
                "turn": i,
                "events": [{"offset": 0, "stop": len(t), "quote": t, "topic": "bike"}],
            }
            for i, t in enumerate(texts, 1)
        ],
    }
    queries = [
        {"subject": k, "field": "status", "day": 5, "known": known}
        for k, known in [("A", 5), ("A", 6), ("B", 6), ("C", 6)]
    ]
    claims = [
        {
            "id": str(i),
            "source": f"e{i}.0",
            "subject": "A",
            "field": "status",
            "scope": "test",
            "owner": "speaker",
            "since": since,
            "recorded": reported,
            "revises": "",
            "value": texts[i - 1],
        }
        for i, (since, reported) in enumerate([(1, 1), (4, 6)], 1)
    ]
    anchor = mention(BIKES, [KEY], source="registry/1")
    first = trial(anchor, mention(BIKES, [KEY]), auth=claims, change=claims[0])
    prior = gate(trials=[first])["trials"][0]["history"]
    assert prior == claims[:1]
    rows = []

    def attempt(
        name, fs, ok=False, *, complete=True, day=4, vote="same", approved=True
    ):
        b = mention(BIKES, fs, complete=complete, source="e2.0", day=day)
        test = trial(
            anchor,
            b,
            prior=prior,
            auth=claims if approved else [],
            change=claims[1],
            vote=vote,
        )
        result = gate(trials=[test])["trials"][0]
        history = result["history"]
        assert history == (claims[::-1] if ok else prior), name
        counts, *answers = replay(probe, corpus, queries, history)
        assert counts["Claim"] == 1 + ok
        assert counts.get("PRECEDES", 0) == int(ok)
        old = [[1, "broken", "v/1", "broken"]]
        new = [[4, "fixed", "v/2", "fixed"]]
        assert answers[:2] == [old, new if ok else old] and all(
            not r for r in answers[2:]
        ), (name, answers)
        rows.append(
            {
                "condition": name,
                "verdict": result["verdict"],
                "written": int(ok),
                "claims": counts["Claim"],
                "known_day5": answers[0][0][1],
                "known_day6": answers[1][0][1],
                "other_bike_rows": sum(len(r or []) for r in answers[2:]),
            }
        )

    attempt("red", [RED])
    attempt("mountain", [MTB])
    attempt("red mountain", [RED, MTB], True)
    attempt("red mountain open", [RED, MTB], complete=False)
    attempt("stable key open", [KEY], True, complete=False)
    attempt("different key", [field("id", "B")])
    attempt("key without approval", [KEY], approved=False)
    attempt("key on wrong day", [KEY], day=3)
    attempt("same key with veto", [KEY], vote="different")
    save(out / "readback.csv", rows)


if __name__ == "__main__":
    with resolver() as gate:
        dest = Path(sys.argv[2])
        controls(gate, dest)
        intersection(gate, dest)
        relative(gate, dest)
        stored(gate, Path(sys.argv[1]), dest)
