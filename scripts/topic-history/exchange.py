"""Exploratory exchange of code for visible prose, keeping prior reports."""

import json
import math
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from protect import reserve_shortest, trim
from reader import load
from reading import CAUTION
from repeat import unpack
from timeline_axes import keywords

from build import ARMS, CONTROLS, GENERIC
from threads import History


def swap(bank, h, obs, q, before, page):
    original = {tuple(r[:2]): r for r in before["rows"]}
    pool = original.copy()
    for k, j, l, r in page["rows"]:
        if h.roles[k][j] != "code":
            pool.setdefault((k, j), [k, j, l, r])
    text = {a: bank[k][j][2][l:r] for a, (k, j, l, r) in pool.items()}
    focus = keywords(q) - GENERIC
    tokens = {a: keywords(t) for a, t in text.items()}
    fixed = {
        (k, j)
        for k, j in original
        if h.roles[k][j] != "code"
        or obs[k][j]
        or CAUTION.search(text[k, j])
        or tokens[k, j] & focus
    }
    required = {a[0] for a in original}

    def priority(a):
        _, j = a
        return (
            a not in original,
            (len(tokens[a] & focus) + 1 / (j + 1)) / math.sqrt(12 + len(text[a])),
            a,
        )

    result = trim(pool, text, sorted(pool, key=priority), fixed, required, 32000)
    retry = int(result is None)
    if retry:
        seed = reserve_shortest({a: text[a] for a in original}, fixed, required)
        result = trim(pool, text, sorted(pool, key=priority), seed, required, 32000)
    assert result
    candidate, size = result
    assert unpack(bank, candidate)[0] == size
    retained = {tuple(r[:2]) for r in candidate["rows"]}
    assert fixed <= retained and required <= {a[0] for a in retained}
    if retained <= original.keys():
        return before, 0, 0, retry
    return (
        candidate,
        len(original.keys() - retained),
        len(retained - original.keys()),
        retry,
    )


def run(s, notes, base, out):
    verify(notes, base, "seal.csv", "topic-history")
    graphs, _ = checks(notes)
    routing = {r["name"]: int(r["routed"]) for r in csv_rows(base / "paths.csv")}
    out.mkdir()
    for f in ("inventory.csv", "observations"):
        (out / f).symlink_to(base / f)
    (out / "pack").mkdir()
    paths = []
    files = []
    for file in sorted((base / "pack").glob("*.json")):
        bank = bank_for(s / "event-spans-v1", file.stem, graphs[file.stem])
        obs = load(out / "observations" / file.name)
        texts = load(s / "beam-m3-2026-12-17/data" / file.stem / "blind.json")
        h = History()
        for k, v in bank.items():
            h.ingest(k, v)
        pages = {}
        for name, rec in load(file).items():
            q = texts[int(name.rsplit("-", 1)[1]) - 1]["question"]
            pages[name] = {k: rec[k] for k in CONTROLS}
            row = {"name": name}
            for m in ARMS:
                old = rec["prior"]
                next_page, removed, added, retry = (
                    swap(bank, h, obs, q, old, rec[m])
                    if routing[name]
                    else (old, 0, 0, 0)
                )
                pages[name][m] = next_page
                row.update(
                    {
                        m + "_chars": unpack(bank, next_page)[0],
                        m + "_retry": retry,
                        m + "_added": added,
                        m + "_removed": removed,
                    }
                )
            paths.append(row)
        p = out / "pack" / file.name
        p.write_text(json.dumps(pages, separators=(",", ":")))
        files.append(p)
    save(out / "paths.csv", paths)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
