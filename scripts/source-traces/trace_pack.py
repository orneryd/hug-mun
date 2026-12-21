"""Follow provenance proposals from represented statements, preserving their reports."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

from build import CONTROLS, GENERIC
from clauses import csv_rows
from episodes import classify, exchange, tokens
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks, ranks
from reader import load
from reading import CAUTION
from timeline_axes import keywords

ARMS = ("loose", "flat", "Pair", "sibling")
MODES = {
    "loose": "guided",
    "flat": "flatChecked",
    "Pair": "guarded",
    "sibling": "guarded",
}


def choices(records, keys):
    table = defaultdict(list)
    for rec in records:
        table[rec["source"][0]].append(rec)
    methods = {}
    for m, source in MODES.items():
        order = []
        for k in keys:
            order.append(k)
            for rec in table[k]:
                a = rec[source]
                if a:
                    order.append(a[0])
        methods[m] = list(dict.fromkeys(order))[:8]
    return methods


def layout(bank, info, records, old, keys, q, chars, cap):
    want = keywords(q) - GENERIC
    rows = {tuple(r[:2]): r for r in old["rows"]}
    held = {k for k, j in rows}
    rank = {k: i for i, k in enumerate(keys)}
    ordered = sorted(
        (r for r in records if tuple(r["source"]) in rows),
        key=lambda r: (
            rank.get(r["source"][0], 100),
            -len(info(tuple(r["source"])).terms & want),
            r["source"],
        ),
    )
    keep = {tuple(r["source"]) for r in ordered}
    frequency = Counter(info(a).text for a in rows)
    best = {}
    merit = {}
    for a in rows:
        k, j = a
        x = info(a)
        merit[a] = len(x.terms & want) + 1 / (1 + j)
        if k not in best or merit[a] > merit[best[k]]:
            best[k] = a
        if (
            x.anchor
            or x.terms & want
            or CAUTION.search(x.text)
            or frequency[x.text] > 1
        ):
            keep.add(a)
    keep.update(best.values())
    proposals = {}
    for m, kind in MODES.items():
        order = []
        for r in ordered:
            if r[kind]:
                a = tuple(r[kind])
                if a not in rows:
                    order.append(a)
                else:
                    keep.add(a)
            if m == "sibling":
                k, j = r["source"]
                for h in (j - 1, j + 1):
                    if (
                        0 <= h < len(bank[k])
                        and (k, h) not in rows
                        and len(info((k, h)).text) <= 480
                        and info((k, h)).terms
                    ):
                        order.append((k, h))
        proposals[m] = list(dict.fromkeys(order))
    remove = []
    for a in sorted(rows.keys() - keep, key=lambda a: (merit[a], a)):
        lo, hi = rows[a][2:]
        text = info(a).text[lo:hi]
        remove.append((a, len(text) + 1, tokens(text)))
    extra = {a: info(a) for order in proposals.values() for a in order}
    stats = {}
    pages = {}
    for m, order in proposals.items():
        page, selected, n, t, c = exchange(bank, old, chars, cap, remove, order, extra)
        assert held <= {k for k, j, l, h in page["rows"]} and c <= 32000 and t <= cap
        pages[m] = page
        for key, val in {
            "tokens": t,
            "chars": c,
            "changed": int(bool(selected)),
            "offered": len(order),
            "added": len(selected),
            "removed": n,
            "outside": len({k for k, j in selected} - held),
        }.items():
            stats[m + "_" + key] = val
    return pages, stats


def run(s, notes, prior, space, fresh, out, study="source-traces"):
    verify(notes, out, "index-seal.csv", study)
    verify(notes, space, "headers-seal.csv", "timeline-space")
    base = prior / "base"
    for file, origin in [
        ("seal", "chain-gaps"),
        ("inventory", "measure-paths"),
        ("index", "action-index"),
    ]:
        verify(notes, base, file + ".csv", origin)
    for f in ("inventory.csv", "observations"):
        (out / f).symlink_to(base / f)
    assert sha(fresh / "seal.csv") == sha(notes / "find-prior/seal.csv")
    graphs, _ = checks(notes)
    limits = load(space / "headers.json")
    (out / "pack").mkdir()
    files = []
    shortlist = {}
    paths = []
    for item in csv_rows(fresh / "seal.csv"):
        scope = item["scope"]
        file = scope + ".json"
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        index = SimpleNamespace(
            bank=bank,
            cues=load(base / "actions" / file),
            pos={k: i for i, k in enumerate(bank)},
        )
        info = classify(index, load(base / "observations" / file))
        records = load(out / "index" / file)["records"]
        assert sha(fresh / "rank" / file) == item["sha256"]
        ranking = load(fresh / "rank" / file)
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        before = load(base / "pack" / file)
        pages = {}
        for i, (response, question) in enumerate(zip(ranking, blind, strict=True), 1):
            name = f"{scope}-{i}"
            keys = ranks(response, "Joint")
            q = question["question"]
            cap, _, _, chars = limits.pop(name)
            old = before[name]
            new, stats = layout(bank, info, records, old["prior"], keys, q, chars, cap)
            pages[name] = {m: old[m] for m in CONTROLS} | new
            shortlist[name] = {"prior": keys[:8], **choices(records, keys)}
            paths.append({"name": name, "ceiling": cap, **stats})
        path = out / "pack" / file
        path.write_text(json.dumps(pages, separators=(",", ":")))
        files.append(path)
        info.cache_clear()
        print(scope, flush=True)
    assert len(paths) == 2000 and not limits
    save(out / "paths.csv", paths)
    (out / "shortlist.json").write_text(json.dumps(shortlist, separators=(",", ":")))
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv", out / "shortlist.json"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
