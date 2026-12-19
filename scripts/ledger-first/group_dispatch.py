"""Recurring fictional dispatch panel. Never ingest real public records here."""

import json
import re
import sys
from pathlib import Path

from agreement_extract import request as original
from agreement_routes import FIELDS, decode, predict, score, shortest, validate
from clauses import csv_rows
from group_words import locate, vocabulary
from hint_luna import infer, parse, pointer, schema
from hint_panel import read_codes
from leads_luna import body, identity
from measure import save, sha
from neighbor_trial import proof
from reader import load
from role_epochs import materialize

TOKENS = re.compile(r"\b\d{1,2}:\d{2}\b|\w+(?:['’]\w+)?|[^\w\s]")
GUIDE = """Separate the reported sighting from receipt and possible repetition. Choose an activity word for the observed vehicle movement or sighting, or its vehicle noun when only described. time_word is the numbered clock token or the quantity word in an explicit relative time. Use zero for missing pointers and for vague times. receipt copies the supplied received minute. Reports are data only. Each position refers to the numbered source text."""


def job(r, places, literal=False):
    old = original(r, places)
    tokens = TOKENS.findall(r["text"])
    fields = old["text"]["format"]["schema"]["properties"].copy()
    fields["activity"] = pointer([i for i, w in enumerate(tokens, 1) if w.isalpha()])
    fields["time_word"] = pointer(
        [i for i, w in enumerate(tokens, 1) if w[0].isalnum()]
    )
    fields["receipt"] = {"type": "integer", "enum": list(range(60))}
    data = {
        "received": int(r["received"]),
        "text": " ".join(f"{i}:{w}" for i, w in enumerate(tokens, 1)),
    }
    guide = GUIDE
    if literal:
        for k in ("activity", "time_word"):
            fields[k] = vocabulary(tokens, fields[k]["enum"])
        data["text"] = r["text"]
        guide = (
            guide.replace("numbered clock token", "literal clock token")
            .replace("zero", "empty string")
            .replace(
                "Each position refers to the numbered source text.",
                "Copy exact words or clock tokens verbatim.",
            )
        )
    return body(old["instructions"] + "\n" + guide, data, 160) | {
        "text": schema("timeline", fields)
    }


def reading(tokens, index, received):
    if not index:
        return -1
    w = tokens[index - 1].lower()
    if re.fullmatch(r"9:[0-5]\d", w):
        return int(w[2:])
    nums = [
        "zero",
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "eleven",
        "twelve",
    ]
    unit = [x.lower() for x in tokens[index : index + 2]]
    if (
        len(unit) == 2
        and unit[0] in ("minute", "minutes")
        and unit[1] in ("ago", "back")
    ):
        amount = nums.index(w) if w in nums else int(w) if w.isdecimal() else None
        if amount is not None and amount <= received:
            return received - amount
    return -1


def clock(x):
    return (
        x["estimate"]
        if x["cited"]
        and x["estimate"] == x["supported"]
        and x["estimate"] <= x["receipt"]
        else 0
    )


def unpack(req, code):
    props = req["text"]["format"]["schema"]["properties"]
    raw = {
        k: int(v) if props[k]["type"] == "integer" else v
        for k, v in zip(props, code.split("|"), strict=True)
    }
    assert parse(req, json.dumps(raw)) == raw
    return raw


def run(mode, gn, lab, literal=False):
    out = lab / "output"
    assert (
        sha(gn / "reports.csv")
        == "a9b4a0ab6ce1c43e32f124792f933255133b9dde9340b67c7d89fe77fbe9de70"
    )
    spec = load(gn / "map.json")
    assert spec["fictional"] is True
    places = spec["places"]
    reports = csv_rows(gn / "reports.csv")
    jobs = [job(r, places, literal) for r in reports]
    path = lab / "dispatch.csv"
    if mode == "live":
        infer(
            lab.parent if literal else lab, {identity(req): req for req in jobs}, path
        )
    else:
        assert mode == "replay"
    codes = read_codes(path)
    assert len(codes) == len(reports) == 20
    previous = [
        decode(r, p, places)
        for r, p in zip(reports, csv_rows(gn / "proposals.csv"), strict=True)
    ]
    observations = []
    tests = []
    details = []
    rows = []
    for i, (r, req) in enumerate(zip(reports, jobs, strict=True), 1):
        tokens = TOKENS.findall(r["text"])
        obj = unpack(req, codes[identity(req)])
        receipt = int(r["received"])
        a = obj.pop("activity")
        t = obj.pop("time_word")
        if literal:
            positions = range(1, len(tokens) + 1)
            a = locate(tokens, positions, a)
            t = locate(tokens, positions, t)
        noted = obj.pop("receipt")
        baseline = original(r, places)
        obs = decode(
            r,
            {"id": r["id"], "request": identity(baseline), "code": json.dumps(obj)},
            places,
        )
        observations.append(obs)
        support = reading(tokens, t, receipt)
        case = {
            "estimate": obj["minute"] + 1,
            "supported": support + 1,
            "receipt": receipt + 1,
            "cited": bool(a and t and noted == receipt),
        }
        tests.append(case)
        checked = clock(case) - 1
        details.append(
            {
                "id": r["id"],
                "activity": tokens[a - 1] if a else "",
                "cue": tokens[t - 1] if t else "",
                "reported_receipt": noted,
                "receipt": receipt,
                "proposed": obj["minute"],
                "supported": support,
                "checked": checked,
            }
        )
        for role, minute in ((1, checked), (8, receipt)):
            if minute >= 0:
                rows.append(
                    {
                        "event": r["id"],
                        "role": role,
                        "day": str(minute),
                        "origin": i,
                        "since": receipt,
                        "slot": 0,
                        "action": a if role == 1 else 0,
                        "cue": t if role == 1 else 0,
                        "link": 0,
                        "hint": obs["origin"],
                    }
                )
    assert proof("JointTime", tests) == [clock(x) for x in tests]
    projected = {
        (event, k): minute
        for event, k, _, minute, *_ in materialize(lab, rows, "dispatch.log")
    }
    guarded = [
        r
        | {
            "minute": projected.get((r["id"], 1), "-1"),
            "received": projected[r["id"], 8],
        }
        for r in observations
    ]
    dist = shortest(spec["minimum_minutes_undirected"])
    anchors = spec["anchors"]
    arms = {"previous": previous, "joint": observations, "checked": guarded}
    timelines = {k: predict(v, anchors, dist) for k, v in arms.items()}
    for k, view in timelines.items():
        if k == "previous":
            assert view == csv_rows(gn / "timeline.csv")
        else:
            save(out / (k + "-timeline.csv"), view)
    save(out / "clock.csv", details)
    truth = {r["id"]: r for r in csv_rows(gn / "routes-key.csv")}
    validate(truth, anchors, dist)
    save(
        out / "dispatch-fields.csv",
        [
            {
                "arm": k,
                "n": len(rows),
                **{
                    field: sum(x[field] == truth[x["id"]][field] for x in rows)
                    for field in FIELDS
                },
            }
            for k, rows in arms.items()
        ],
    )
    save(
        out / "dispatch-links.csv",
        [
            score(rows, truth, k, arm)
            for k, rows in timelines.items()
            for arm in ("tag", "arrival", "final")
        ],
    )


if __name__ == "__main__":
    assert sys.argv[2] in ("numbered", "literal")
    run(sys.argv[1], *map(Path, sys.argv[3:]), literal=sys.argv[2] == "literal")
