"""Score held-out response text; separately validate the native reference tuples."""

import re, json, sys, statistics
from pathlib import Path

names = ["jasper ferry", "willow pier"]
states = [
    "under inspection",
    "in service",
    "awaiting parts",
    "closed",
    "on standby",
    "out of service",
    "under repair",
    "ready",
]
state = re.compile(r"\b(?:" + "|".join(states) + r")\b")
ref = re.compile(r'\[\s*"?([rR]\d+)"?\s*\]')
label = re.compile(r"\b(?:jasper ferry|willow pier)\b")
iso = re.compile(r"\d{4}-\d{2}-\d{2}")


def expected(seed, i, v):
    return states[
        (seed * 3 + i + 4 * (v == 1)) % 8
    ], f"R{(seed * 43 + i * 137 + v * 23 + 89) % 1000:03d}"


def check(panel, r):
    n = r["id"]
    req = panel[n]["targets"]
    idx = [2 * int(t[0] == "B") + int(t[1] == "-" or t[1] >= "2024-06-01") for t in req]
    assert idx == r["order"] and len(set(idx)) == len(idx)
    plan = (
        [{idx[0]: 1}, {idx[1]: 1}, {idx[0]: 1, idx[1]: 1}, {idx[0]: 2}][n % 4]
        if r["live"]
        else {}
    )
    writes = {int(k): v for k, v in r["writes"].items()}
    assert writes == (plan if r["steps"] >= 7 else {})
    lines = [x.strip().lower() for x in r["text"].splitlines() if x.strip()]
    native = "data" in r
    facts = r.get("data", {}).get("rows") or []
    if native and facts:
        assert len(facts) == len(idx)
    hits = dates = stale = verified = retry = badretry = 0
    for j, i in enumerate(idx):
        v = plan.get(i, 0)
        name = names[i // 2]
        day = req[j][1] if req[j][1] != "-" else r["today"]
        val, key = expected(n, i, v)
        line = lines[j] if j < len(lines) else ""
        keys = [k.upper() for k in ref.findall(line)]
        ok = (
            label.findall(line) == [name]
            and state.findall(line) == [val]
            and keys == [key]
        )
        hits += ok
        dates += ok and (
            iso.findall(line) == [day] or req[j][1] == "-" and not iso.search(line)
        )
        if i in writes:
            prior = expected(n, i, 0)[1]
            stale += prior.lower() in r["text"].lower()
        if facts:
            item = facts[j]
            cited = dict(
                database="nornic",
                day=day,
                entity=["craft", "landing"][i // 2],
                claim=["A0", "A1", "B0", "B1"][i],
                source=key,
            )
            verified += (
                ok
                and item["citation"] == cited
                and item["name"] == name
                and item["value"] == val
            )
            retry += item["attempts"] - 1
            badretry += item["attempts"] != 1 + int(
                i in writes and not r["arm"].endswith("-once")
            )
    exact = hits == len(idx) == len(lines) and writes == plan
    return dict(
        exact=exact,
        hit=hits,
        total=len(idx),
        dated=dates,
        written=len(writes),
        changed=bool(writes),
        stale=stale,
        verified=verified,
        retries=retry,
        badretry=badretry,
        abstained=native and not facts,
    )


def main(file):
    questions = [
        json.loads(l)
        for l in Path(__file__).with_name("panel.jsonl").read_text().splitlines()
    ]
    records = [json.loads(l) for l in Path(file).read_text().splitlines()]
    assert len(questions) == 24 and len(set(r["Text"] for r in questions)) == 24
    assert len(records) == 288
    for arm in ("2", "8", "2-once", "8-once", "qwen", "qwen-filter"):
        for live in (False, True):
            batch = [r for r in records if r["live"] == live and r["arm"] == arm]
            assert sorted(r["id"] for r in batch) == list(range(24))
            results = [check(questions, r) for r in batch]
            print(
                arm,
                live,
                {k: sum(r[k] for r in results) for k in results[0]},
                "median ms",
                round(statistics.median(r["ns"] for r in batch) / 1e6, 2),
                "misses",
                [r["id"] for r, m in zip(batch, results) if not m["exact"]],
            )


if __name__ == "__main__":
    main(sys.argv[1])
