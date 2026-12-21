"""Index earlier user statements before asking retrieval questions."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from discover import graph
from measure import save, sha
from packet import bank_for, checks

from lineage import parse, probe, signals


def ingest(bank, execute, parser=parse):
    posting = defaultdict(list)
    records = []
    counts = Counter()
    for k, rows in bank.items():
        pending = []
        code = False
        for j, (_, _, text, *_) in enumerate(rows):
            fence = text.count(chr(96) * 3)
            excluded = code or bool(fence)
            code = code ^ bool(fence % 2)
            role = parser(text)
            counts["code" if excluded else role.role] += 1
            if excluded or len(text) > 480:
                continue
            terms = signals(text)[0]
            if len(terms) < 3:
                continue
            if role.role in {
                "summary",
                "quote",
                "mixed",
                "relay",
                "change",
                "firsthand",
            }:
                q = signals(role.focus)[0]
                if not q:
                    continue
                shared = Counter(addr for word in sorted(q) for addr in posting[word])
                ranked = sorted(
                    ((n, a) for a, n in shared.items() if n >= 2), reverse=True
                )
                # Cap the graph width. Never allow a cap to make a tie look unique.
                addrs = [a for _, a in ranked[:18]]
                prior = {
                    f"p{i}": (int(u[1:]), bank[u][h][2])
                    for i, (u, h) in enumerate(addrs)
                }
                pred = probe(execute, prior, text, int(k[1:]), parser)
                obj = {
                    "source": [k, j],
                    "role": role.role,
                    "own": role.own,
                    "eligible": len(ranked),
                    "paths": pred["paths"],
                }
                for method in (
                    "word",
                    "flat",
                    "guided",
                    "guarded",
                    "flatChecked",
                    "check",
                ):
                    name = pred[method]
                    if (
                        method in ("check", "guarded", "flatChecked")
                        and len(ranked) > 18
                    ):
                        name = None
                    obj[method] = addrs[int(name[1:])] if name else None
                records.append(obj)
            pending.append(((k, j), terms))
        for a, terms in pending:
            for word in sorted(terms):
                posting[word].append(a)
    return {"roles": dict(sorted(counts.items())), "records": records}


def run(s, notes, prior, out, parser=parse):
    graphs, _ = checks(notes)
    root = out / "index"
    root.mkdir()
    (root / "probe").symlink_to(prior / "base/graph/probe")
    hashes = []
    with graph(root) as execute:
        for rec in csv_rows(notes / "find-prior/seal.csv"):
            scope = rec["scope"]
            bank = bank_for(s / "event-spans-v1", scope, graphs[scope])
            result = ingest(bank, execute, parser)
            path = root / (scope + ".json")
            path.write_text(json.dumps(result, separators=(",", ":")))
            hashes.append({"file": str(path.relative_to(out)), "sha256": sha(path)})
            print(scope, flush=True)
    assert len(hashes) == 100
    save(out / "index-seal.csv", hashes)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
