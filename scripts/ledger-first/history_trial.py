"""Temporal replay. No labels or synthetic reports enter native ingestion."""

import re
import sys
from pathlib import Path

from assertion_trial import read_index
from assertion_walk import evaluate, insert
from axes_trial import excerpt
from clauses import csv_rows
from endpoint_refs import fragments
from history_records import CLAIM, Timeline, named
from independent_gate import accepts, features
from leads_luna import write
from measure import save, sha
from neighbor_trial import proof
from reader import digest, load
from referent_ingest import BAD, answers, chunks, ingest
from referent_trial import bind, resolve

ARMS = ["prior", "abstract", "history", "nearby"]
MENTION = re.compile(
    r"(?:I|We) (?:checked|reviewed|discussed|considered|measured|tracked|evaluated|recorded|noted) (?:my|our) ([a-z]+(?: [a-z]+){0,2})[.!]?",
    re.IGNORECASE,
)


def nearby(raw, index, ledger):
    for turn, items in index.items():
        for x in items:
            entry = ledger.get(x["key"])
            if not entry or entry["category"] != "thing":
                continue
            c = entry["case"]["choice"]
            if c["targets"]:
                continue
            tail = chunks(raw[turn][: x["lo"]])[-2:]
            if not tail or BAD.search(" ".join(tail)):
                continue
            m = MENTION.fullmatch(tail[-1])
            if not m or re.search(
                r"\b(?:and|or|with|versus|but)\b", m[1], re.IGNORECASE
            ):
                continue
            if (
                len(
                    re.findall(
                        r"\b(?:my|our|his|her|their|another|other)\b",
                        " ".join(tail),
                        re.IGNORECASE,
                    )
                )
                != 1
            ):
                continue
            c.update(targets=[m[1].lower() + ":"], blocked=False)
            entry["witnesses"] = [[turn, tail[-1]]]


def attach(view, timeline):
    """Project the version onto the original dated assertion, preserving its source."""
    result = {}
    states = {}
    for k, row in timeline.ledger.items():
        states.setdefault((row["case"]["tick"], row["source"]), []).append(k)
    for t, items in view.items():
        group = []
        for x in items:
            found = states.get((t, x["quote"].strip().rstrip(".!")), [])
            if len(found) > 1:
                continue
            if not found:
                group.append(x)
                continue
            k = found[0]
            row = timeline.ledger[k]
            current = timeline.read(k, timeline.previous)
            evidence = [
                (e["turn"], e["source"]) for e in timeline.events if e["CORRECTS"] == k
            ]
            old = row["case"]["choice"]["targets"][0]
            group.append(
                x
                | {
                    "terms": (x["terms"] - features(old)) | features(current["value"]),
                    "state": (row["key"], current["value"]),
                    "support": [*x.get("support", []), *evidence],
                }
            )
        result[t] = group
    return result


def match(scope, refs, ranks, view):
    case, picks = resolve(scope, refs, ranks, view)
    for ref, (info, x) in zip(refs, picks, strict=True):
        if x and "state" in x:
            text = re.sub(r"^when\s+", "", ref.strip(), flags=re.IGNORECASE)
            parsed = named(scope, text)
            if parsed:
                key, _, value = parsed
                if (key, value) != x["state"]:
                    info["identity"] = False
            elif x.get("support"):
                # An unparsed reference must not silently select an obsolete value.
                info["identity"] = False
    return case, picks


def ingest_all(f, prior, lab, notes):
    assert sha(prior / "inventory.csv") == next(
        r["sha256"]
        for r in csv_rows(notes.parent / "temporal-assertions/hashes.csv")
        if r["path"] == "inventory.csv"
    )
    inventories = []
    cases = []
    edits = []
    folder = lab / "store"
    folder.mkdir(exist_ok=True)
    for row in csv_rows(prior / "inventory.csv"):
        scope = row["scope"]
        path = f / "inputs" / (scope + ".json")
        assert sha(path) == row["input"]
        raw = dict(load(path))
        index = read_index(prior, row)
        timeline = Timeline(scope)
        for t, text in sorted(raw.items()):
            timeline.report(t, text)
        edits.extend(timeline.trials)
        registries = {}
        for mode in ("prior", "abstract", "nearby"):
            ledger, events = ingest(scope, raw, index, include_abstract=mode != "prior")
            if mode == "nearby":
                nearby(raw, index, ledger)
            cases.extend(e["case"] for e in ledger.values())
            registries[mode] = {"ledger": ledger, "events": events}
        cases.extend(r["case"] for r in timeline.ledger.values())
        stored = folder / path.name
        write(
            stored,
            {
                "registries": registries,
                "states": timeline.ledger,
                "events": timeline.events,
                "last": timeline.previous,
            },
        )
        clauses = [
            x["quote"].strip().rstrip(".!") for group in index.values() for x in group
        ]
        inventories.append(
            dict(
                scope=scope,
                turns=len(raw),
                states=len(timeline.ledger),
                reports=len(timeline.events),
                changes=sum(bool(e["CORRECTS"]) for e in timeline.events),
                dated=len(clauses),
                candidate=sum(bool(CLAIM.match(s)) for s in clauses),
                parsed=sum(bool(named(scope, s)) for s in clauses),
                **{
                    mode: sum(
                        bool(answers(r["case"])[-1]) for r in reg["ledger"].values()
                    )
                    for mode, reg in registries.items()
                },
                sha=sha(stored),
            )
        )
    assert len(inventories) == 100 and proof("Referents", cases) == [
        answers(c) for c in cases
    ]
    if edits:
        assert proof("HistoryGate", [q for q, _ in edits]) == [v for _, v in edits]
    save(lab / "inventory.csv", inventories)
    print({k: sum(r[k] for r in inventories) for k in list(inventories[0])[1:-1]})


def run(prior, prev, lab, notes):
    hashes = {
        x["path"]: x["sha256"]
        for x in csv_rows(notes.parent / "temporal-independent/hashes.csv")
    }
    for k in ("ranks.json", "split/packets.json"):
        assert sha(prev / k) == hashes[k]
    ranks = load(prev / "ranks.json")
    base = load(prev / "split/packets.json")
    stored = {r["scope"]: r["sha"] for r in csv_rows(lab / "inventory.csv")}
    rows = []
    cases = []
    for inv in csv_rows(prior / "inventory.csv"):
        scope = inv["scope"]
        path = lab / "store" / (scope + ".json")
        assert sha(path) == stored[scope]
        state = load(path)
        timeline = Timeline(scope)
        timeline.ledger = state["states"]
        timeline.events = state["events"]
        timeline.previous = state["last"]
        idx = read_index(prior, inv)
        views = {k: bind(idx, reg, True) for k, reg in state["registries"].items()}
        views["history"] = attach(views["abstract"], timeline)
        views["nearby"] = attach(views["nearby"], timeline)
        for j in (1, 2):
            name = f"{scope}-{j}"
            item = base[name]
            refs = fragments(item["question"])
            for mode in ARMS:
                text = item["evidence"]
                assert len(text) <= 16000
                r = {
                    "name": name,
                    "arm": mode,
                    "parsed": int(bool(refs)),
                    "a": "",
                    "b": "",
                    "turn_a": "",
                    "turn_b": "",
                    "days": "",
                    "direct": 0,
                    "chars": len(text),
                    "packet": digest(text),
                }
                if refs:
                    case, picks = match(
                        scope, refs, [ranks[name + k]["rrf"] for k in "AB"], views[mode]
                    )
                    cases.append(case)
                    for k, (info, x) in zip("ab", picks, strict=True):
                        if accepts(info):
                            r[k] = x["key"]
                            r["turn_" + k] = x["turn"]
                    days = evaluate(case)
                    if days:
                        r["days"] = days
                        visible = all(
                            q in excerpt(text, t)
                            for _, x in picks
                            for t, q in x.get("support", [])
                        )
                        r["direct"] = int(visible and insert(item, picks, days) != item)
                rows.append(r)
    assert (
        len(rows) == 800
        and len(cases) == 664
        and proof("AssertionWalk", cases) == [evaluate(c) for c in cases]
    )
    write(lab / "cases.json", cases)
    save(lab / "decisions.csv", rows)
    for arm in ARMS:
        sel = [r for r in rows if r["arm"] == arm]
        print(
            arm,
            sum(bool(r[k]) for r in sel for k in "ab"),
            [(r["name"], r["days"], r["direct"]) for r in sel if r["days"]],
        )


if __name__ == "__main__":
    {"ingest": ingest_all, "run": run}[sys.argv[1]](*map(Path, sys.argv[2:]))
