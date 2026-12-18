"""Keep a dated observation separate from an activity's effective end."""

import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from epoch_trial import LEAN, fit
from measure import save
from observation_ingest import candidates, select
from reader import digest, load
from temporal_packets import INTRO

ROLES = {
    "E": "possible end",
    "O": "observation",
    "M": "milestone",
    "S": "possible start",
    "P": "plan or deadline",
    "U": "unknown role",
}


def explicit(text, r):
    # A bare "ended on" does not settle whether the named day was included.
    a = re.escape(r["span"])
    d = re.escape(r["literal"])
    m = re.fullmatch(
        r"([A-Z][\w'-]*(?: [A-Z][\w'-]*){0,3}|The [a-z]+) (?:ran for|operated for|lasted|continued for|was active for) (?:exactly )?"
        + a
        + r" (?:(ending at the start of )"
        + d
        + r"|through "
        + d
        + r" inclusive)[.!]?(?: ->-> [\d,]+)?",
        text,
    )
    if not m or m[1] in {"I", "We", "He", "She", "It", "They", "You", "This", "That"}:
        return "", "unknown"
    return m[1], "exclusive" if m[2] else "inclusive"


def infer(x):
    mode = x["convention"]
    stop = x["day"] + int(mode == "inclusive")
    start = stop - x["days"]
    if not (
        x["supported"]
        and x["role"] == "E"
        and mode in ("exclusive", "inclusive")
        and x["scope"]
        and x["entity"]
        and x["turn"] > 0
        and x["day"] > 0
        and 0 < start < stop <= date.max.toordinal()
    ):
        return None
    for h in x["history"]:
        if (
            h["scope"] != x["scope"]
            or h["entity"] != x["entity"]
            or not 0 < h["turn"] < x["turn"]
        ):
            continue
        if h["stop"] > 0:
            if start < h["stop"] and h["day"] < stop:
                return None
        elif h["day"] != {"start": start, "stop": stop}.get(h["boundary"], h["day"]):
            return None
    return [start, stop]


def probes():
    for i, (change, fact, expect) in enumerate(
        [
            ({}, None, True),
            ({"role": "O"}, None, False),
            ({"role": "M"}, None, False),
            ({"convention": "unknown"}, None, False),
            ({"day": 14}, None, False),
            ({"days": 0}, None, False),
            ({"convention": "inclusive", "day": 3652059}, None, False),
            ({"supported": False}, None, False),
            ({"entity": ""}, None, False),
            ({}, {"stop": 86}, True),
            ({}, {"stop": 87}, False),
            ({}, {"day": 100, "stop": 105}, True),
            ({}, {"boundary": "start", "day": 86}, True),
            ({}, {"boundary": "start", "day": 85}, False),
            ({}, {"boundary": "stop", "day": 101}, False),
            ({}, {"turn": 7, "stop": 87}, True),
            ({}, {"scope": "foreign", "stop": 87}, True),
            ({}, {"entity": "other", "stop": 87}, True),
            ({"convention": "inclusive"}, {"stop": 87}, True),
        ]
    ):
        scope = "probe" + str(i)
        prev = {
            "scope": scope,
            "turn": 2,
            "day": 80,
            "stop": 0,
            "boundary": "",
            "entity": "e",
        }
        x = {
            "scope": scope,
            "turn": 5,
            "day": 100,
            "days": 14,
            "role": "E",
            "supported": True,
            "entity": "e",
            "convention": "exclusive",
            "history": [] if fact is None else [prev | fact],
        } | change
        assert bool(infer(x)) == expect
        yield x


def prepare(base, prior, lab):
    rows = []
    hits = []
    typed = []
    previous = load(prior / "spans.json")
    history = defaultdict(list)
    messages = {}
    for i, (item, (group, r, edge)) in enumerate(
        zip(load(lab / "roles.json"), candidates(base), strict=True)
    ):
        scope, t = r["scope"], r["turn"]
        data = r["data"]
        assert item["input"] == digest(data) and item["group"] == group
        if i < 139:
            assert previous[i]["input"] == item["input"]
        assert load(lab / "role-cache" / (item["key"] + ".json")) == {
            "role": item["role"],
            "key": item["key"],
        }
        a, b = select(data)
        prev = edge["priorTurn"] if edge else t
        if group.startswith("beam"):
            if scope not in messages:
                messages[scope] = dict(load(base / "inputs" / (scope + ".json")))
            first, last = messages[scope][prev], messages[scope][t]
        else:
            first, last = (
                (data["previous"], data["current"])
                if edge
                else (data["report"], data["report"])
            )
        exact = bool(
            a
            and b
            and a in first
            and b in last
            and r["literal"] in a
            and r["span"] in b
        )
        name, mode = explicit(last, r) if exact and t == prev else ("", "unknown")
        day = r["day"]
        days = r["amount"] * r["factor"]
        x = {
            "scope": scope,
            "turn": t,
            "day": day,
            "days": days,
            "role": item["role"],
            "supported": bool(name),
            "entity": name,
            "convention": mode,
            "history": list(history[scope, name]) if name else [],
        }
        typed.append(x)
        result = infer(x)
        if result:
            history[scope, name].append(
                {
                    "scope": scope,
                    "entity": name,
                    "turn": t,
                    "day": result[0],
                    "stop": result[1],
                    "boundary": "",
                }
            )
        rows.append(
            item
            | {
                "scope": scope,
                "turn": t,
                "previous": prev,
                "exact": int(exact),
                "convention": mode,
                "prior": len(x["history"]),
                "source": int(bool(infer(x | {"role": "E"}))),
                "admit": int(bool(result)),
            }
        )
        hits.append([a, b, r["literal"], r["span"]])
    assert len(rows) == 163
    typed.extend(probes())
    (lab / "quotes.json").write_text(json.dumps(hits))
    save(lab / "decisions-ingest.csv", rows)
    raw = json.dumps(typed)
    (lab / "typed.json").write_text(raw)
    res = subprocess.run(
        ["lean", "--run", str(LEAN.with_name("ObservationMain.lean"))],
        input=raw + "\n",
        text=True,
        check=True,
        capture_output=True,
    )
    (lab / "lean.json").write_text(res.stdout)
    assert json.loads(res.stdout) == list(map(infer, typed))


def hints(i, j, day, duration, role, interval):
    tag = f"Candidate T{i} ({day}) / T{j} ({duration}): "
    value = ROLES[role] + "; bounds unverified"
    if interval:
        first, stop = map(date.fromordinal, interval)
        value = f"inferred [{first}, {stop})"
    neutral = "date role and bounds unverified"
    width = max(len(value), len(neutral))
    return [tag + s.ljust(width) + "\n" for s in (neutral, value)]


def render(prior, lab):
    outcomes = load(lab / "cypher.json")
    assert (
        outcomes
        == load(lab / "lean.json")
        == list(map(infer, load(lab / "typed.json")))
    )
    assert len(outcomes) == 182
    by = defaultdict(list)
    for r, q, interval in zip(
        csv_rows(lab / "decisions-ingest.csv"),
        load(lab / "quotes.json"),
        outcomes[:163],
        strict=True,
    ):
        if r["group"].startswith("beam") and int(r["exact"]):
            by[r["scope"]].append((r, q, interval))
    packets = load(prior / "epoch/packets.json")
    arms = ["neutral", "observed"]
    output = {k: {} for k in arms}
    rows = []
    for old in csv_rows(prior / "decisions.csv"):
        name = old["name"]
        p = packets[name]
        text = p["evidence"]
        protect = {int(old[k]) for k in ("start", "end")}
        headers = ["", ""]
        visible = ""
        for r, (a, b, day, duration), interval in by[name.rsplit("-", 1)[0]]:
            i, j = int(r["previous"]), int(r["turn"])
            if a not in excerpt(text, i) or b not in excerpt(text, j):
                continue
            protect.update([i, j])
            visible += r["role"]
            for k, h in enumerate(hints(i, j, day, duration, r["role"], interval)):
                headers[k] += h
        neutral, observed = [fit(text, h, protect) for h in headers]
        assert len(neutral) == len(observed) <= 16000
        offset = len(INTRO) + len(headers[0])
        assert (neutral == text) == (observed == text) and neutral[offset:] == observed[
            offset:
        ]
        for arm, ev in zip(arms, [neutral, observed], strict=True):
            assert all(f"[Turn {t}] " in ev for t in p["ids"])
            assert all(excerpt(text, t) == excerpt(ev, t) for t in protect if t)
            output[arm][name] = p | {"evidence": ev}
        rows.append(
            old
            | {
                "visible": len(visible),
                "shown": len(visible) if observed != text else 0,
                "changed": int(observed != text),
                "chars": len(observed),
                "packet": digest(observed),
                "neutral": digest(neutral),
                "roles": visible if observed != text else "",
            }
        )
    assert len(rows) == len(packets) == 200
    save(lab / "decisions.csv", rows)
    for arm in arms:
        (lab / arm).mkdir(exist_ok=True)
        (lab / arm / "packets.json").write_text(json.dumps(output[arm]))


if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]](*map(Path, sys.argv[2:]))
