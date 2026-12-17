import json
import sys
from collections import Counter
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


base = Path(sys.argv[1])
out = Path(sys.argv[2])
kinds = ["report", "problem", "plan", "done", "question", "progress"]
counts = Counter()
links = []
for s in ("500K", "1M"):
    cases = []
    for i in range(35):
        f = base / s / f"{i:02}.json"
        source = read(f)
        result = read(f.with_suffix(".json.control"))
        assert result["denials"] == 4 and len(result["rrf"]) == 2
        rows = result["all"]
        seen = {}
        keys = {}
        condensed = []
        arcs = []
        for p, (row, t) in enumerate(zip(rows, source["turns"], strict=True)):
            pos, key, topic, kind, start, end, prior, lo, hi, detail = row
            assert (
                p == pos == t["pos"] == start - 1
                and topic == t["topic"]
                and key == t["key"]
                and key not in keys
            )
            assert t["text"][lo:hi] == detail and detail and 0 <= lo < hi <= len(t["text"])
            track = (topic, kind)
            prev = seen.get(track)
            assert prior == (rows[prev][1] if prev is not None else None)
            if prev is not None:
                assert rows[prev][5] == start and keys[prior] == prev
                arcs.append([p, prev])
            keys[key] = p
            seen[track] = p
            counts[kind] += 1
            condensed.append([kinds.index(kind), prev, min(140, hi - lo) + 2])
        assert all(rows[p][5] is None for p in seen.values())
        assert arcs == result["arcs"] == result["reverse"]
        links.append({"size": len(rows), "pairs": arcs})
        queries = []
        for q in result["rrf"]:
            assert len(q) == len({r[0] for r in q}) == min(len(rows), 160), (s, i, len(q))
            for p, prior, lo, hi, kind, score, method, vr, br, fb in q:
                assert method == "rrf_hybrid" and fb is False and score > 0
                assert [prior, lo, hi, kind] == [rows[p][j] for j in [6, 7, 8, 3]]
            assert q == sorted(q, key=lambda r: (-r[5], r[0]))
            queries.append([r[0] for r in q])
        cases.append({"scope": source["scope"], "events": condensed, "queries": queries})
    (out / (s + ".json")).write_text(json.dumps(cases, separators=(",", ":")) + "\n")
print(counts, sum(r["size"] for r in links), sum(len(r["pairs"]) for r in links))
(base / "native/links.json").write_text(json.dumps(links))
