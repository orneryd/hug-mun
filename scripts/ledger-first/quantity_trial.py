"""Typed replay. Ingestion is frozen before any question is read."""

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from epoch_trial import LEAN, fit
from measure import save
from quantity_controls import REPORTS
from quantity_rules import FAMILY, ask, classify_source, decide
from reader import digest, load
from temporal_packets import INTRO

ARMS = ("plain", "guarded", "source")
KINDS = ("activity", "delay", "gap")
LABELS = {
    "D": "activity duration",
    "L": "schedule delay",
    "R": "ahead of schedule",
    "G": "gap after event",
    "B": "gap before event",
}
MODES = ("source", "model", "guarded")


def probes():
    for vote, kind in FAMILY.items():
        r = {
            "scope": "sandbox",
            "queryScope": "sandbox",
            "asOf": 3,
            "turn": 3,
            "days": 4,
            "vote": vote,
            "sourceRole": vote,
            "origin": "a",
            "target": "b",
            "requested": kind,
            "first": "a",
            "last": "b",
        }
        for change in [
            {},
            {"scope": ""},
            {"queryScope": "elsewhere"},
            {"turn": 0},
            {"turn": 4},
            {"origin": ""},
            {"target": ""},
            {"first": "b", "last": "a"},
            {"first": "c"},
            {"last": "d"},
            {"days": 0},
            {"days": 6994},
            {"sourceRole": "U"},
            {"target": "a", "last": "a"},
            *[{"requested": k} for k in KINDS if k != kind],
        ]:
            yield r | change


def ingest(base, lab):
    out = []
    scope = None
    for r in load(lab / "quantities.json"):
        if r["fixture"]:
            text = REPORTS[int(r["scope"][4:]) - 1]
        else:
            if scope != r["scope"]:
                scope = r["scope"]
                messages = dict(load(base / "inputs" / (scope + ".json")))
            text = messages[r["turn"]]
        assert digest(text) == r["report"]
        assert load(lab / "quantity-cache" / (r["key"] + ".json")) == {
            "key": r["key"],
            "role": r["role"],
        }
        code, u, v, snip = classify_source(text, r)
        out.append(r | {"sourceRole": code, "origin": u, "target": v, "snippet": snip})
    assert sum(r["prior"] for r in out) == 113
    (lab / "frozen.json").write_text(json.dumps(out))


def request(r, mode, query, when):
    x = {k: r[k] for k in ("scope", "turn", "days", "sourceRole", "origin", "target")}
    if mode == "model":
        x["sourceRole"] = r["role"]
    kind, a, b = query
    return x | {
        "vote": r["sourceRole"] if mode == "source" else r["role"],
        "requested": kind,
        "first": a,
        "last": b,
        "queryScope": r["scope"],
        "asOf": when,
    }


def prepare(prior, lab):
    frozen = load(lab / "frozen.json")
    packets = load(prior / "epoch/packets.json")
    typed = []
    index = []

    def add(i, r, mode, key, query, when):
        typed.append(request(r, mode, query, when))
        index.append([i, mode, key])

    for i, r in enumerate(frozen):
        if r["fixture"]:
            for mode in MODES:
                for kind in KINDS:
                    add(i, r, mode, kind, (kind, r["origin"], r["target"]), r["turn"])
        else:
            for j in (1, 2):
                name = r["scope"] + "-" + str(j)
                p = packets[name]
                for mode in ("source", "guarded"):
                    add(i, r, mode, name, ask(p["question"]), max(p["ids"]))
    typed.extend(probes())
    (lab / "index.json").write_text(json.dumps(index))
    run_lean(lab, typed)


def run_lean(lab, typed):
    raw = json.dumps(typed)
    (lab / "typed.json").write_text(raw)
    result = subprocess.run(
        ["lean", "--run", str(LEAN.with_name("QuantityMain.lean"))],
        input=raw + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    (lab / "lean.json").write_text(result.stdout)
    assert json.loads(result.stdout) == list(map(decide, typed))


def checked(lab):
    typed = load(lab / "typed.json")
    values = load(lab / "cypher.json")
    assert values == load(lab / "lean.json") == list(map(decide, typed))
    index = load(lab / "index.json")
    assert len(index) + len(list(probes())) == len(values)
    return {tuple(k): v for k, v in zip(index, values[: len(index)], strict=True)}


def hints(row, requested, results):
    prefix = f"T{row['turn']} {row['literal']} | "
    lines = []
    for mode in ARMS:
        value, direct = results.get(mode, (None, None))
        role = row["sourceRole"]
        msg = "meaning unverified"
        if value is not None:
            if direct is not None:
                msg = f"matched {LABELS[role]} {direct} days"
            elif requested in KINDS and requested != FAMILY[role]:
                msg = f"possible {LABELS[role]}, different measure"
            else:
                msg = f"possible {LABELS[role]}, endpoints unverified"
        lines.append(msg)
    width = max(map(len, lines))
    return [prefix + msg.ljust(width) + "\n" for msg in lines]


def render(prior, lab):
    values = checked(lab)
    rows = load(lab / "frozen.json")
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        if not r["fixture"]:
            groups[r["scope"]].append((i, r))
    packets = load(prior / "epoch/packets.json")
    dest = {k: {} for k in ARMS}
    trace = []
    for old in csv_rows(prior / "decisions.csv"):
        name = old["name"]
        p = packets[name]
        before = p["evidence"]
        protect = {int(old[k]) for k in ("start", "end")}
        headers = [""] * 3
        seen = []
        guarded = []
        requested = ask(p["question"])[0]
        for i, r in groups[name.rsplit("-", 1)[0]]:
            t = r["turn"]
            res = {m: values[i, m, name] for m in ("source", "guarded")}
            if res["source"][0] is None or r["snippet"] not in excerpt(before, t):
                continue
            seen.append(i)
            if res["guarded"][0] is not None:
                guarded.append(i)
            protect.add(t)
            for k, h in enumerate(hints(r, requested, res)):
                headers[k] += h
        ev = [fit(before, s, protect) for s in headers]
        offset = len(INTRO) + len(headers[0])
        assert len({len(s) for s in ev}) == 1 and len(ev[0]) <= 16000
        assert len({s[offset:] for s in ev}) == 1
        for arm, text in zip(ARMS, ev, strict=True):
            assert all(excerpt(before, t) == excerpt(text, t) for t in protect if t)
            assert all(f"[Turn {t}] " in text for t in p["ids"])
            dest[arm][name] = p | {"evidence": text}
        added = ev[0] != before
        trace.append(
            {
                "name": name,
                "request": requested,
                "available": len(seen),
                "source_ids": " ".join(map(str, seen)) if added else "",
                "guarded_ids": " ".join(map(str, guarded)) if added else "",
                "chars": len(ev[0]),
                **{m: digest(s) for m, s in zip(ARMS, ev, strict=True)},
            }
        )
    assert len(trace) == len(packets) == 200
    save(lab / "exposure.csv", trace)
    for arm in ARMS:
        (lab / arm).mkdir(exist_ok=True)
        (lab / arm / "packets.json").write_text(json.dumps(dest[arm]))


if __name__ == "__main__":
    {"ingest": ingest, "prepare": prepare, "render": render}[sys.argv[1]](
        *map(Path, sys.argv[2:])
    )
