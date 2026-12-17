"""Synthetic trusted changes only. Check every recorded prefix through Cypher."""

import sys
from pathlib import Path

from identity_history import replay
from measure import save
from occurrence import event, gate


def cues(intent="report", **facts):
    return {
        "intent": intent,
        **dict.fromkeys(
            (
                "asserted",
                "attempted",
                "denied",
                "success",
                "failure",
                "mixed",
                "changed",
                "unchanged",
            ),
            False,
        ),
        **facts,
    }


def change(field, value):
    return {"subject": "bike", "field": field, "value": value, "evidence": "inspection"}


def permit(e):
    return {"source": e["source"], "recorded": e["recorded"], "exact": e["proposed"]}


def scenario():
    fixed = change("status", "working")
    return [
        (
            "The bicycle broke.",
            cues(asserted=True, changed=True),
            [change("status", "broken")],
        ),
        ("Please repair it.", cues("request", success=True, changed=True), [fixed]),
        (
            "I tried. The repair failed and nothing changed.",
            cues(attempted=True, failure=True, unchanged=True),
            [fixed],
        ),
        (
            "I ordered a replacement successfully.",
            cues(asserted=True, success=True),
            [fixed],
        ),
        (
            "The second attempt failed and damaged the frame.",
            cues(attempted=True, failure=True, changed=True),
            [change("frame", "damaged")],
        ),
        (
            "The frame was partly repaired. The chain was replaced.",
            cues(attempted=True, mixed=True, changed=True),
            [change("frame", "patched"), change("chain", "replaced")],
        ),
        (
            "I tested it successfully. It works now.",
            cues(asserted=True, success=True, changed=True),
            [fixed],
        ),
    ]


def check(work, out):
    spec = scenario()
    events = [event(i, f"e{i}.0", c, u) for i, (_, c, u) in enumerate(spec, 1)]
    approvals = list(map(permit, events))
    fields = ["status", "frame", "chain"]
    reads = [
        {"known": i, "subject": "bike", "field": f}
        for i in range(len(spec) + 1)
        for f in fields
    ]
    with gate() as evaluate:
        got = evaluate(events, approvals, reads)
        assert got == evaluate(events * 2, approvals, reads)
        assert all(not w for _, (_, w) in evaluate(events)["rows"])
    messages = []
    changes = []
    rows = []
    for (i, (decision, writes)), (quote, c, _) in zip(got["rows"], spec, strict=True):
        messages.append(
            {
                "turn": i,
                "events": [
                    {"offset": 0, "stop": len(quote), "quote": quote, "topic": "bike"}
                ],
            }
        )
        for x in writes:
            changes.append(
                {
                    "id": str(len(changes) + 1),
                    "scope": "demo",
                    "owner": "speaker",
                    "source": f"e{i}.0",
                    "subject": "bike",
                    "field": x["field"],
                    "value": x["value"],
                    "since": i,
                    "recorded": i,
                    "revises": "",
                }
            )
        rows.append(
            {
                "step": i,
                "report": quote,
                "intent": c["intent"],
                **decision,
                "writes": len(writes),
                **dict(zip(fields, got["answers"][3 * i : 3 * i + 3], strict=True)),
            }
        )
    assert [r["writes"] for r in rows] == [1, 0, 0, 0, 1, 2, 1]
    assert [r["status"] for r in rows] == ["broken"] * 6 + ["working"]
    assert [r["frame"] for r in rows] == [None] * 4 + ["damaged", "patched", "patched"]
    assert [r["chain"] for r in rows] == [None] * 5 + ["replaced", "replaced"]
    counts, *actual = replay(
        work / "chain",
        {"scope": "demo", "messages": messages},
        [{**r, "day": 7} for r in reads],
        list(reversed(changes)),
    )
    assert counts["Observation"] == 7 and counts["Claim"] == 5
    for answer, raw in zip(got["answers"], actual, strict=True):
        assert (raw[0][1] if raw else None) == answer
        if raw:
            assert raw[0][3] == spec[raw[0][0] - 1][0]
    save(out / "history.csv", rows)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
