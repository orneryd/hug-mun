"""A page-local lossless representation. No reference can cross a page boundary."""

import ast
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from assess import interval
from dialogue_pack import chats
from dual_pack import flatten, sources
from measure import save
from page import Reader

from inventory import addresses

LIMITS = (32000, 128000)
SPLIT = re.compile(r"(?<=[.!?])(?=\s)|(?<=\n)")


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def encode(text, known):
    pos = 0
    pieces = []
    additions = {}
    for part in SPLIT.split(text):
        if len(part) >= 20 and part in known:
            pieces.append(known[part])
        else:
            if len(part) >= 20:
                additions.setdefault(part, pos)
            if pieces and isinstance(pieces[-1], str):
                pieces[-1] += part
            elif part:
                pieces.append(part)
        pos += len(part)
    assert pos == len(text)
    if all(isinstance(x, str) for x in pieces) or len(dump(text)) <= len(dump(pieces)):
        return text, additions
    return pieces, additions


def unpack(code, prior):
    if isinstance(code, str):
        return code
    result = []
    for piece in code:
        if isinstance(piece, str):
            result.append(piece)
        else:
            i, lo, n = piece
            if not (
                0 <= i < len(prior) and 0 <= lo and 0 < n and lo + n <= len(prior[i])
            ):
                raise ValueError("out-of-scope reference")
            result.append(prior[i][lo : lo + n])
    return "".join(result)


def sizes(exchanges, max_size):
    prior = []
    known = {}
    totals = []
    raw = short = refs = 0
    for exchange in exchanges:
        plain = dump(exchange) + "\n"
        encoded = []
        for key, role, time, text in exchange:
            code, additions = encode(text, known)
            for part, lo in additions.items():
                known.setdefault(part, [len(prior), lo, len(part)])
            if not isinstance(code, str):
                refs += sum(not isinstance(x, str) for x in code)
            encoded.append([key, role, time, code])
            prior.append(text)
        payload = dump(encoded) + "\n"
        assert len(payload) <= len(plain)
        raw += len(plain)
        short += len(payload)
        if short > max_size:
            break
        offset = len(prior) - len(exchange)
        parsed = json.loads(payload)
        assert len(parsed) == len(exchange)
        for j, (key, role, time, code) in enumerate(parsed):
            # Prior values were checked in sequence. Only a strict prefix is visible.
            decoded = unpack(code, prior[: offset + j])
            assert [key, role, time, decoded] == exchange[j]
        totals.append([raw, short, refs])
    return totals


def stats(totals, cap):
    a = sum(x[0] <= cap for x in totals)
    b = sum(x[1] <= cap for x in totals)
    assert b >= a
    return {
        "plain": a,
        "packed": b,
        "plain_cost": totals[a - 1][0] if a else 0,
        "matched_cost": totals[a - 1][1] if a else 0,
        "packed_cost": totals[b - 1][1] if b else 0,
        "refs": totals[b - 1][2] if b else 0,
    }


def run(s, out):
    dest = out / "packed"
    dest.mkdir()
    for k, ts, _ in chats(s, False):
        r = Reader(s / "chain-reader-v1/final/chains", k)
        _, directory = addresses(ts)
        records = [
            [
                [
                    x,
                    directory[x]["role"],
                    directory[x]["time_anchor"],
                    directory[x]["content"],
                ]
                for x in pair
                if x
            ]
            for pair in zip(r.keys, r.replies, strict=True)
        ]
        with np.load(out / "orders" / (k + ".npz")) as f:
            m = f["mention"]
        result = []
        for order in m:
            costs = sizes((records[i] for i in order), max(LIMITS))
            result.append([stats(costs, c) for c in LIMITS])
        (dest / (k + ".json")).write_text(dump(result))
    with (
        Path(__file__).resolve().parents[2]
        / "notes/ai-generated/temporal-agreement/reports.csv"
    ).open() as f:
        reports = sorted(csv.DictReader(f), key=lambda x: int(x["received"]))
    totals = sizes(
        ([[x["id"], x["source"], x["received"], x["text"]]] for x in reports),
        max(LIMITS),
    )
    assert len(totals) == len(reports)
    save(out / "police_pack.csv", [dict(limit=c, **stats(totals, c)) for c in LIMITS])


def score(s, out):
    results = defaultdict(Counter)
    sample = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for k, ts, meta in chats(s, True):
        r = Reader(s / "chain-reader-v1/final/chains", k)
        index, _ = addresses(ts)
        lookup = {
            x: i
            for i, pair in enumerate(zip(r.keys, r.replies, strict=True))
            for x in pair
            if x
        }
        tasks = [q for qs in ast.literal_eval(meta).values() for q in qs]
        rows = json.loads((out / "packed" / (k + ".json")).read_text())
        with np.load(out / "orders" / (k + ".npz")) as f:
            m = f["mention"]
        for w, q, row in zip(m, tasks, rows, strict=True):
            ids = q.get("source_chat_ids")
            valid = sources(ids, index)[0] in ("valid", "nonuser")
            for c, v in zip(LIMITS, row, strict=True):
                n = v["plain"]
                b = v["packed"]
                results[c].update(n=1, empty=int(not b), grows=int(b > n), **v)
                if not valid:
                    continue
                need = [lookup[index[x][0]] for x in set(flatten(ids))]
                old = set(w[:n])
                new = set(w[:b])
                assert old <= new
                a = sum(j in old for j in need)
                z = sum(j in new for j in need)
                hit = int(z == len(need))
                baseline = int(a == len(need))
                results[c].update(
                    scored=1,
                    original=baseline,
                    complete=hit,
                    old_refs=a,
                    new_refs=z,
                    won=int(hit > baseline),
                    lost=int(baseline > hit),
                )
                sample[c][k][0] += hit - baseline
                sample[c][k][1] += 1
    save(
        out / "packing.csv",
        [
            dict(limit=c, **v, low=interval(sample[c])[0], high=interval(sample[c])[1])
            for c, v in results.items()
        ],
    )


if __name__ == "__main__":
    scratch, output = map(Path, sys.argv[1:])
    run(scratch, output)
    score(scratch, output)
