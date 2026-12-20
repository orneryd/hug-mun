"""Choose by what a reader can actually see within a fixed per-report budget."""

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from operation_router_dense import label, restore_compact
from reader import load
from span_read import bag


def utility(terms, weights, whole):
    return sum(weights.get(w, 0) for w in sorted(terms)) + 100 * whole


def optimize(k, spans, ptr, weights):
    cap = 0
    seen = set()
    complete = 0
    for idx, a, b in ptr:
        lo, _, text = spans[idx][:3]
        cap += len(label(k, lo + a, 0)) + b - a + 1
        seen.update(bag(text[a:b]))
        complete += int(a == 0 and b == len(text))
    high = utility(seen, weights, complete)
    winner = ptr
    for idx, x in enumerate(spans):
        lo, hi, text = x[:3]
        if not text or not any(w in weights for w in bag(text)):
            continue
        if len(text) + len(label(k, lo, hi)) + 1 <= cap:
            score = utility(bag(text), weights, 1)
            if score > high:
                high = score
                winner = [[idx, 0, len(text)]]
            continue
        if utility(bag(text), weights, 0) <= high:
            continue
        words = list(re.finditer(r"\S+", text))
        features = [bag(w[0]) & weights.keys() for w in words]
        freq = Counter()
        start = total = 0
        for stop, word in enumerate(words):
            for term in features[stop]:
                freq[term] += 1
                if freq[term] == 1:
                    total += weights[term]
            end = word.end()
            while (
                start <= stop
                and end
                - words[start].start()
                + len(label(k, lo + words[start].start(), 0))
                + 1
                > cap
            ):
                for term in features[start]:
                    freq[term] -= 1
                    if freq[term] == 0:
                        total -= weights[term]
                start += 1
            if total > high and start <= stop:
                a = words[start].start()
                score = utility(bag(text[a:end]), weights, 0)
                if score > high:
                    high = score
                    winner = [[idx, a, end]]
    return winner


def run(notes, base, axes, out):
    cases = load(axes / "cases.json")
    directory = out / "fragments"
    directory.mkdir(exist_ok=True)
    tally = []
    fixture = csv_rows(notes / "temporal-agreement/reports.csv")
    fake = {
        "u" + str(i): [(0, len(r["text"]), r["text"])] for i, r in enumerate(fixture, 1)
    }
    for stage in ("arrival", "final"):
        for report in fixture:
            bank = {
                k: v
                for k, v in fake.items()
                if stage == "final"
                or int(fixture[int(k[1:]) - 1]["received"]) <= int(report["received"])
            }
            parts = {}
            for k, x in bank.items():
                ptr = [[0, 0, len(x[0][2])]]
                parts[k] = optimize(k, x, ptr, {w: 100 for w in bag(report["text"])})
                assert parts[k] == ptr
            restore_compact(bank, parts)
    for file in sorted((axes / "packets").glob("*.json")):
        bank = {"u" + k: v for k, v in load(base / "graph" / file.name)[1].items()}
        original = load(file)
        result = {}
        for key, (_, ptr) in original.items():
            name, mode, width = key.split("_")
            if mode != "expand":
                continue
            c = cases[name]
            terms = {w for w in bag(" ".join([c["q"], *c["lines"]])) if len(w) > 2}
            df = Counter(
                w
                for k in ptr
                for w in set().union(*(bag(x[2]) for x in bank[k])) & terms
            )
            weights = {
                w: 100 + round(100 * math.log((1 + len(ptr)) / (1 + n)))
                for w, n in df.items()
            }
            updated = {k: optimize(k, bank[k], v, weights) for k, v in ptr.items()}
            before, old = restore_compact(bank, ptr)
            after, new = restore_compact(bank, updated)
            assert before >= after and old.keys() == new.keys()
            row = {
                "name": name,
                "width": width,
                "before": before,
                "after": after,
                "turns": len(ptr),
                "changed": sum(ptr[k] != updated[k] for k in ptr),
            }
            for method, pieces in (("old", ptr), ("new", updated)):
                row[method + "_whole"] = sum(
                    any(a == 0 and b == len(bank[k][idx][2]) for idx, a, b in v)
                    for k, v in pieces.items()
                )
            tally.append(row)
            result[key] = updated
        (directory / file.name).write_text(json.dumps(result, separators=(",", ":")))
    assert len(tally) == 468 and len(fixture) == 20
    save(out / "fragments.csv", tally)
    files = ["fragments.csv"] + [
        "fragments/" + p.name for p in sorted(directory.glob("*.json"))
    ]
    assert len(files) == 101
    save(
        out / "fragment-seal.csv", [{"file": f, "sha256": sha(out / f)} for f in files]
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
