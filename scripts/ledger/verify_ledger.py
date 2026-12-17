"""Validate graph reads against ingested text before looking up benchmark labels."""

import json
import sys
from pathlib import Path


def load(path):
    return json.loads(path.read_text())


def validate(src, result, messages):
    events = src["events"]
    assert len(result["all"]) == len(events)
    expected = []
    tracks = {}
    per = {}
    kinds = ["report", "problem", "plan", "done", "question"]
    for i, (e, row) in enumerate(zip(events, result["all"], strict=True), 1):
        assert i == e["starts"] and row == [
            e[k] for k in ("starts", "source", "topic", "kind", "detail", "ends", "pos", "lo", "hi")
        ]
        msg = messages[e["pos"]]
        assert (
            msg["id"] == row[1]
            and msg["scope"] == src["scope"]
            and msg["text"][row[7] : row[8]] == row[4]
        )
        if row[2] in tracks:
            assert tracks[row[2]] == i
        tracks[row[2]] = row[5]
        per[row[6]] = [row[2] - 1, kinds.index(row[3])]
        expected.append(row[:6])
    assert all(v is None for v in tracks.values()) and list(per) == list(range(len(messages)))
    assert len(tracks) == len(src["topics"])
    assert len(result["answers"]) == len(result["rrf"]) == len(src["questions"]) == 2
    results = []
    for q, lex, rrf in zip(src["questions"], result["answers"], result["rrf"], strict=True):
        scores = {t["topic"]: len(set(q["terms"]) & set(t["words"])) for t in src["topics"]}
        chosen = sorted((t for t, n in scores.items() if n), key=lambda t: (-scores[t], t))[:8]
        assert lex == [r for r in expected if r[2] in chosen], ("lex", src["scope"], len(lex), chosen)
        ids = {r[2] for r in rrf}
        assert len(ids) == min(len(tracks), 8), ("rrf", src["scope"], len(ids))
        assert [r[:6] for r in rrf] == [r for r in expected if r[2] in ids]
        metrics = {}
        for r in rrf:
            assert r[7] == "rrf_hybrid" and r[10] is False
            assert metrics.setdefault(r[2], r[6:]) == r[6:]
        results.append(
            {
                "lex": [k - 1 for k in chosen],
                "rrf": [[k - 1, v[0], v[2], v[3]] for k, v in sorted(metrics.items())],
            }
        )
    return {
        "events": len(events),
        "topics": len(tracks),
        "messages": list(per.values()),
        "queries": results,
    }


def main(base, split):
    source = base.parent / "embeddings" / split / "rows.jsonl"
    all_messages = [json.loads(s) for s in source.read_text().splitlines()][:-70]
    cases = []
    for file in sorted((base / split).glob("*.json")):
        if not Path(str(file) + ".result").exists():
            continue
        src = load(file)
        msgs = [r for r in all_messages if r["scope"] == src["scope"]]
        case = validate(src, load(Path(str(file) + ".result")), msgs)
        case["scope"] = src["scope"]
        cases.append(case)
    print(split, len(cases), sum(c["events"] for c in cases), flush=True)
    if len(cases) == 35:
        assert sum(len(c["messages"]) for c in cases) == len(all_messages)
        dest = Path(__file__).resolve().parents[2] / "notes/ai-generated/ledger" / (split + ".json")
        dest.write_text(json.dumps(cases, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    for split in ("500K", "1M"):
        main(Path(sys.argv[1]).resolve(), split)
