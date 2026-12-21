"""Exploratory graph stress test with simultaneous defects and corrections."""

import json, sys, itertools
from pathlib import Path
from policy import choose, observe, unpack
from learn import samples, decide


def boundary():
    for rule in ["one", "many", "strict_order"]:
        start = "oak"
        target = "sap"
        order = rule == "strict_order"
        req = dict(
            scope="run", subject=start, rule=rule, at=12, known=31, predicate="rel"
        )
        if order:
            req["target"] = target

        # Include self loops, missing evidence and interacting defects.
        def row(i, subject=start, value=target, **kw):
            return dict(
                dict(
                    scope="run",
                    subject=subject,
                    predicate="rel",
                    object=value,
                    id=i,
                    mode="assert",
                    document="doc",
                    address=i,
                    quote="record",
                    recorded=3,
                    since=1,
                    until=16,
                    replaces="",
                ),
                **kw,
            )

        choices = [
            row("r"),
            row("s", value="pine"),
            row("t", subject="pine" if order else start, value=target),
            row("u", subject=target if order else start, value=start),
            row("v", mode="deny"),
            row("w", mode="deny", value="pine"),
            row("x", since=20),
            row("y", quote=""),
            row("z", replaces="gone", recorded=5, value="pine"),
            row("m", replaces="r", recorded=6, value="lime"),
            row("n", value=start),
        ]
        for flags in itertools.product([False, True], repeat=len(choices)):
            rows = [r for r, b in zip(choices, flags) if b]
            for complete in (False, True):
                yield dict(req, complete=complete), rows


def check(root):
    seen = set(map(tuple, samples(733, 16000)[0]))
    weights = unpack(root / "policy8.bin", 8)
    total = novel = correct = safe_errors = novel_ok = 0
    errors = {}
    patterns = set()
    for req, rows in boundary():
        d = decide(rows, **req)
        obs = observe(req, rows)
        key = tuple(obs.values())
        patterns.add(key)
        expectation = "ABCD"[
            ["supported", "unknown", "contradiction", "paradox"].index(d["status"])
        ]
        guess = choose(obs, weights)
        total += 1
        novel += key not in seen
        correct += guess == expectation
        novel_ok += key not in seen and guess == expectation
        safe_errors += guess == "A" and expectation != "A"
        if guess != expectation:
            errors.setdefault(
                str(key),
                dict(
                    inputs=obs,
                    expected=expectation,
                    got=guess,
                    rule=req["rule"],
                    reports=[r["id"] for r in rows],
                ),
            )
    return dict(
        n=total,
        correct=correct,
        novel=novel,
        novel_ok=novel_ok,
        patterns=len(patterns),
        novel_patterns=len(patterns - seen),
        false_answer=safe_errors,
        counterexamples=list(errors.values()),
    )


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=1))
