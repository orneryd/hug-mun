"""Rank units independently of document class. Input adapters never pass gold evidence."""

import hashlib
import json
import math
import re
import sys
import zipfile
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from clauses import csv_rows
from discover import graph
from measure import save, sha
from packet import bank_for, checks
from reader import load
from timeline_axes import keywords


def load_public(root):
    raw = zipfile.ZipFile(root / "contract.zip").read("contract-nli/dev.json")
    assert (
        hashlib.sha256(raw).hexdigest()
        == "310af7d661d2ab50ee3700169cef524c75f39fb296bbf5a515c229eb0f42e68e"
    )
    assert (
        sha(root / "fin.json")
        == "a847fb7e0d61a3125a1e2909852df6b89f1ee64d2c5ff1bf689e332214deee51"
    )
    return json.loads(raw), load(root / "fin.json")


def adapters(s, notes, root):
    c, f = load_public(root)
    for i, d in enumerate(c["documents"]):
        units = [(str(j), d["text"][a:b], None) for j, (a, b) in enumerate(d["spans"])]
        yield (
            "contract",
            i,
            units,
            [(k, r["hypothesis"]) for k, r in c["labels"].items()],
        )
    for i, d in enumerate(f):
        n = len(d["pre_text"])
        units = [("text_" + str(j), v, None) for j, v in enumerate(d["pre_text"])]
        units.extend(
            (
                "table_" + str(j),
                " | ".join(r),
                None if not j else ("table_0", d["table"][0], r),
            )
            for j, r in enumerate(d["table"])
        )
        units.extend(
            ("text_" + str(n + j), v, None) for j, v in enumerate(d["post_text"])
        )
        yield "finance", i, units, [("0", d["qa"]["question"])]
    graphs, _ = checks(notes)
    for file in sorted((s / "beam-m3-2026-12-17/data").glob("*/blind.json")):
        key = file.parent.name
        bank = bank_for(s / "event-spans-v1", key, graphs[key])
        units = [(k, " ".join(r[2] for r in v), None) for k, v in bank.items()]
        yield (
            "beam",
            key,
            units,
            [(str(j), q["question"]) for j, q in enumerate(load(file))],
        )
    reports = csv_rows(notes / "temporal-agreement/reports.csv")
    for r in reports:
        units = [
            (p["id"], p["text"], None)
            for p in reports
            if int(p["received"]) < int(r["received"])
        ]
        yield "reports", r["id"], units, [("0", r["text"])]


DEFINITION = re.compile(
    r'["“]([\w -]{2,55})["”]\s+(?:shall\s+)?means?\s+([^.;\n]{3,160})', re.IGNORECASE
)


def enrich(units):
    definitions = defaultdict(list)
    out = []
    edges = {}
    for i, (_, text, cells) in enumerate(units):
        for hit in DEFINITION.finditer(text):
            definitions[hit[1].casefold()].append((i, hit[2]))
    offsets = {k: i for i, (k, _, _) in enumerate(units)}
    for i, (_, text, cells) in enumerate(units):
        context = []
        if cells:
            k, labels, row = cells
            context.append(
                " | ".join(
                    f"{key} = {v}"
                    for key, v in zip(labels, row, strict=True)
                    if key and v
                )
            )
            edges[i] = offsets[k]
        for term, items in definitions.items():
            if len(items) != 1:
                continue
            j, body = items[0]
            if j < i and re.search(
                r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE
            ):
                context.append(body)
                edges.setdefault(i, j)
        out.append((text + " " + " ".join(context)).strip())
    return out, edges


@lru_cache(maxsize=200000)
def hashed(token):
    return int.from_bytes(hashlib.sha256(token.encode()).digest()[:2], "little") % 256


def vector(t):
    v = np.zeros(256, np.float32)
    for w in sorted(t):
        v[hashed(w)] += 1
    if not v.any():
        v[0] = 1
    return (v / np.linalg.norm(v)).tolist()


def pick(units, rank, cap):
    chosen = []
    used = 0
    for i in rank:
        k, t, _ = units[i]
        if used + len(t) + 16 <= cap:
            used += len(t) + 16
            chosen.append(k)
        if len(chosen) == 4:
            break
    return chosen, used


def rank(execute, units, queries, cap):
    raw = [u[1] for u in units]
    expanded, edges = enrich(units)
    for method, texts in (("plain", raw), ("context", expanded)):
        parts = [keywords(t) for t in texts]
        freq = Counter(w for p in parts for w in p)
        weight = {w: math.log((len(parts) + 1) / (n + 0.5)) for w, n in freq.items()}
        for key, q in queries:
            want = keywords(q)
            scores = [
                sum(weight[w] for w in sorted(ws & want)) / math.sqrt(8 + len(ws))
                for ws in parts
            ]
            first = sorted(range(len(parts)), key=lambda i: -scores[i])[:48]
            links = []
            for j in first:
                if j:
                    parent = edges.get(j, j - 1) if method == "context" else j - 1
                    assert parent < j
                    links.append(["d" + str(j), "d" + str(parent)])
                if len(links) == 24:
                    break
            active = sorted(set(first) | {int(b[1:]) for _, b in links})
            hits = {}
            if active:
                docs = [
                    {
                        "ID": "d" + str(i),
                        "Turn": t + 1,
                        "Text": texts[i] or " ",
                        "Vector": vector(parts[i]),
                    }
                    for t, i in enumerate(active)
                ]
                hits = execute(
                    {
                        "Query": q,
                        "Vector": vector(want),
                        "Inspect": True,
                        "Reports": docs,
                        "Cut": len(docs),
                        "Links": links,
                    }
                )
                assert (hits.get("Live") or []) == links
            for mode in ("Flat", "Joint"):
                r = [int(x[1:]) for x in hits.get(mode) or []]
                shown, used = pick(units, r, cap)
                yield {
                    "q": key,
                    "view": method,
                    "mode": mode,
                    "links": len(links),
                    "enriched": len(edges),
                    "changed": sum(i in edges for i in active),
                    "used": used,
                    "picks": shown,
                }


def run(s, notes, root, prior, out):
    out.mkdir()
    (out / "probe").symlink_to(prior / "base/graph/probe")
    rows = []
    with graph(out) as execute:
        for kind, k, units, questions in adapters(s, notes, root):
            for entry in rank(
                execute, units, questions, 16000 if kind == "reports" else 32000
            ):
                rows.append({"corpus": kind, "id": k, **entry})
    assert len(rows) == 4 * (61 * 17 + 883 + 2000 + 20)
    p = out / "results.json"
    p.write_text(json.dumps(rows))
    save(out / "results-seal.csv", [{"file": p.name, "sha256": sha(p)}])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
