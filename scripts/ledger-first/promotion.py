"""Promote evidence about reports separately from state about an identified object."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import NOTES, csv_rows, tokens
from dual_graph import gate
from event_frames import GENERIC, propose
from measure import save, sha
from reader import digest, load
from resolve_graph import NOISE, TAG
from resolve_questions import execute, plan


def specific(phrase):
    words = tokens(phrase) - NOISE - GENERIC
    return len(words) >= 2 or any(TAG.fullmatch(t) for t in words)


def record(scope, topic, source, turn, quote, phrase, anchored):
    norm = " ".join(re.findall(r"\w+", quote.casefold()))
    return {
        "scope": scope,
        "topic": topic,
        "source": source,
        "turn": turn,
        "phrase": phrase,
        "passage": digest(norm) if norm else "",
        "anchored": anchored
        and bool(
            re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", quote.casefold())
        ),
        "specific": specific(phrase),
    }


def claim(
    source,
    field="",
    unit="",
    value="",
    *,
    subject="",
    explicit=False,
    until=None,
    day=0,
    basis="unresolved",
):
    return {
        "source": source,
        "field": field,
        "unit": unit,
        "value": value,
        "subject": subject,
        "explicitValue": explicit,
        "day": day,
        "basis": basis,
        "untilTurn": until,
    }


def request(a, b, known, conflicts=()):
    return {
        "pair": {"before": a[0], "after": b[0], "known": known},
        "left": a[1],
        "right": b[1],
        "conflicts": list(conflicts),
    }


def numeric(frame):
    prop, unit, val = (frame[k]["text"] for k in ("property", "unit", "value"))
    literal = all(
        frame["quote"][v["lo"] : v["lo"] + len(v["text"])] == v["text"]
        for v in (frame["property"], frame["unit"], frame["value"])
    )
    # Literal co-occurrence is recorded as a reported tuple only. No trusted
    # external subject binding is available from the BEAM occurrence index.
    return claim(
        frame["source"],
        prop.casefold(),
        unit,
        val,
        explicit=bool(prop and unit and val and literal and frame["mode"] == "report"),
    )


def stream(data, root, prior, raw):
    scope = data["scope"]
    msgs = root / "inputs" / (scope + ".json")
    path = root / "parsed" / (scope + ".jsonl")
    assert sha(path) == raw["hash"] and sha(msgs) == raw["input_sha"]
    source = dict(load(msgs))
    groups = load(prior / "stores" / scope / "groups.json")
    index = {
        f"e{m['turn']}.{e['offset']}": e for m in data["messages"] for e in m["events"]
    }
    assert len(index) == sum(len(m["events"]) for m in data["messages"])
    last = (0, -1)
    with path.open() as f:
        for line in f:
            row = json.loads(line)
            pos = "e" + row["key"]
            if pos not in index:
                continue
            entry = index.pop(pos)
            t, offset = row["src"], row["start"]
            assert (t, offset) > last
            last = t, offset
            text = source[t][offset : row["stop"]]
            assert (
                entry["quote"] == text
                and entry["stop"] == row["stop"]
                and pos == f"e{t}.{offset}"
            )
            frame = propose(scope, row, text)
            p = frame["subject"]
            phrase = p["text"].casefold()
            assert digest([scope, phrase, groups.get(pos)]) == entry["occurred"]
            grounded = text[p["lo"] : p["lo"] + len(p["text"])] == p["text"]
            yield (
                record(scope, entry["occurred"], pos, t, text, phrase, grounded),
                numeric(frame),
            )
    assert not index


def eligible(a, b):
    x, y = a[0], b[0]
    return (
        x["specific"]
        and x["anchored"]
        and y["specific"]
        and y["anchored"]
        and x["passage"] != y["passage"]
        and x["turn"] < y["turn"]
        and x["scope"] == y["scope"]
        and x["topic"] == y["topic"]
        and x["phrase"] == y["phrase"]
    )


def pairs(rows):
    # Offer the most recent qualifying earlier source, or the previous
    # mention as a negative control. Check repeated numeric tuples separately.
    histories = defaultdict(list)
    for row in rows:
        x, a = row
        hist = histories[x["topic"]]
        if hist:
            matches = (
                [p for p in reversed(hist) if eligible(p, row)]
                if x["specific"] and x["anchored"]
                else []
            )
            other = matches[0] if matches else hist[-1]
            yield other, row
            if a["explicitValue"]:
                exact = next(
                    (
                        p
                        for p in matches
                        if p[1]["explicitValue"]
                        and all(p[1][k] == a[k] for k in ("field", "unit", "value"))
                    ),
                    None,
                )
                if exact and exact != other:
                    yield exact, row
        hist.append(row)


def promote(rows, apply):
    links = list(pairs(rows))
    reads = []
    selected = {}
    for start in range(0, len(links), 256):
        group = links[start : start + 256]
        decisions = apply([request(a, b, b[0]["turn"]) for a, b in group])
        for (a, b), (accepted, tuple_match, state) in zip(
            group, decisions, strict=True
        ):
            x, y = a[0], b[0]
            same = eligible(a, b)
            expected = (
                same
                and a[1]["explicitValue"]
                and b[1]["explicitValue"]
                and all(a[1][k] == b[1][k] for k in ("field", "unit", "value"))
            )
            assert (accepted, tuple_match, state) == (same, expected, False)
            if accepted:
                for r in (x, y):
                    selected.setdefault(r["source"], (r, y["turn"]))
            reads.append(
                {
                    "scope": x["scope"],
                    "pair": digest([x["scope"], x["source"], y["source"]]),
                    "recurring": accepted,
                    "tuple": tuple_match,
                    "state": state,
                }
            )
    return selected, reads


def store(work, scope, selected, task):
    if not selected:
        return {}
    entities = {x["topic"]: [] for x, _ in selected.values()}
    claims = [
        {
            "key": x["topic"],
            "source": pos,
            "turn": known,
            "pos": int(pos.split(".")[1]),
            "kind": "report",
            "val": str(x["turn"]),
        }
        for pos, (x, known) in selected.items()
    ]
    cutoffs = [min(t for _, t in selected.values()) - 1, task["known"]]
    result = execute(
        work,
        scope=scope,
        entities=entities,
        claims=claims,
        tasks=[task | {"keys": sorted(entities), "known": t} for t in cutoffs],
    )
    assert not result["Rows"][0], "report visible before corroboration"
    found = result["Rows"][1] or []
    expected = [[a[k] for k in ("key", "source", "turn", "pos", "val")] for a in claims]
    assert found == sorted(expected, key=lambda r: (r[2], r[3], r[0], r[1]))
    return {r[1]: r[2] for r in found}


def build(work, root, prior, out):
    original = (work / "previous" / "previous").resolve()
    seals = {r["scope"]: r for r in csv_rows(NOTES / "entity-first" / "stores.csv")}
    raw = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    inventories = []
    audits = []
    target = work / "verified"
    target.mkdir(exist_ok=True)
    with gate("questions") as translate, gate("promotion") as apply:
        task = plan(
            translate, 'When did I mention "candidate"?', {"candidate": ["candidate"]}
        )
        for file in sorted((original / "inputs").glob("*.json")):
            scope = file.stem
            seal = seals.pop(scope)
            assert sha(file) == seal["source"]
            assert digest(load(original / "verified" / file.name)) == seal["results"]
            rows = list(stream(load(file), root, prior, raw.pop(scope)))
            selected, log = promote(rows, apply)
            snapshot = store(work, scope, selected, task)
            (target / file.name).write_text(json.dumps(snapshot, sort_keys=True))
            audits.extend(log)
            inventories.append(
                {
                    "scope": scope,
                    "observations": len(rows),
                    "candidates": len(log),
                    "specific": sum(x["specific"] for x, _ in rows),
                    "numeric": sum(c["explicitValue"] for _, c in rows),
                    "mentions": len(snapshot),
                    "keys": len({x["topic"] for x, _ in selected.values()}),
                    "digest": digest(snapshot),
                }
            )
            print(scope, len(snapshot), flush=True)
    assert not seals and not raw
    save(out / "stores.csv", inventories)
    save(out / "decisions.csv", audits)
    print(Counter(k for x in audits for k in ("recurring", "tuple", "state") if x[k]))


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
