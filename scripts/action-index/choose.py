"""Keep each accepted path whole. Spend only a bounded substitution allowance."""

import json
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from reading import CAUTION, cost, print_page
from source_inventory import arrangement
from timeline_axes import keywords

METHODS = ("one", "plain", "explicit", "append", "Pair")


def ranked(item, m):
    order = item["flat" if m == "plain" else "joint"]
    result = []
    seen = set()
    for i in order:
        p = item["pairs"][i]
        if m == "one" and p[0] in seen:
            continue
        if m == "explicit" and p[3]:
            continue
        result.append(p)
        seen.add(p[0])
    return result


def allocate(bank, obs, rows, item, m, q, limit=32000):
    selected = ranked(item, m)
    keys = {(k, j): [k, j, lo, hi] for k, j, lo, hi in rows}
    anchors = {(k, a) for k, a, *_ in item["pairs"]}
    assert len(keys) == len(rows) and anchors <= keys.keys()
    size = cost("lines", len(rows)) + sum(hi - lo for k, j, lo, hi in rows)
    assert size <= limit
    counts = Counter(k for k, j in keys)
    full = Counter(k for k, j, lo, hi in rows if hi - lo == len(bank[k][j][2]))
    protected = set(anchors)
    want = keywords(q)
    candidates = []
    for k, j, lo, hi in rows:
        text = bank[k][j][2][lo:hi]
        if (
            counts[k] == 1
            or (k, j) in anchors
            or obs[k][j]
            or bank[k][j][4]
            or CAUTION.search(text)
        ):
            continue
        # Avoid displacing any measurement, qualified statement or query hit.
        if keywords(text) & want:
            continue
        candidates.append((-(hi - lo + 1), k, j, hi - lo == len(bank[k][j][2])))
    candidates.sort()
    budget = 0 if m == "append" else 2048
    freed = removed = 0
    used = []
    for k, a, b, suffix, related in selected:
        assert (k, a) in keys and (k, b) not in keys
        first, second = len(bank[k][a][2]), len(bank[k][b][2])
        _, _, lo, hi = keys[k, a]
        price = size + first - (hi - lo) + second + 1
        drop = []
        credit = 0
        remaining = counts.copy()
        whole = full.copy()
        for neg, source, j, complete in candidates:
            if price - credit <= limit:
                break
            if (
                (source, j) not in keys
                or remaining[source] <= 1
                or (complete and whole[source] <= 1)
                or freed + credit - neg > budget
            ):
                continue
            credit -= neg
            drop.append((source, j))
            remaining[source] -= 1
            whole[source] -= complete
        if price - credit > limit:
            continue
        for key in drop:
            del keys[key]
        keys[k, a] = [k, a, 0, first]
        keys[k, b] = [k, b, 0, second]
        protected.update(((k, a), (k, b)))
        counts, full = remaining, whole
        counts[k] += 1
        full[k] += 1 + int(first != hi - lo)
        size = price - credit
        freed += credit
        removed += len(drop)
        used.append((k, a, b, suffix, related))
    updated = arrangement(list(keys.values()))
    assert protected <= keys.keys() and freed <= budget
    assert len(print_page(bank, updated, "lines", limit)[0]) == size
    for k, j, lo, hi in rows:
        if (k, j) not in keys:
            assert counts[k] > 0 and not obs[k][j] and not bank[k][j][4]
            assert hi - lo < len(bank[k][j][2]) or full[k] > 0
        else:
            assert keys[k, j][2] <= lo < hi <= keys[k, j][3]
    stats = {
        "chars": size,
        "offered": len(selected),
        "used": len(used),
        "displaced": removed,
        "freed": freed,
        "further": len(used) - len({p[0] for p in used}),
        "suffix": sum(p[3] for p in used),
        "related": sum(p[4] for p in used),
    }
    return {"mode": "lines", "rows": updated}, stats, used


def run(s, notes, previous, out):
    verify(notes, previous / "extra", "seal.csv", "source-space/extra")
    verify(notes, out, "winners.csv", "action-index")
    verify(notes, out, "inventory.csv", "measure-paths")
    graphs, _ = checks(notes)
    (out / "pack").mkdir()
    files = []
    usage = []
    for record in csv_rows(out / "winners.csv"):
        path = out / record["file"]
        scope = path.stem
        bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
        obs = load(out / "observations" / path.name)
        baseline = load(previous / "extra/pack" / path.name)
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        result = {}
        for name, item in load(path).items():
            q = blind[int(name.rsplit("-", 1)[1]) - 1]["question"]
            base = baseline[name]
            row = {
                "name": name,
                "offers": len(item["pairs"]),
                "explicit": int(any(not p[3] for p in item["pairs"])),
            }
            pages = {"linked": base["linked"], "source": base["Pair"]}
            for m in METHODS:
                pages[m], stats, _ = allocate(
                    bank, obs, base["Pair"]["rows"], item, m, q
                )
                row.update({m + "_" + k: v for k, v in stats.items()})
            result[name] = pages
            usage.append(row)
        dest = out / "pack" / path.name
        dest.write_text(json.dumps(result, separators=(",", ":")))
        files.append(dest)
        print(scope, flush=True)
    assert len(files) == 100 and len(usage) == 2000
    save(out / "paths.csv", usage)
    save(
        out / "seal.csv",
        [
            {"file": str(path.relative_to(out)), "sha256": sha(path)}
            for path in files + [out / "paths.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
