"""Audit saved model answers only. No model calls, reference-assisted reads or judge."""

import ast
import csv
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses

WORDS = [
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
]
NUMBER = {word: str(i + 1) for i, word in enumerate(WORDS)}
DURATION = re.compile(
    r"(?<![.\w])("
    + "|".join(WORDS)
    + r"|\d+(?:\.\d+)?)\s*[- ]?\s*(minute|hour|day|week|month|year)s?\b"
)
ID = re.compile(r"\b[ua]\d+\b")


def durations(text):
    return {
        (NUMBER.get(n, n), unit)
        for n, unit in DURATION.findall(text.lower().replace("*", ""))
    }


def read(path):
    return json.loads(path.read_bytes())


def score(out, scope, i, p, docs, want, q, b, arm, stats, failed):
    key = f"{scope}-{i:02}"
    whole = {r["id"] for r in p["sources"] if r["span"] == [0, r["length"]]}
    visible = {r["id"] for r in p["sources"]}
    if arm in ("history", "qwen"):
        visible = whole = set(docs)
    if arm == "qwen":
        path = out / f"long-{i:02}.json"
        turns = [read(path if path.exists() else out / f"plain-{i:02}.json")]
    else:
        if arm != "optional":
            key = arm + "-" + key
        turns = read(out / "luna" / (key + ".json"))
    c = stats[arm]
    c["questions"] += 1
    c["followups"] += len(turns) - 1
    c["requested"] += len(turns) > 1
    for turn in turns[:-1]:
        opened = set(turn["opened"])
        assert opened <= docs.keys()
        c["idReads"] += turn["text"].split(maxsplit=1)[-1].strip("[] ") in visible
        c["newWhole"] += len(opened - whole)
        visible.update(opened)
        whole.update(opened)
    txt = turns[-1]["text"].strip()
    invalid = not txt or key in failed or bool(re.match(r"^READ\b", txt, re.IGNORECASE))
    c["failed"] += int(invalid)
    c["literalREAD"] += int("READ" in txt)
    if invalid:
        txt = ""
    ids = set(ID.findall(txt))
    c["citing"] += bool(ids)
    c["unseen"] += len(ids - visible)
    c["unseenAnswers"] += bool(ids - visible)
    c["invalidIDs"] += len(ids - docs.keys())
    if "temporal_type" in q:
        for label, case in [("original", q), ("corrected", b)]:
            gold = durations(case.get("answer", ""))
            if len(gold) != 1:
                continue
            values = durations(txt)
            c[label + "Eligible"] += 1
            c[label + "Found"] += gold <= values
            c[label + "Only"] += gold == values
            c[label + "Competing"] += len(values) > 1
    if not want:
        return
    c["mapped"] += 1
    c["failedMapped"] += invalid
    c["requiredIDs"] += len(want)
    c["fullIDs"] += len(whole & want)
    c["allFull"] += want <= whole
    c["anySpanAll"] += want <= visible
    c["citedIDs"] += len(ids & visible & want)
    c["allCited"] += want <= ids & visible
    c["exact"] += want == ids and want <= visible
    c["citedWhenFull"] += want <= whole & ids
    c["rows"] += len(visible)
    c["wholeRows"] += len(whole)
    return (
        not invalid,
        len(turns) > 1,
        want <= whole,
        want <= ids & visible,
        bool(want <= visible),
    )


def main(s, out, dest):
    conn = sqlite3.connect((out / "luna/meter.sqlite").as_uri() + "?mode=ro", uri=True)
    failed = {
        re.sub(r"-\d-answer$", "", k)
        for (k,) in conn.execute("select name from calls where status='incomplete'")
    }
    ledger = {
        k: [n, round(v / 1e6, 6)]
        for k, n, v in conn.execute(
            "select status,count(*),sum(cost) from calls group by status"
        )
    }
    assert "open" not in ledger
    stats = defaultdict(Counter)
    pilot = defaultdict(Counter)
    delta = defaultdict(list)
    compliance = Counter()
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        corrected = read(s / "event-spans-v1/corrected" / scope / "rubrics.json")
        cases = [
            (q, b)
            for k, group in ast.literal_eval(meta).items()
            for q, b in zip(group, corrected[k], strict=True)
        ]
        packets = (
            (out / "chunks-responses" / (scope + ".jsonl")).read_text().splitlines()
        )
        per = defaultdict(Counter)
        for i, ((q, b), line) in enumerate(zip(cases, packets, strict=True)):
            p = json.loads(line)
            assert p["question"] == q["question"] == b["question"]
            raw = q.get("source_chat_ids")
            assert raw == b.get("source_chat_ids")
            state, _ = sources(raw, ix)
            want = (
                {ix[k][0] for k in flatten(raw)}
                if state in ("valid", "nonuser")
                else set()
            )
            results = {}
            for arm in (
                ("optional", "required", "history", "qwen")
                if scope == "100K-15"
                else ("optional", "required")
            ):
                results[arm] = score(
                    out, scope, i, p, docs, want, q, b, arm, per, failed
                )
            if (
                want
                and all(results[k][0] for k in ("optional", "required"))
                and results["required"][1]
            ):
                old, new = results["optional"], results["required"]
                compliance.update(
                    pairs=1,
                    originalWhole=old[2],
                    withReadWhole=new[2],
                    originalCited=old[3],
                    withReadCited=new[3],
                    gainedCitations=new[3] and not old[3],
                    lostCitations=old[3] and not new[3],
                    lostDespiteFull=old[3] and not new[3] and old[2],
                    recoveredFullCited=new[2] and not old[2] and new[3],
                )
        if scope == "100K-15":
            pilot = per
        for arm in ("optional", "required"):
            stats[arm].update(per[arm])
        for metric in (
            "allFull",
            "allCited",
            "citedIDs",
            "originalOnly",
            "correctedOnly",
        ):
            delta[metric].append(per["required"][metric] - per["optional"][metric])
    assert (
        stats["optional"]["questions"],
        stats["optional"]["mapped"],
        stats["optional"]["requiredIDs"],
        stats["optional"]["allFull"],
    ) == (2000, 1733, 9894, 614)
    rng = np.random.default_rng(20261222)
    ci = {
        k: [
            sum(v),
            *np.percentile(rng.choice(v, (10000, len(v))).sum(1), [2.5, 97.5]).tolist(),
        ]
        for k, v in delta.items()
    }
    with (dest.parent / "temporal-agreement/routes-key.csv").open() as f:
        labels = {r["id"]: r["pattern"] for r in csv.DictReader(f)}
    views = list((out / "luna").glob("fiction-*.json"))
    assert len(views) == 54
    hits = sum(
        read(path)["text"].strip() == labels[path.stem.split("-")[-1]] for path in views
    )
    result = {
        "compliantMapped": compliance,
        "ledger": ledger,
        "fictionExact": hits,
        "pilot": pilot,
        "suite": stats,
        "pairedDeltaAnd95": ci,
    }
    (dest / "luna.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
