"""Ground source spans, replay as-of histories and render visible evidence."""

import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from axes_ingest import proposals
from axes_trial import excerpt, typed
from clauses import csv_rows
from epoch_trial import LEAN, fit
from measure import save
from reader import digest, load

PHASE = re.compile(
    r"^([A-Z][\w'-]*(?: [A-Z][\w'-]*){0,4}) (started|began|entered|ended|completed|finished) ([\w -]{2,40}) on $"
)


def anchor(text, literal):
    m = PHASE.fullmatch(text.partition(literal)[0])
    if not m or m[1] in ("I", "We", "She", "He", "It", "They", "You", "This", "That"):
        return "", ""
    side = "start" if m[2] in ("started", "began", "entered") else "end"
    return m[1], side + "/" + m[3].lower()


def quote(source, text, marker):
    left, _, right = source.partition(text) if text else ("", "", "")
    return {
        "source": source,
        "left": left,
        "right": right,
        "text": text,
        "marker": marker,
    }


def exact(q):
    return bool(
        q["marker"]
        and q["marker"] in q["text"]
        and q["source"] == q["left"] + q["text"] + q["right"]
    )


def conflict(c, h):
    s = c["axis"]["span"]
    if not (
        h["scope"] == s["scope"]
        and h["entity"] == c["entity"]
        and 0 < h["turn"] < s["turn"]
    ):
        return False
    if h["stop"] == 0:
        return h["boundary"] == c["boundary"] and h["day"] != s["day"]
    return s["day"] < h["stop"] and h["day"] < s["day"] + s["amount"] * s["factor"]


def evaluate(c):
    a = c["axis"]
    s = a["span"]
    quotes = exact(c["dateQuote"]) and exact(c["durationQuote"])
    end = s["day"] + s["amount"] * s["factor"]
    ok = (
        quotes
        and c["named"] == c["entity"]
        and c["entity"]
        and c["boundary"]
        and s["scope"]
        and s["scope"] == a["priorScope"]
        and 0 < a["previous"] <= s["turn"]
        and s["clean"]
        and s["same"]
        and a["identity"] == "S"
        and a["status"] == "A"
        and not a["schedule"]
        and 0 < s["day"]
        and 0 < s["amount"] <= 999
        and s["factor"] in (1, 7)
        and end <= 3652059
        and (
            (s["role"] == "S" and s["direct"] and a["previous"] == s["turn"])
            or (s["role"] == "H" and s["ended"] and s["immediate"])
        )
        and not any(conflict(c, h) for h in c["history"])
    )
    return [quotes, end if ok else None]


def make(row, previous, first, last, values, history):
    d, t, name, role = values
    entity, boundary = anchor(first, row["literal"])
    codes = {
        "identity": "S" if name and entity == name else "U",
        "status": "A" if role in ("D", "H") else role,
        "timing": "S" if role == "D" else role,
    }
    return {
        "axis": typed(row, codes, previous, False),
        "entity": entity,
        "named": name,
        "boundary": boundary,
        "dateQuote": quote(first, d, row["literal"]),
        "durationQuote": quote(last, t, row["span"]),
        "history": history,
    }


def milestones(base, path):
    events = defaultdict(list)
    messages = {}
    for item in load(path / "bindings.json"):
        l = item["link"]
        if l["mode"] != "on" or item["result"][0] is None:
            continue
        scope = l["scope"]
        if scope not in messages:
            messages[scope] = dict(load(base / "inputs" / (scope + ".json")))
        text = messages[scope][l["turn"]]
        assert item["reportHash"] == digest(text) and l["literal"] == item["result"][0]
        entity, boundary = anchor(text, item["span"])
        # Only a standalone phase assertion can constrain a later phase.
        tail = text.partition(item["span"])[2]
        if not re.fullmatch(r"[.!\s]*(?:->->\s*[\d,]+\s*)?", tail):
            entity = boundary = ""
        events[scope].append(
            (
                text,
                {
                    "scope": scope,
                    "turn": l["turn"],
                    "entity": entity,
                    "boundary": boundary,
                    "day": l["literal"],
                    "stop": 0,
                },
            )
        )
    return events, messages


def challenges():
    from epoch_ingest import FIXTURES, extract

    text = FIXTURES[0]
    r = extract("history", 5, text)
    c = make(r, 5, text, text, [text, text, "Project Red", "D"], [])
    d = r["day"]
    h = {
        "scope": "history",
        "turn": 2,
        "entity": c["entity"],
        "boundary": c["boundary"],
        "day": d - 1,
        "stop": 0,
    }
    for label, change, ok in [
        ("conflict", {}, False),
        ("same", {"day": d}, True),
        ("unrelated", {"boundary": "end/design"}, True),
        ("otherName", {"entity": "Project Redwood"}, True),
        ("otherScope", {"scope": "other"}, True),
        ("later", {"turn": 6}, True),
        ("sameTurn", {"turn": 5}, True),
        ("undated", {"turn": 0}, True),
        ("touchLeft", {"stop": d}, True),
        ("overlapLeft", {"stop": d + 1}, False),
        ("touchRight", {"day": d + 14, "stop": d + 20}, True),
        ("overlapRight", {"day": d + 13, "stop": d + 20}, False),
        ("inside", {"day": d + 1, "stop": d + 3}, False),
    ]:
        yield label, c | {"history": [h | change]}, ok
    yield "mixed", c | {"history": [h | {"turn": 9}, h]}, False
    yield "wrongName", c | {"named": "Red"}, False
    for k in ("dateQuote", "durationQuote"):
        yield k, c | {k: c[k] | {"text": "almost " + c[k]["text"]}}, False
        yield k + "Marker", c | {k: c[k] | {"marker": "unquoted"}}, False


def prepare(base, mile, lab):
    events, messages = milestones(base, mile)
    accepted = defaultdict(list)
    claims = []
    audit = []
    for item, (group, r, e) in zip(
        load(lab / "spans.json"), proposals(base), strict=True
    ):
        data = r.pop("data")
        assert item["group"] == group and digest(data) == item["input"]
        scope, t = r["scope"], r["turn"]
        prev = e["priorTurn"] if e else t
        if group.startswith("beam"):
            if scope not in messages:
                messages[scope] = dict(load(base / "inputs" / (scope + ".json")))
            first, last = messages[scope][prev], messages[scope][t]
        else:
            first = data.get("previous", data.get("report"))
            last = data.get("current", data.get("report"))
        candidates = [(text, f) for text, f in events[scope] if f["turn"] < t]
        name = item["values"][2]
        mentions = sum(
            bool(name and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text))
            for text, _ in candidates
        )
        history = [f for _, f in candidates if f["entity"]] + list(accepted[scope])
        c = make(r, prev, first, last, item["values"], history)
        claims.append(c)
        ok, end = evaluate(c)
        if end:
            accepted[scope].append(
                {
                    "scope": scope,
                    "entity": c["entity"],
                    "turn": t,
                    "boundary": c["boundary"],
                    "day": r["day"],
                    "stop": end,
                }
            )
        audit.append(
            {
                "group": group,
                "scope": scope,
                "turn": t,
                "previous": prev,
                "input": item["input"],
                "key": item["key"],
                "role": item["values"][-1],
                "date_exact": int(exact(c["dateQuote"])),
                "duration_exact": int(exact(c["durationQuote"])),
                "both": int(ok),
                "named": int(bool(name)),
                "matched": int(bool(name and name == c["entity"])),
                "prior_dates": len(candidates),
                "prior_mentions": mentions,
                "typed_prior": len(history),
                "same_history": sum(h["entity"] == c["entity"] for h in history),
                "before_history": int(evaluate(c | {"history": []})[1] is not None),
                "stop": str(date.fromordinal(end)) if end else "",
            }
        )
    assert len(claims) == 139
    save(lab / "extraction.csv", audit)
    for label, c, ok in challenges():
        assert bool(evaluate(c)[1]) == ok, label
        # Each alternate history is an independent world.
        c["axis"] = dict(c["axis"], span=dict(c["axis"]["span"], scope="case/" + label))
        c["axis"]["priorScope"] = "case/" + label
        c["history"] = [
            dict(h, scope="case/" + label) if h["scope"] == "history" else h
            for h in c["history"]
        ]
        claims.append(c)
    raw = json.dumps(claims)
    (lab / "claims.json").write_text(raw)
    result = subprocess.run(
        ["lean", "--run", str(LEAN.with_name("GroundedMain.lean"))],
        input=raw + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    (lab / "grounded-lean.json").write_text(result.stdout)
    assert json.loads(result.stdout) == list(map(evaluate, claims))


def render(prior, lab):
    claims = load(lab / "claims.json")
    results = load(lab / "grounded-cypher.json")
    assert results == load(lab / "grounded-lean.json") == list(map(evaluate, claims))
    indexed = defaultdict(list)
    for r, c, (ok, end) in zip(
        csv_rows(lab / "extraction.csv"), claims[:139], results[:139], strict=True
    ):
        if ok and r["group"].startswith("beam"):
            indexed[r["scope"]].append((r, c, end))
    packets = load(prior / "epoch/packets.json")
    log = []
    for old in csv_rows(prior / "decisions.csv"):
        name = old["name"]
        p = packets[name]
        before = p["evidence"]
        protect = {int(old[k]) for k in ("start", "end")}
        hints = []
        for r, c, end in indexed[name.rsplit("-", 1)[0]]:
            i, j = int(r["previous"]), int(r["turn"])
            a, b = c["dateQuote"]["text"], c["durationQuote"]["text"]
            if a not in excerpt(before, i) or b not in excerpt(before, j):
                continue
            protect.update([i, j])
            verdict = (
                ("inferred exclusive end " + str(date.fromordinal(end)))
                if end
                else "start unverified"
            )
            hints.append(f"Evidence T{i} “{a}” / T{j} “{b}” — {verdict}.\n")
        after = fit(before, "".join(hints), protect)
        assert len(after) <= 16000 and all(f"[Turn {t}] " in after for t in p["ids"])
        assert all(excerpt(before, t) == excerpt(after, t) for t in protect if t)
        p["evidence"] = after
        log.append(
            old
            | {
                "visible": len(hints),
                "shown": len(hints) if after != before else 0,
                "changed": int(after != before),
                "chars": len(after),
                "packet": digest(after),
            }
        )
    assert len(log) == len(packets) == 200
    save(lab / "decisions.csv", log)
    (lab / "spans").mkdir(exist_ok=True)
    (lab / "spans/packets.json").write_text(json.dumps(packets))


if __name__ == "__main__":
    {"prepare": prepare, "render": render}[sys.argv[1]](*map(Path, sys.argv[2:]))
