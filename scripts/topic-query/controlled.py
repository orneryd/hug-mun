"""Compile a small exact grammar before projecting any search hints."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save
from request import compile_request

from topic import COUNT, parse


def compile_plan(text, cut, visible):
    q = parse(text)
    # Only an entire, separate trailing display request may be discarded.
    core, mark, tail = q.original.strip().partition("?")
    if not mark or (tail.strip() and not COUNT.fullmatch(tail.strip().rstrip("."))):
        return {"status": "clarify_operation"}
    match = re.fullmatch(
        r"Compare the reported times of (.+?) and (.+)", core, re.IGNORECASE
    )
    if not match:
        return compile_request(core + "?", cut, visible)
    bound = [
        compile_request("When was " + alias + "?", cut, visible)
        for alias in match.groups()
    ]
    if any(x["status"] != "read" for x in bound):
        return {"status": "resolve_identity"}
    left, right = [b["params"]["slot"] for b in bound]
    if left == right:
        return {"status": "resolve_identity"}
    return {
        "status": "read",
        "params": {
            "slot": "/".join(sorted([left, right])),
            "known": cut,
            "field": "order",
        },
        "reverse": left > right,
    }


def present(plan, row):
    """Return the entire domain, with comparison signs in requested order."""
    p = plan["params"]
    assert row["field"] == p["field"] and row["slot"] == p["slot"]
    assert row["since"] <= p["known"] and (
        row["stop"] is None or p["known"] < row["stop"]
    )
    if not plan.get("reverse"):
        return row
    return {
        **row,
        "slot": "/".join(reversed(row["slot"].split("/"))),
        "value": None if row["value"] is None else str(-int(row["value"])),
        "alternatives": [str(x) for x in sorted(-int(t) for t in row["alternatives"])],
    }


def run(out):
    times = json.loads((out / "domains.json").read_text())["receipts"]
    views = json.loads((out / "views.json").read_text())
    results = defaultdict(Counter)

    def visible(t):
        return {
            "report " + k: [k] for k, at in times.items() if "/" not in k and at <= t
        }

    for slot, at in times.items():
        if "/" in slot:
            a, b = slot.split("/")
            tests = [
                ("order", f"Compare the reported times of report {a} and report {b}?")
            ]
        else:
            tests = [
                ("minute", f"When was report {slot}?"),
                ("actor", f"Which vehicle was in report {slot}?"),
                ("joint", f"Which vehicle and minute were in report {slot}?"),
            ]
        for field, text in tests:
            assert (
                compile_plan(text, at - 1, visible(at - 1))["status"]
                == "resolve_identity"
            )
            for stage, t in [
                ("receipt", at),
                ("final", max(times.values())),
                ("later", 31),
            ]:
                answers = []
                for request in (text, text + " Show one item."):
                    plan = compile_plan(request, t, visible(t))
                    p = plan["params"]
                    assert p == {"slot": slot, "field": field, "known": t}
                    (row,) = [
                        x
                        for x in views
                        if x["slot"] == p["slot"]
                        and x["field"] == p["field"]
                        and x["since"] <= t
                        and (x["stop"] is None or x["stop"] > t)
                    ]
                    answers.append(present(plan, row))
                assert answers[0] == answers[1] == row
                assert (row["value"] is None) == (len(row["alternatives"]) != 1)
                swapped = 0
                if field == "order":
                    inverse = compile_plan(
                        f"Compare the reported times of report {b} and report {a}?",
                        t,
                        visible(t),
                    )
                    rev = present(inverse, row)
                    assert rev["slot"] == b + "/" + a and sorted(
                        int(x) for x in rev["alternatives"]
                    ) == sorted(-int(x) for x in row["alternatives"])
                    assert rev["value"] == (
                        None if row["value"] is None else str(-int(row["value"]))
                    )
                    swapped = 1
                results[stage, field].update(
                    request_pairs=1,
                    unchanged=1,
                    open=int(row["status"] == "open"),
                    conditional=int(row["status"] == "conditional"),
                    retained_options=len(row["alternatives"]),
                    reverse_checked=swapped,
                )
    save(
        out / "controlled.csv",
        [dict(stage=k[0], field=k[1], **v) for k, v in results.items()],
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
