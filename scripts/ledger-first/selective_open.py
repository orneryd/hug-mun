"""Reopen a complete assertion without dropping another source or exceeding the cap."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from operation_router import spread
from operation_router_dense import label, restore_compact, short
from reader import load
from span_read import LIMIT, bag
from specialist_extract import fictional
from timeline_axes import STUDY as AXES
from timeline_axes_graph import select
from timeline_axes_search import LIMITS, merge, ranked_inputs, vocabulary

STUDY = "temporal-selective-open"
METHODS = ("clip", "cheap", "terms", "uncertain")


def priorities(case, letters):
    model, _ = select(case, letters)
    result = {}
    for options, pick in zip(case["options"], model, strict=True):
        for turn, j, _ in options:
            key = ("u" + str(turn), j)
            tier = int(pick == options[0])
            result[key] = min(tier, result.get(key, 2))
    return result


def lines(ptr):
    return [(k, j, a, b) for k, group in ptr.items() for j, a, b in group]


def render(bank, rows, chosen):
    # The address table remains in the caller's packet scope and never crosses a prompt.
    material = defaultdict(list)
    out = []
    for i, (k, j, a, b) in enumerate(rows):
        lo, hi, body, *_ = bank[k][j]
        assert 0 <= a < b <= hi - lo == len(body)
        if i in chosen:
            assert (a, b) != (0, len(body))
            a, b = 0, len(body)
        assert "␊" not in body and "␍" not in body
        out.append(
            short(i) + " " + body[a:b].replace("\n", "␊").replace("\r", "␍") + "\n"
        )
        material[k].append((lo + a, lo + b, body[a:b]))
    encoded = "".join(out)
    assert len(encoded) <= LIMIT and all(0 <= i < len(rows) for i in chosen)
    for i, line in enumerate(encoded.split("\n")[:-1]):
        tag, literal = line.split(" ", 1)
        assert tag == short(i)
        k, j, a, b = rows[int(tag, 36)]
        text = bank[k][j][2]
        assert literal.replace("␊", "\n").replace("␍", "\r") == (
            text if i in chosen else text[a:b]
        )
    return len(encoded), dict(material)


def choose(options, method, remaining):
    assert method in METHODS and remaining >= 0
    if method == "clip":
        return []

    def score(entry):
        i, cost, missing, tier = entry
        return (
            tier if method == "uncertain" else 0,
            -missing / cost if method != "cheap" else 0,
            cost,
            i,
        )

    picked = []
    for i, cost, _, _ in sorted(options, key=score):
        if cost <= remaining:
            picked.append(i)
            remaining -= cost
    return sorted(picked)


def allocate(bank, ptr, search, tiers, name, width):
    rows = lines(ptr)
    original, old = restore_compact(bank, ptr)
    size, same = render(bank, rows, set())
    assert old == same and size <= original
    want = {w for w in bag(search) if len(w) > 2}
    options = []
    for i, (k, j, a, b) in enumerate(rows):
        text = bank[k][j][2]
        cost = len(text) - (b - a)
        if cost:
            gain = len((bag(text) - bag(text[a:b])) & want)
            options.append((i, cost, gain, tiers.get((k, j), 2)))
    arms = {}
    meta = []
    costs = {i: c for i, c, _, _ in options}
    for method in METHODS:
        picks = choose(options, method, LIMIT - size)
        extra = sum(costs[i] for i in picks)
        assert size + extra <= LIMIT
        arms[method] = picks
        meta.append(
            {
                "name": name,
                "width": width,
                "method": method,
                "turns": len(ptr),
                "lines": len(rows),
                "original": original,
                "compact": size,
                "extra": extra,
                "chars": size + extra,
                "whole": len(rows) - len(costs) + len(picks),
                "reopened": len(picks),
                "uncertain": sum(t == 0 and i in picks for i, _, _, t in options),
            }
        )
    return {"ptr": ptr, "open": arms}, meta


def police(notes):
    reports, _ = fictional(notes / "temporal-agreement")
    addresses = {}
    records = []
    bank = {
        "u" + str(i): [(0, len(x["text"]), x["text"])] for i, x in enumerate(reports, 1)
    }
    for stage in ("arrival", "final"):
        for x in reports:
            keys = [
                f"u{i}"
                for i, r in enumerate(reports, 1)
                if stage == "final" or int(r["received"]) <= int(x["received"])
            ]
            ptr = {k: [[0, 0, len(bank[k][0][2])]] for k in keys}
            key = x["id"] + "_" + stage
            packet, meta = allocate(bank, ptr, "", {}, key, 0)
            assert all(m["reopened"] == 0 for m in meta)
            addresses[key] = packet
            records.extend(meta)
    return bank, addresses, records


def prepare(s, notes, base, prior, axes, out):
    folder = out / "packets"
    folder.mkdir(parents=True)
    for r in csv_rows(notes / AXES / "seal.csv"):
        if r["file"] in ("cases.json", "reader.csv"):
            assert sha(axes / r["file"]) == r["sha256"]
    cases = load(axes / "cases.json")
    letters = {r["name"]: r["letters"] for r in csv_rows(axes / "reader.csv")}
    graphs = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    assert sha(prior / "views.csv") == sha(notes / "temporal-event-requery/views.csv")
    sizes = []
    for r in csv_rows(prior / "views.csv"):
        scope = r["scope"]
        file = scope + ".json"
        assert (
            sha(prior / "pool" / file) == r["pool"]
            and sha(base / "graph" / file) == graphs[scope]
        )
        pools = load(prior / "pool" / file)
        bank = {"u" + k: v for k, v in load(base / "graph" / file)[1].items()}
        questions = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        words, idf = vocabulary(bank)
        packets = {}
        for i, (item, group) in enumerate(zip(questions, pools, strict=True), 1):
            name = f"{scope}-{i}"
            case = cases.pop(name, None)
            tiers = priorities(case, letters.pop(name, "")) if case else {}
            x = case or {"q": item["question"], "lines": [], "options": []}
            assert item["question"] == x["q"]
            ranked, text, weights = ranked_inputs(bank, group, x, words, idf)
            order = merge(ranked, x["options"])
            for n in LIMITS:
                _, ptr = spread(bank, order[:n], text, label, weights)
                packet, meta = allocate(bank, ptr, text, tiers, name, n)
                packets[f"{name}_{n}"] = packet
                sizes.extend(meta)
        (folder / file).write_text(json.dumps(packets, separators=(",", ":")))
        print(scope, len(sizes), flush=True)
    assert not cases and not letters and len(sizes) == 16000
    _, packets, records = police(notes)
    (folder / "fiction.json").write_text(json.dumps(packets, separators=(",", ":")))
    save(out / "sizes.csv", sizes)
    save(out / "fiction.csv", records)
    files = [out / "sizes.csv", out / "fiction.csv", *sorted(folder.glob("*.json"))]
    assert len(files) == 103
    save(
        out / "seal.csv",
        [{"file": str(f.relative_to(out)), "sha256": sha(f)} for f in files],
    )


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
