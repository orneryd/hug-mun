"""Round-trip independent reports through embedded NornicDB then check decision fidelity."""

import json, sys, subprocess
from pathlib import Path
from contract import decide


def claim(i, obj, subject="e1", predicate="state", **kwargs):
    x = dict(
        id=i,
        subject=subject,
        predicate=predicate,
        object=obj,
        mode="assert",
        since=1,
        until=20,
        recorded=1,
        replaces="",
        document="doc-" + i,
        address="turn-1",
        quote=f"{subject} {predicate} {obj}",
    )
    x.update(kwargs)
    return x


def fixtures():
    rows = []
    cases = []

    def add(scope, items, status, basis, values=(), **kw):
        req = dict(
            scope=scope, subject="e1", predicate="state", at=5, known=10, rule="one"
        )
        req["complete"] = True
        req.update(kw)
        rows.extend(dict(x, scope=scope) for x in items)
        cases.append((req, status, sorted(basis), list(values)))

    a = claim("a", "open")
    b = claim("b", "closed")
    add("overlap", [a, b], "contradiction", "ab")
    add(
        "denial",
        [a, claim("b", "open", mode="deny", quote="e1 is not open")],
        "contradiction",
        "ab",
    )
    add("shared", [a, claim("b", "open")], "supported", "ab", ["open"])
    add("handoff", [dict(a, until=5), dict(b, since=5)], "supported", "b", ["closed"])
    add("alternative", [a, dict(b, mode="possible")], "unknown", "b")
    add("reversed", [dict(a, since=9, until=4)], "paradox", "a")
    add("missing", [dict(a, quote="")], "unknown", "a")
    add("unbound", [claim("a", "open", subject="e2")], "unknown", "")
    add("plan", [dict(a, mode="intent")], "unknown", "a")
    add("partial", [a], "unknown", "", complete=False)
    add("distinct", [a, dict(b, subject="e2")], "supported", "a", ["open"])
    add(
        "plural",
        [claim("a", "ari", predicate="member"), claim("b", "sam", predicate="member")],
        "supported",
        "ab",
        ["ari", "sam"],
        predicate="member",
        rule="many",
    )
    change = dict(b, replaces="a", recorded=8, since=4)
    add("correction", [a, change], "supported", "b", ["closed"])
    for at, known in [(5, 7), (3, 10)]:
        cases.append(
            (dict(cases[-1][0], at=at, known=known), "supported", ["a"], ["open"])
        )
    add("invalid-revision", [dict(change, replaces="z")], "unknown", "b")
    chain = [
        claim("a", "e2", predicate="before"),
        claim("b", "e3", subject="e2", predicate="before"),
    ]
    order = dict(predicate="before", rule="strict_order", target="e3")
    add("chain", chain, "supported", "ab", ["e3"], **order)
    add("cycle", chain + [claim("c", "e1", "e3", "before")], "paradox", "abc", **order)
    add("disconnected", chain[:1], "unknown", "a", **order)
    add(
        "opposed",
        chain
        + [
            claim("c", "e3", "e1", "before", mode="deny", quote="e1 did not precede e3")
        ],
        "contradiction",
        "abc",
        **order,
    )
    add("late", [dict(a, recorded=12)], "unknown", "")
    add(
        "location",
        [
            claim("a", "bay-1", predicate="place"),
            claim("b", "bay-2", predicate="place"),
        ],
        "contradiction",
        "ab",
        predicate="place",
    )
    # Do not expose scenario names to the model.
    ids = {q["scope"]: f"s{n:03}" for n, (q, *_) in enumerate(cases)}
    for q, *_ in cases:
        q["scope"] = ids[q["scope"]]
    for row in rows:
        row["scope"] = ids[row["scope"]]
    return rows, cases


def run(root):
    rows, cases = fixtures()
    with (root / "contract.log").open("w") as log:
        p = subprocess.run(
            [root / "read"], input=json.dumps(rows), capture_output=True, text=True
        )
        log.write(p.stderr)
        p.check_returncode()
    got = json.loads(
        next(s[9:] for s in p.stdout.splitlines() if s.startswith("READBACK "))
    )
    assert sorted(got, key=lambda x: (x["scope"], x["id"])) == sorted(
        rows, key=lambda x: (x["scope"], x["id"])
    )
    out = []
    for req, status, basis, values in cases:
        d = decide(got, **req)
        assert (d["status"], d["basis"], d["values"]) == (status, basis, values), d
        assert d == decide(got[::-1], **req)
        assert bool(d["question"]) == (status != "supported")
        assert all(
            x["scope"] == req["scope"] and x["recorded"] <= req["known"]
            for x in d["evidence"]
        )
        out.append(d)
    print("exact input rows", len(got), "decisions", len(out))
    (root / "contract.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
