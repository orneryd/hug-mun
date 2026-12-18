"""Post hoc cross-report and explicit scheduling controls, outside scoring."""

import json
import re
import subprocess
import sys
from contextlib import closing
from datetime import date
from pathlib import Path

from epoch_ingest import PERIOD, STAMP, classify, client, extract, load
from epoch_trial import LEAN
from measure import save

PREVIOUS = "Project Red finished design on 2024-03-01."
CASES = [
    (PREVIOUS, "Project Red immediately entered testing for two weeks."),
    (PREVIOUS, "Project Blue immediately entered testing for two weeks."),
    (PREVIOUS, "Project Red entered testing for two weeks."),
    (PREVIOUS, "Project Red later entered testing for two weeks."),
    (
        "Project Red should finish design by 2024-03-01.",
        "Project Red immediately entered testing for two weeks.",
    ),
    (
        PREVIOUS,
        "Project Red immediately entered testing for two weeks, or maybe three.",
    ),
]


def pair(scope, prior, t, text):
    i, prev = prior
    stamp = STAMP.search(prev)
    period = PERIOD.search(text)
    if not stamp or not period or STAMP.search(text):
        return None
    # Isolate the current duration from any length mentioned in the prior turn.
    anchor = stamp[0]
    r = extract(scope, t, anchor + "\n" + text)
    if r is None:
        return None
    a = re.fullmatch(
        r"Project (\w+) (?:finished|completed|ended) [\w -]+ on "
        + re.escape(anchor)
        + r"\.?",
        prev,
    )
    b = re.fullmatch(
        r"Project (\w+) immediately (?:entered|started|began) [\w -]+ for "
        + re.escape(period[0])
        + r"\.?",
        text,
    )
    x = a[1] if a else ""
    y = b[1] if b else ""
    data = {
        "previous": prev[max(0, stamp.start() - 220) : stamp.end() + 100],
        "current": text[max(0, period.start() - 160) : period.end() + 100],
        "date": anchor,
        "duration": period[0],
    }
    r.update(
        direct=False,
        clean=bool(b),
        ended=bool(a),
        immediate=bool(b),
        same=bool(x and x == y),
        data=data,
    )
    return {
        "priorScope": scope,
        "priorSubject": x,
        "subject": y,
        "priorTurn": i,
        "priorEnd": r["day"],
        "schedule": False,
        "span": r,
    }


def clean(r):
    return {
        k: r[k]
        for k in (
            "scope",
            "turn",
            "day",
            "amount",
            "factor",
            "role",
            "clean",
            "same",
            "direct",
            "ended",
            "immediate",
        )
    }


def scheduled(r, text):
    if (
        r["role"] != "S"
        or len(STAMP.findall(text)) != 1
        or len(PERIOD.findall(text)) != 1
    ):
        return False
    day, span = re.escape(r["literal"]), re.escape(r["span"])
    return bool(
        re.search(
            r"\b(?:starting "
            + day
            + r",? lasting "
            + span
            + "|for "
            + span
            + " starting "
            + day
            + r")\b",
            text,
            re.IGNORECASE,
        )
        and not re.search(
            r"\b(?:about|maybe|not|over|approximately|up to|if)\b(?= (?:starting|lasting|\d+ (?:week|day)))",
            text,
            re.IGNORECASE,
        )
    )


def prepare(base, lab):
    edges = []
    direct = []
    for r in load(lab / "durations.json"):
        if r["scope"] == "synthetic":
            continue
        text = dict(load(base / "inputs" / (r["scope"] + ".json")))[r["turn"]]
        if scheduled(r, text):
            s = clean(r)
            s.update(same=True, clean=True, direct=True)
            direct.append(
                {
                    "priorScope": "",
                    "priorSubject": "",
                    "subject": "",
                    "priorTurn": 0,
                    "priorEnd": 0,
                    "schedule": True,
                    "span": s,
                }
            )
    for path in sorted((base / "inputs").glob("*-??.json")):
        prev = None
        for t, text in load(path):
            if prev and (edge := pair(path.stem, prev, t, text)):
                edges.append(edge)
            prev = (t, text)
    edges.extend(
        pair("fixture" + str(i), (1, prev), 2, text)
        for i, (prev, text) in enumerate(CASES, 1)
    )
    with closing(client("reader")) as c:
        for i, e in enumerate(edges):
            r = e["span"]
            result = classify(c, lab / "duration-cache", r.pop("data"))
            r.update(result)
            e["key"] = result["key"]
            e["span"] = clean(r)
            print(i + 1, r["scope"], r["role"], flush=True)
    matched = edges[-len(CASES)]
    edges.append(
        dict(
            matched,
            priorScope="typed",
            span=dict(matched["span"], scope="typed", role="H"),
            key="typed",
        )
    )
    edges.extend(direct)
    payload = json.dumps(edges)
    (lab / "bridges.json").write_text(payload)
    result = subprocess.run(
        ["lean", "--run", str(LEAN.with_name("BridgeMain.lean"))],
        input=payload + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    (lab / "bridge-lean.json").write_text(result.stdout)


def audit(lab):
    result = load(lab / "bridge-cypher.json")
    assert result == load(lab / "bridge-lean.json")
    rows = []
    for e, (end, projected) in zip(load(lab / "bridges.json"), result, strict=True):
        s = e["span"]
        rows.append(
            {
                "scope": s["scope"],
                "turn": s["turn"],
                "schedule": int(e["schedule"]),
                "role": s["role"],
                "request": e.get("key", "prior"),
                "previous": e["priorTurn"],
                "duration": s["amount"] * s["factor"],
                "admitted": int(end is not None),
                "projected": int(projected is not None),
                "stop": date.fromordinal(end or projected).isoformat()
                if end or projected
                else "",
            }
        )
    save(lab / "handoff.csv", rows)
    print(
        len(rows), sum(r["admitted"] for r in rows), sum(r["projected"] for r in rows)
    )


if __name__ == "__main__":
    if sys.argv[1] == "audit":
        audit(Path(sys.argv[2]))
    else:
        prepare(*map(Path, sys.argv[2:]))
