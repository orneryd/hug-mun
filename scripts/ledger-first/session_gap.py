"""Second search for discussions absent from an initial evidence packet."""

import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
from agreement_cypher import write_batches
from clauses import csv_rows
from client import DB
from guided_events import PRIOR
from identity_slots_dates import verify
from measure import save, sha
from prewrite import encode, fill, retained, route
from reader import load
from repeated_pack import trial
from source_inventory import adjacent, arrangement, fuse, lexical, order, vocab
from span_read import get_graph, inputs
from timeline_axes import keywords
from window_pack import matrix

STUDY = "temporal-session-gap"
ARMS = ("opening", "dates", "missing", "combined", "both_pages")
DATE = r"(?:\d{4}-\d{2}-\d{2}|[a-z]{3,9}\s+\d{1,2},?\s+\d{4})"
RANGE = re.compile(
    rf"\b(?:from|between)\s+({DATE})\s+(?:to|through|and)\s+({DATE})\b", re.IGNORECASE
)
READ = """MATCH (s:ReportBlock)-[:CONTAINS_OPENING]->(h:Opening)
WHERE s.lo<=h.seq AND h.seq<s.hi AND h.seq<=$cut
RETURN s.lo,s.hi,s.day,h.seq"""


def day(value):
    for fmt in ("%Y-%m-%d", "%B-%d-%Y", "%b-%d-%Y"):
        try:
            return (
                datetime.strptime(
                    re.sub(r"\s+", "-", value.strip().replace(",", "")), fmt
                )
                .date()
                .toordinal()
            )
        except ValueError:
            pass
    return 0


def period(q):
    found = RANGE.findall(q)
    if len(found) != 1 or len(re.findall(DATE, q, re.IGNORECASE)) != 2:
        return None
    lo, hi = map(day, found[0])
    return (lo, hi) if 0 < lo <= hi else None


def graph(exe, log, docs, windows):
    starts = [
        (i, day(anchor)) for i, (_, anchor, _, _) in enumerate(docs.values()) if anchor
    ]
    if not starts or starts[0][0] != 0:
        starts.insert(0, (0, 0))
    keys = list(docs)
    assert keys == [f"u{t}" for t, _, _ in windows]
    stop = windows[-1][0] + 1
    heads = set()
    sections = []
    links = []
    expected = []
    membership = {}
    for pos, (i, d) in enumerate(starts):
        j = starts[pos + 1][0] if pos + 1 < len(starts) else len(keys)
        lo = windows[i][0]
        hi = windows[j][0] if j < len(keys) else stop
        sections.append({"lo": lo, "hi": hi, "day": d})
        for t, a, _ in windows[i:j]:
            # Never allow a conversation opening from a different dated block.
            head = max(a, lo)
            membership[f"u{t}"] = f"u{head}"
            if head not in heads:
                heads.add(head)
                links.append({"lo": lo, "seq": head})
                expected.append([lo, hi, d, head])
    with DB(exe, log) as db:
        db.run(
            "CREATE CONSTRAINT block_id FOR (s:ReportBlock) REQUIRE s.lo IS NODE KEY"
        )
        db.run(
            "CREATE CONSTRAINT block_clock FOR (s:ReportBlock) REQUIRE temporal.epoch(s.lo,s.hi) GROUP BY s.scope"
        )
        write_batches(
            db,
            "UNWIND $batch AS x CREATE (:ReportBlock {lo:x.lo,hi:x.hi,day:x.day,scope:1})",
            sections,
        )
        write_batches(
            db,
            """UNWIND $batch AS x MATCH (s:ReportBlock {lo:x.lo})
            CREATE (s)-[:CONTAINS_OPENING]->(:Opening {seq:x.seq})""",
            links,
        )
        assert not db.run(READ, {"cut": 0})
        rows = sorted(db.run(READ, {"cut": stop - 1}))
        assert rows == expected
    stamps = {f"u{h}": (lo, dt) for lo, _, dt, h in rows}
    return membership, stamps


def prioritize(keys, heads, stamps, interval):
    if not interval:
        return keys
    a, b = interval

    def tier(k):
        d = stamps[heads[k]][1]
        return 0 if a <= d <= b else 1 if not d else 2

    return sorted(keys, key=tier)


def missing(keys, first, heads, stamps, interval):
    present = set(first)
    seen = Counter(stamps[heads[k]][0] for k in present)
    offers = []
    depth = Counter()
    for h in dict.fromkeys(heads[k] for k in keys):
        if h in present:
            continue
        block = stamps[h][0]
        offers.append((depth[block], seen[block], h))
        depth[block] += 1
    # Stable ties preserve the best-ranked member of each discussion.
    candidates = [h for _, _, h in sorted(offers, key=lambda row: row[:2])]
    candidates = prioritize(candidates, heads, stamps, interval)
    return list(dict.fromkeys(candidates + route(first, heads) + keys))[:192]


def build(s, notes, base, prior, out, *, refine=None):
    verify(notes, prior, "seal.csv", PRIOR)
    folder = out / "pack"
    folder.mkdir()
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    paths = []
    logs = []
    with (prior / "windows.jsonl").open() as trace:
        for scope, docs, blind, sims in inputs(s, notes):
            bank = get_graph(base, scope, docs, hashes[scope])
            keys = list(bank)
            cut, windows = json.loads(next(trace))
            assert windows[-1][0] == cut
            original = {f"u{t}": f"u{a}" for t, a, _ in windows}
            heads, stamps = graph(
                out / "native/probe", out / "graph.log", docs, windows
            )
            with np.load(matrix(s, scope)) as data:
                v = data["a"][:-20]
                edges = np.einsum("ij,ij->i", v[:-1], v[1:])
            words, idf = vocab(bank)
            old = load(prior / "pack" / (scope + ".json"))
            cases = {}
            for i, (item, sim) in enumerate(zip(blind, sims, strict=True), 1):
                name = f"{scope}-{i}"
                q = item["question"]
                interval = period(q)
                scores = adjacent(
                    fuse(np.round(sim, 6), lexical(q, words.values(), idf)), edges
                )
                rank = order(keys, item["ranks"], scores)
                full = list(
                    dict.fromkeys(
                        rank
                        + [
                            keys[j]
                            for j in sorted(range(len(keys)), key=lambda j: -scores[j])
                        ]
                    )
                )
                timed = prioritize(full, heads, stamps, interval)
                first = old[name]["chain"]
                assert {x[0] for x in first} == set(rank)
                changed = timed[:192] != rank
                revised = (
                    arrangement(trial(bank, timed[:192], [q], ("value",))["value"][0])
                    if changed
                    else first
                )
                plain = route(rank, original)
                gaps = missing(full, rank, heads, stamps, None)
                options = {}
                for arm in ARMS:
                    start = revised if arm == "both_pages" else first
                    if arm == "opening":
                        pool = plain
                    elif arm == "dates":
                        pool = route(timed[:192], heads) if interval else plain
                    elif arm == "missing" or not interval:
                        pool = gaps
                    else:
                        pool = missing(
                            timed,
                            timed[:192] if arm == "both_pages" else rank,
                            heads,
                            stamps,
                            interval,
                        )
                    if not interval and arm in ("dates", "combined", "both_pages"):
                        rows = options["opening" if arm == "dates" else "missing"]
                    else:
                        cost = len(encode(bank, start)[0])
                        rows, paid = fill(bank, start, pool, keywords(q), idf)
                        assert retained(start, rows) and cost <= 16000 and paid <= 16000
                        assert len(encode(bank, rows)[0]) == cost + paid
                    if arm == "opening":
                        assert rows == old[name][arm]
                    options[arm] = rows
                if refine is not None:
                    # The last arm is the date-aware search on both pages.
                    assert arm == "both_pages" and start is revised
                    options = refine(
                        name,
                        bank,
                        start,
                        timed[:192],
                        pool,
                        words,
                        heads,
                        keywords(q),
                        idf,
                        options,
                    )
                cases[name] = options
                logs.append(
                    {
                        "name": name,
                        "range": int(bool(interval)),
                        "reordered": int(changed),
                        "openings": len(stamps),
                        "blocks": len({a for a, _ in stamps.values()}),
                        "new": len(set(gaps) - set(rank)),
                    }
                )
            path = folder / (scope + ".json")
            path.write_text(json.dumps(cases, separators=(",", ":")))
            paths.append(path)
            print(scope, flush=True)
        assert next(trace, None) is None and len(paths) == 100 and len(logs) == 2000
    save(out / "routing.csv", logs)
    paths.append(out / "routing.csv")
    save(
        out / "seal.csv",
        [{"file": str(p.relative_to(out)), "sha256": sha(p)} for p in paths],
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
