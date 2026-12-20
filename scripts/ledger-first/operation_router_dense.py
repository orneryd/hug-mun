"""Reversible compact source labels and a read-only projection for sequence queries."""

import json
import math
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from operation_router import route, spread
from operation_router_pack import NAME
from reader import load
from recursive_reports import READERS
from span_read import LIMIT, bag
from specialist_extract import fictional


@lru_cache(maxsize=50000)
def short(n):
    assert n >= 0
    a, b = divmod(n, 36)
    return (short(a) if a else "") + "0123456789abcdefghijklmnopqrstuvwxyz"[b]


def label(k, lo, hi):
    return short(int(k[1:])) + "." + short(lo) + " "


def restore_compact(bank, parts):
    selected = {}
    cost = 0
    for k, items in parts.items():
        selected[k] = []
        for i, a, b in items:
            lo, hi, body, *_ = bank[k][i]
            assert 0 <= a < b <= len(body) == hi - lo
            assert "␊" not in body and "␍" not in body
            encoded = body[a:b].replace("\n", "␊").replace("\r", "␍")
            line = label(k, lo + a, lo + b) + encoded + "\n"
            assert line.count("\n") == 1
            tag, content = line[:-1].split(" ", 1)
            content = content.replace("␊", "\n").replace("␍", "\r")
            t, offset = (int(x, 36) for x in tag.split("."))
            end = offset + len(content)
            assert (
                f"u{t}" == k
                and lo <= offset < end <= hi
                and content == body[offset - lo : end - lo]
            )
            cost += len(line)
            selected[k].append((offset, end, content))
    assert cost <= LIMIT
    return cost, selected


def fiction(notes, lab):
    items, _ = fictional(notes / "temporal-agreement")
    out = []
    for cut in ("arrival", "final"):
        for j, item in enumerate(items):
            bank = {
                f"u{i}": [(0, len(r["text"]), r["text"])]
                for i, r in enumerate(items, 1)
                if cut == "final" or int(r["received"]) <= int(item["received"])
            }
            size, ptr = spread(
                bank, list(bank), "Which observation happened first?", label
            )
            cost, result = restore_compact(bank, ptr)
            assert dict(bank) == result and size == cost
            out.append(
                {"report": item["id"], "cut": cut, "chars": cost, "intact": len(result)}
            )
    save(lab / "intact.csv", out)


def predict(s, notes, prior, lab):
    verify(notes, lab, "extra-seal.csv", NAME)
    fiction(notes, lab)
    records = []
    folder = lab / "dense"
    folder.mkdir(exist_ok=True)
    saved = []
    for r in csv_rows(prior / "views.csv"):
        scope = r["scope"]
        file = scope + ".json"
        bank = {"u" + k: v for k, v in load(prior / "graph" / file)[1].items()}
        words = {k: {w for x in xs for w in bag(x[2])} for k, xs in bank.items()}
        freq = Counter(w for ws in words.values() for w in ws)
        idf = {w: math.log((len(bank) + 1) / (n + 0.5)) for w, n in freq.items()}
        pools = load(prior / "pool" / file)
        questions = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        selected = {}
        for i, (row, group) in enumerate(zip(questions, pools, strict=True), 1):
            q = row["question"]
            if route(q) != "sequence":
                continue
            query = bag(q)
            n = f"{scope}-{i}"
            scores = {
                k: sum(idf[w] for w in sorted(query & ws)) for k, ws in words.items()
            }
            ranked = sorted(bank, key=lambda k: -scores[k])
            weights = {
                w: 1 + min(5, int(idf[w])) + 6 * int(w in query)
                for w in freq
                if len(w) > 2
            }
            for arm, alt in zip(READERS, reversed(READERS), strict=True):
                order = list(dict.fromkeys(group[arm] + group[alt] + ranked))
                for limit in (192, 288, 384):
                    for method, w in (("short", None), ("dense", weights)):
                        size, parts = spread(bank, order[:limit], q, label, w)
                        assert restore_compact(bank, parts)[0] == size
                        selected[f"{n}_{arm}_{limit}_{method}"] = parts
                        records.append(
                            {
                                "name": n,
                                "arm": arm,
                                "limit": limit,
                                "method": method,
                                "size": size,
                                "turns": len(parts),
                            }
                        )
        path = folder / file
        path.write_text(json.dumps(selected, separators=(",", ":")))
        saved.append({"file": "dense/" + file, "sha256": sha(path)})
    save(lab / "density.csv", records)
    save(
        lab / "dense-seal.csv",
        saved
        + [{"file": f, "sha256": sha(lab / f)} for f in ("density.csv", "intact.csv")],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
