"""Freeze ingestion, then bind endpoint references without any scoring data."""

import re
import sys
from collections import Counter
from pathlib import Path

from assertion_trial import read_index
from assertion_walk import evaluate, insert, select
from axes_trial import excerpt
from clauses import csv_rows
from endpoint_refs import fragments
from fields_ingest import parse, stem
from independent_gate import accepts
from leads_luna import write
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load
from referent_ingest import answers, history, ingest

ARMS = ["split", "sentence", "context", "revisions"]


def build(f, prior, lab, notes):
    files = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes.parent / "temporal-assertions/hashes.csv")
    }
    assert sha(prior / "inventory.csv") == files["inventory.csv"]
    inventory = []
    cases = []
    logs = []
    folder = lab / "registry"
    folder.mkdir(exist_ok=True)
    for row in csv_rows(prior / "inventory.csv"):
        scope = row["scope"]
        path = f / "inputs" / (scope + ".json")
        assert sha(path) == row["input"]
        raw = dict(load(path))
        index = read_index(prior, row)
        ledger, events = ingest(scope, raw, index)
        counts = Counter()
        for k, entry in ledger.items():
            t = entry["case"]
            cases.append(t)
            initial = history(ledger, events, k, t["tick"])["value"]
            now = history(ledger, events, k, max(raw))["value"]
            counts[entry["category"]] += 1
            counts["bound"] += bool(now)
            counts["multiple"] += len(t["choice"]["targets"]) > 1
            counts["blocked"] += t["choice"]["blocked"]
            counts["across"] += bool(initial and entry["witnesses"][0][0] != t["tick"])
            logs.append(
                {
                    "scope": scope,
                    "key": k,
                    "kind": entry["category"],
                    "turn": t["tick"],
                    "options": len(t["choice"]["targets"]),
                    "blocked": int(t["choice"]["blocked"]),
                    "initial": int(bool(initial)),
                    "current": int(bool(now)),
                    "changes": len(history(ledger, events, k, max(raw))["changes"]),
                    "trace": entry["digest"],
                }
            )
        out = folder / path.name
        write(out, {"ledger": ledger, "events": events})
        inventory.append(
            {
                "scope": scope,
                **{
                    k: counts[k]
                    for k in (
                        "person",
                        "thing",
                        "multiple",
                        "blocked",
                        "bound",
                        "across",
                    )
                },
                "cue": sum(
                    bool(
                        re.search(
                            r"\b(?:correction|I meant|I was wrong|to correct)\b",
                            s,
                            re.IGNORECASE,
                        )
                    )
                    for s in raw.values()
                ),
                "reports": len(events),
                "accepted": sum(bool(e["CORRECTS"]) for e in events),
                "sha": sha(out),
            }
        )
    assert len(inventory) == 100
    assert proof("Referents", cases) == [answers(c) for c in cases]
    save(lab / "inventory.csv", inventory)
    save(lab / "bindings.csv", logs)
    print(
        "cases",
        len(cases),
        {k: sum(x[k] for x in inventory) for k in list(inventory[0])[1:-1]},
    )


def aliases(value, category):
    role, attr = value.split(":")
    if category == "person":
        return {role, attr}
    words = {role, "bike"} if role == "bicycle" else {role}
    return words | {attr + " " + s for s in words if attr}


def bind(index, registry, latest):
    ledger = registry["ledger"]
    out = {}
    for t, items in index.items():
        out[t] = []
        for x in items:
            if x["key"] not in ledger:
                out[t].append(x)
                continue
            row = ledger[x["key"]]
            view = history(
                ledger, registry["events"], x["key"], 10**12 if latest else t
            )
            if not view["value"]:
                continue
            names = aliases(view["value"], row["category"])
            vocab = {stem(w) for phrase in names for w in phrase.split()}
            out[t].append(
                x
                | {
                    "terms": x["terms"] | vocab,
                    "names": sorted(names),
                    "support": row["witnesses"][: 1 + len(view["changes"])],
                }
            )
    return out


def supported(ref, x):
    obj = parse(ref)["object"]
    if not obj or obj in ("it", "him", "her", "them"):
        return False
    return obj in {" ".join(stem(w) for w in n.split()) for n in x["names"]}


def resolve(scope, refs, ranks, index, source=None):
    case, picks = select(scope, refs, ranks, index, "linked", source=source)
    for ref, (info, x) in zip(refs, picks, strict=True):
        if x and "names" in x and not supported(ref, x):
            info["identity"] = False
    return case, picks


def run(f, prior, prev, lab, notes):
    frozen = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes.parent / "temporal-independent/hashes.csv")
    }
    for k in ("ranks.json", "split/packets.json"):
        assert sha(prev / k) == frozen[k]
    ranks = load(prev / "ranks.json")
    base = load(prev / "split/packets.json")
    reg = {r["scope"]: r["sha"] for r in csv_rows(lab / "inventory.csv")}
    rows = []
    cases = []
    for row in csv_rows(prior / "inventory.csv"):
        scope = row["scope"]
        src = f / "inputs" / (scope + ".json")
        assert sha(src) == row["input"]
        raw = dict(load(src))
        path = lab / "registry" / src.name
        assert sha(path) == reg[scope]
        registry = load(path)
        index = read_index(prior, row)
        views = {
            "sentence": index,
            "context": bind(index, registry, False),
            "revisions": bind(index, registry, True),
        }
        for j in (1, 2):
            name = f"{scope}-{j}"
            packet = base[name]
            refs = fragments(packet["question"])
            for mode in ARMS[1:]:
                r = {
                    "name": name,
                    "arm": mode,
                    "parsed": int(bool(refs)),
                    "a": "",
                    "b": "",
                    "turn_a": "",
                    "turn_b": "",
                    "bound_a": 0,
                    "bound_b": 0,
                    "days": "",
                    "direct": 0,
                    "chars": len(packet["evidence"]),
                    "packet": digest(packet["evidence"]),
                }
                assert r["chars"] <= 16000
                if refs:
                    case, picks = resolve(
                        scope,
                        refs,
                        [ranks[name + k]["rrf"] for k in "AB"],
                        views[mode],
                        raw if mode == "sentence" else None,
                    )
                    cases.append(case)
                    days = evaluate(case)
                    for k, (info, x) in zip("ab", picks, strict=True):
                        if accepts(info):
                            r[k] = x["key"]
                            r["turn_" + k] = x["turn"]
                            r["bound_" + k] = int("names" in x)
                    if days:
                        r["days"] = days
                        visible = all(
                            q in excerpt(packet["evidence"], t)
                            for _, x in picks
                            for t, q in x.get("support", [])
                        )
                        r["direct"] = int(
                            visible and insert(packet, picks, days) != packet
                        )
                rows.append(r)
    assert len(rows) == 600 and len(cases) == 498
    assert proof("AssertionWalk", cases) == [evaluate(t) for t in cases]
    write(lab / "cases.json", cases)
    save(lab / "decisions.csv", rows)
    for arm in ARMS[1:]:
        group = [r for r in rows if r["arm"] == arm]
        print(
            arm,
            "endpoints",
            sum(bool(r[k]) for r in group for k in "ab"),
            "bound",
            sum(r["bound_" + k] for r in group for k in "ab"),
            "paths",
            [(r["name"], r["days"], r["direct"]) for r in group if r["days"]],
        )


if __name__ == "__main__":
    {"ingest": build, "run": run}[sys.argv[1]](*map(Path, sys.argv[2:]))
