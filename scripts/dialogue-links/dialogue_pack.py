"""Charge both speakers, their positions, and every character of each quotation."""

import json
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

import pyarrow.parquet as pq
from clauses import csv_rows
from identity_slots_dates import verify
from independent_search import terms
from legend import cost, raw
from measure import documents, files, save, sha, unpack
from packet import bank_for, checks
from reader import load

from reply_search import adjacent

TITLE = "Previous user excerpts above. Below, U and A mark adjacent user and assistant turns. Numbers are message positions. Excerpts can be incomplete. Advice is not action.\n"
ARMS = ("history", "flat", "opening", "focused", "selective")
ADVICE = re.compile(
    r"\b(?:your|you|assistant|reply|answer|response|responded|advice|advise\w*|recommend\w*|suggest\w*|propos\w*)\b",
    re.IGNORECASE,
)
HOLD = re.compile(
    r"\d|\b(?:not|never|no|unless|if|before|after|actually|instead|correction|cancelled|maybe|approximately)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=65536)
def line(text):
    return set(terms(text)), cost(text + "\n")


def clean(s):
    assert "␊" not in s and "␍" not in s
    return s.replace("\n", "␊").replace("\r", "␍")


def excerpts(docs, meta, chosen, opening):
    for k in sorted(chosen, key=lambda k: int(k[1:])):
        i, _, user, reply = docs[k]
        u, a, _ = meta["clips"][k]
        if opening:
            a = 0
        assert i == int(k[1:]) and 0 <= u < len(user) and 0 <= a < len(reply)
        yield k, u, user[u : u + 120]
        yield "a" + str(i + 1), a, reply[a : a + 160]


def suffix(docs, meta, chosen, opening):
    if not chosen:
        return ""
    return TITLE + "".join(
        k.upper() + " " + clean(t) + "\n"
        for k, _, t in excerpts(docs, meta, chosen, opening)
    )


def removals(bank, page, q):
    want = set(terms(q))
    rows = page["rows"]
    best = {}
    costs = []
    freq = Counter()
    for j, (k, n, a, b) in enumerate(rows):
        part = bank[k][n][2][a:b]
        bag, price = line(part)
        value = (len(want & bag), bool(HOLD.search(part)), n == 0, -n)
        best[k] = max(best.get(k, (value, j)), (value, j))
        freq[part] += 1
        costs.append((value, j, len(part) + 1, price, part))
    protect = {j for _, j in best.values()}
    return [
        (j, size, price)
        for _, j, size, price, part in sorted(costs)
        if j not in protect and freq[part] == 1
    ]


def layout(bank, old, docs, meta, q, cap):
    original = raw(bank, old)
    assert cost(original) == cap and len(original) <= 32000
    marginal = removals(bank, old, q)
    # Charge a common core against the maximum of three alternatives.
    # Recheck the full serialization after each change, including line references.
    width = min(len(meta["Joint"]), len(meta["Flat"]), 16)
    while width:
        group = {"flat": meta["Flat"][:width], "focused": meta["Joint"][:width]}
        group["opening"] = group["focused"]
        blocks = {m: suffix(docs, meta, x, m == "opening") for m, x in group.items()}
        need = max(map(len, blocks.values())) + len(original) - 32000
        units = max(cost(t) for t in blocks.values())
        omit = set()
        for j, size, price in marginal:
            if need <= 0 and units <= 0:
                break
            omit.add(j)
            need -= size
            units -= price
        if need > 0 or units > 0:
            width -= 1
            continue
        while len(omit) <= len(marginal):
            core = {
                **old,
                "rows": [row for j, row in enumerate(old["rows"]) if j not in omit],
            }
            base = raw(bank, core)
            if all(
                len(base + t) <= 32000 and cost(base + t) <= cap
                for t in blocks.values()
            ):
                return {
                    "omit": sorted(omit),
                    "width": width,
                    "select": bool(ADVICE.search(q)),
                }
            if len(omit) == len(marginal):
                break
            omit.add(marginal[len(omit)][0])
        width -= 1
    return {"omit": [], "width": 0, "select": False}


def decode(bank, old, docs, meta, plan, arm):
    from repeat import unpack as unpack_page

    if arm == "selective":
        arm = "focused" if plan["select"] else "history"
    if arm == "history":
        return raw(bank, old), unpack_page(bank, old)[2]
    omit = set(plan["omit"])
    core = {**old, "rows": [row for j, row in enumerate(old["rows"]) if j not in omit]}
    view = unpack_page(bank, core)[2]
    chosen = meta["Flat" if arm == "flat" else "Joint"][: plan["width"]]
    extra = suffix(docs, meta, chosen, arm == "opening")
    if chosen:
        for row, (k, a, t) in zip(
            extra[len(TITLE) :].split("\n")[:-1],
            excerpts(docs, meta, chosen, arm == "opening"),
            strict=True,
        ):
            label, raw_text = row.split(" ", 1)
            piece = raw_text.replace("␊", "\n").replace("␍", "\r")
            assert label == k.upper() and piece == t
            view.setdefault(k, []).append((a, a + len(t), piece))
    return raw(bank, core) + extra, view


def chats(s, score=False):
    src = s / "beam-full-2026-12-17/sources"
    columns = ["conversation_id", "chat"] + (["probing_questions"] if score else [])
    for level, path in files(src / "100K/data.parquet", src, src / "10M"):
        for batch in pq.ParquetFile(path).iter_batches(batch_size=1, columns=columns):
            row = batch.to_pylist()[0]
            turns = list(unpack(row["chat"]))
            yield (
                f"{level}-{int(row['conversation_id']):02}",
                turns,
                row.get("probing_questions"),
            )


def stream(s, notes, trace, out, score=False):
    verify(notes, trace / "focused", "seal.csv", "source-traces/focused")
    hashes = {r["file"]: r["sha256"] for r in csv_rows(out / "rank-seal.csv")}
    caps = {r["name"]: int(r["ceiling"]) for r in csv_rows(trace / "focused/paths.csv")}
    graphs, _ = checks(notes)
    for scope, turns, labels in chats(s, score):
        docs = documents(turns)
        pairs = adjacent(turns, len(turns))
        f = scope + ".json"
        assert sha(out / "rank" / f) == hashes.pop("rank/" + f)
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        prior = load(trace / "focused/pack" / f)
        records = []
        for i, (q, meta) in enumerate(
            zip(blind, load(out / "rank" / f), strict=True), 1
        ):
            name = f"{scope}-{i}"
            assert all((int(k[1:]), int(k[1:]) + 1) in pairs for k in meta["clips"])
            assert meta["live"] == len(meta["clips"])
            records.append(
                (name, q["question"], prior[name]["Pair"], meta, caps.pop(name))
            )
        assert len(records) == 20
        yield scope, turns, labels, bank, docs, records
    assert not hashes and not caps


def run(s, notes, trace, out):
    (out / "pack").mkdir()
    files = []
    total = 0
    for scope, _, _, bank, docs, records in stream(s, notes, trace, out):
        pages = {
            name: layout(bank, old, docs, meta, q, cap)
            for name, q, old, meta, cap in records
        }
        path = out / "pack" / (scope + ".json")
        path.write_text(json.dumps(pages, separators=(",", ":")))
        files.append(path)
        total += len(pages)
        print(scope, flush=True)
    assert total == 2000
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in [out / "rank-seal.csv", *files]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
