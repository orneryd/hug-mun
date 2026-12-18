"""Freeze separate searches and verification before reading outcome data."""

import re
import sys
from datetime import date
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from endpoint_refs import fragments
from independent_gate import accepts, evaluate, follow, ledger, resolve
from leads_luna import write
from measure import save, sha
from neighbor_trial import proof
from partial_panel import main
from reader import digest, load
from temporal_packets import INTRO, LIMIT

ARMS = ["pool", "fields", "split", "separate", "chain"]
MARK = re.compile(r"(?m)^\[Turn (\d+)\] ")
TAIL = re.compile(r"\s*->->\s*[\d,]+\s*$")


def pairs(a, b):
    return " ".join(
        f"{a[i]}/{b[j]}"
        for i, j in ((0, 0), (0, 1), (1, 0))
        if i < len(a) and j < len(b)
    )


def marker(a, x):
    if not accepts(a):
        return ""
    dt = (
        date.fromordinal(a["ordinal"]).isoformat()
        if a["ordinal"]
        else f"{x['month']}/{x['day']} (year unknown)"
    )
    return f"T{a['turn']} {'occurred' if a['occurred'] else 'planned'} {dt}"


def pack(base, raw, ranks, chosen, elapsed):
    evidence = base["evidence"]
    assert evidence.startswith(INTRO)
    marks = list(MARK.finditer(evidence))
    intro = evidence[: marks[0].start()]
    chunks = {
        int(m[1]): evidence[
            m.start() : marks[i + 1].start() if i + 1 < len(marks) else None
        ]
        for i, m in enumerate(marks)
    }
    assert set(chunks) == set(base["ids"])
    protect = set(map(int, re.findall(r"\bT(\d+)\b", intro)))
    hints = []
    notes = []
    for side, channel, (a, x) in zip(("A", "B"), ranks, chosen, strict=True):
        protect.update(channel[:2])
        hints.append(side + " " + "/".join(f"T{t}" for t in channel[:2]))
        if accepts(a):
            protect.add(a["turn"])
            notes.append(side + " " + marker(a, x))
    for t in sorted(protect):
        text = TAIL.sub("", raw[t]).strip()
        if t not in chunks:
            chunks[t] = f"[Turn {t}] " + text[:1000] + "\n"
        for a, x in chosen:
            if accepts(a) and a["turn"] == t and x["quote"] not in chunks[t]:
                start = max(0, x["lo"] - 160)
                chunks[t] = (
                    f"[Turn {t}] " + TAIL.sub("", raw[t])[start : start + 1000] + "\n"
                )
    hints = (
        "Candidate turns in question order (unverified): " + ", ".join(hints) + ".\n"
    )
    if elapsed is not None:
        notes.append(f"Elapsed A to B: {elapsed} days")
    added = (
        ("Check dated evidence against the question: " + " | ".join(notes) + ".\n")
        if notes
        else ""
    )
    ranksum = {
        t: sum(1 / (60 + v.index(t) + 1) for v in ranks if t in v) for t in chunks
    }
    size = len(intro) + len(hints) + len(added) + sum(map(len, chunks.values()))
    for t in sorted(
        chunks.keys() - protect, key=lambda t: (ranksum[t], -len(chunks[t]), t)
    ):
        if size <= LIMIT:
            break
        size -= len(chunks.pop(t))
    assert size <= LIMIT and protect <= chunks.keys()
    body = "".join(chunks[k] for k in sorted(chunks))
    for a, x in chosen:
        if accepts(a):
            assert x["quote"] in excerpt(body, a["turn"])
    return [
        base | {"ids": sorted(chunks), "evidence": intro + hints + header + body}
        for header in ("", added)
    ]


def run(f, store, prev, lab, strict=False):
    indexes = load(lab / "ranks.json")
    base = {a: load(prev / a / "packets.json") for a in ARMS[:3]}
    old = {(x["name"], x["arm"]): x for x in csv_rows(prev / "selection.csv")}
    new = {"separate": {}, "chain": {}}
    traces = []
    cases = []
    audits = []
    for inv in csv_rows(store / "inventory.csv"):
        scope = inv["scope"]
        rpath = f / "inputs" / (scope + ".json")
        path = store / "store" / rpath.name
        assert sha(rpath) == inv["input_sha"] and sha(path) == inv["store_sha"]
        raw = dict(load(rpath))
        index, successors = ledger(scope, raw, load(path), strict)
        for j in (1, 2):
            name = f"{scope}-{j}"
            p = base["split"][name]
            refs = fragments(p["question"])
            info = {
                "name": name,
                "parsed": int(bool(refs)),
                "verified_a": 0,
                "verified_b": 0,
                "amb_a": 0,
                "amb_b": 0,
                "turn_a": "",
                "turn_b": "",
                "full_a": 0,
                "full_b": 0,
                "linked": 0,
                "steps": 0,
                "days": "",
                "path_hash": "",
            }
            options = old[name, "fields"]["pairs"]
            if refs:
                ranks = [indexes[name + k]["rrf"] for k in "AB"]
                chosen = [
                    resolve(scope, s, v, index, strict)
                    for s, v in zip(refs, ranks, strict=True)
                ]
                (a, _), (b, _) = chosen
                path_edges = follow(a, b, successors)
                checked = evaluate(a, b, path_edges)
                cases.append({"a": a, "b": b, "path": path_edges})
                for key, x in zip("ab", (a, b), strict=True):
                    info["verified_" + key] = int(accepts(x))
                    info["amb_" + key] = int(x["ambiguous"])
                    info["turn_" + key] = x["turn"] if accepts(x) else ""
                    info["full_" + key] = int(
                        accepts(x) and x["ordinal"] > 0 and x["occurred"]
                    )
                info.update(
                    linked=int(checked[2]),
                    steps=len(path_edges),
                    days=checked[3] or "",
                    path_hash=digest(path_edges),
                )
                options = pairs(*ranks)
                separate, chain = pack(p, raw, ranks, chosen, checked[-1])
            else:
                separate = chain = p
            audits.append(info)
            new["separate"][name] = separate
            new["chain"][name] = chain
            for arm in ARMS:
                item = (base if arm in base else new)[arm][name]
                text = item["evidence"]
                assert len(text) <= LIMIT and item["question"] == p["question"]
                traces.append(
                    {
                        "name": name,
                        "arm": arm,
                        "packet": digest(text),
                        "chars": len(text),
                        "pairs": old[name, arm]["pairs"] if arm in base else options,
                        "changed": int(text != p["evidence"]),
                    }
                )
    expected = [evaluate(**x) for x in cases]
    assert len(audits) == 200 and proof("Endpoints", cases) == expected
    for k, v in new.items():
        (lab / k).mkdir(exist_ok=True)
        write(lab / k / "packets.json", v)
    write(lab / "cases.json", cases)
    save(lab / "decisions.csv", audits)
    save(lab / "selection.csv", traces)
    print(
        {
            k: sum(r[k] for r in audits)
            for k in (
                "parsed",
                "verified_a",
                "verified_b",
                "full_a",
                "full_b",
                "amb_a",
                "amb_b",
                "linked",
            )
        }
    )


if __name__ == "__main__":
    if sys.argv[1] == "adjust":
        run(*map(Path, sys.argv[2:]), strict=True)
    elif sys.argv[1] == "build":
        run(*map(Path, sys.argv[2:]))
    else:
        main(ARMS)
