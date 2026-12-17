"""Classify source-bound candidates without seeing a prompt or any annotations."""

import gzip
import json
import os
import re
import subprocess
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from chain_ingest import EMPTY, key, run, topic
from clauses import NOTES, csv_rows
from reader import digest, load

GENERIC = EMPTY | {
    "any",
    "each",
    "many",
    "several",
    "all",
    "other",
    "another",
    "someone",
    "everyone",
    "who",
    "where",
    "what",
    "which",
    "some",
    "more",
    "less",
    "few",
    "way",
    "lot",
    "thing",
    "things",
    "here",
    "there",
    "time",
    "today",
    "yesterday",
    "tomorrow",
    "day",
    "days",
    "week",
    "weeks",
    "month",
    "months",
    "year",
    "years",
    "something",
    "this",
    "that",
    "both",
}
METRIC = re.compile(
    r"\b(?:coverage|accuracy|precision|recall|rate|score|progress|completion|cost|price|budget|balance|revenue|income|profit|loss|weight|height|distance|length|duration|temperature|speed|size|volume|capacity|usage|performance|efficiency|latency|throughput|growth|increase|decrease|count|total|amount|level|percentage|savings|expenses|uptime)\b",
    re.IGNORECASE,
)
NUMBER = r"[-+−]?\d[\d,]*(?:\.\d+)?"
QUANTITY = re.compile(
    r"(?<![\w.])(?:(?P<money>[$€£])\s*(?P<price>"
    + NUMBER
    + r")|(?P<num>"
    + NUMBER
    + r")\s*(?P<unit>%|°[CF]|(?:percent|kg|g|km|cm|mm|m|mi|lbs?|miles?|pounds?|hours?|days?|minutes?|seconds?|ms|MB|GB|USD|EUR|dollars?)\b))",
    re.IGNORECASE,
)
NUMBER_ANY = re.compile(r"(?<!\w)" + NUMBER)
BLANK = {"lo": 0, "text": ""}


def span(m, group=0):
    return {"lo": m.start(group), "text": m.group(group)}


def subject(r, q, metric):
    for role in ("target", "actor"):
        raw = r[role].strip()
        if (
            not raw
            or not topic(raw)
            or topic(raw) in GENERIC
            or not any(c.isalpha() for c in raw)
        ):
            continue
        match = re.search(r"(?<!\w)" + re.escape(raw) + r"(?!\w)", q)
        if (
            match
            and (not metric or not METRIC.search(raw))
            and not QUANTITY.search(raw)
        ):
            return role, span(match)
    return "", BLANK


def propose(scope, r, q):
    quantities = list(QUANTITY.finditer(q))
    metrics = list(METRIC.finditer(q))
    numeric = bool(quantities or (metrics and NUMBER_ANY.search(q)))
    role, sub = subject(r, q, numeric)
    prop = value = unit = BLANK
    if numeric and len(metrics) == len(quantities) == 1:
        prop = span(metrics[0])
        m = quantities[0]
        money = bool(m["money"])
        value = span(m, "price" if money else "num")
        unit = span(m, "money" if money else "unit")
        # A stated complement overrides a loosely parsed subject.
        scope_phrase = re.search(
            r"\b(?:of|for|on|in)\s+((?:(?!is\b|was\b|at\b|has\b|to\b|reached\b|increased\b|decreased\b|stands\b)[\w'-]+(?:[ \t]+|$)){1,8})",
            q[metrics[0].end() : m.start()],
            re.IGNORECASE,
        )
        if scope_phrase:
            raw = scope_phrase[1].strip()
            if raw and topic(raw) and topic(raw) not in GENERIC:
                role, sub = (
                    "scope",
                    {"lo": metrics[0].end() + scope_phrase.start(1), "text": raw},
                )
    return {
        "scope": scope,
        "source": key(r["src"], r["start"]),
        "quote": q,
        "mode": r["mode"],
        "role": role,
        "subject": sub,
        "action": r["action"],
        "numeric": numeric,
        "quantities": len(quantities),
        "property": prop,
        "value": value,
        "unit": unit,
    }


@contextmanager
def classifier():
    with subprocess.Popen(
        [str(Path(os.environ["LEAN_PATH"]) / "frames")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as child:

        def classify(batch):
            child.stdin.write(json.dumps(batch, ensure_ascii=False) + "\n")
            child.stdin.flush()
            result = json.loads(child.stdout.readline())
            assert len(result) == len(batch)
            return result

        try:
            yield classify
        finally:
            child.stdin.close()
        if child.wait():
            raise RuntimeError("classification failed")


def policy(classify):
    def assign(scope, msgs, records, folder):
        keys = {}
        counts = Counter()
        classes = Counter()
        with gzip.open(folder / "ledger.jsonl.gz", "wt", compresslevel=1) as ledger:
            for i in range(0, len(records), 384):
                batch = [
                    propose(scope, r, msgs[r["src"]][r["start"] : r["stop"]])
                    for r in records[i : i + 384]
                ]
                for p, k in zip(batch, classify(batch), strict=True):
                    pos = p["source"]
                    ledger.write(json.dumps([p, k], ensure_ascii=False) + "\n")
                    if not k:
                        counts[
                            "non_report"
                            if p["mode"] != "report"
                            else "held_numeric"
                            if p["numeric"]
                            else "held_action"
                        ] += 1
                        continue
                    assert (
                        k["scope"] == scope
                        and p["mode"] == "report"
                        and pos not in keys
                    )
                    counts["measurement" if k["measurement"] else "event"] += 1
                    classes[
                        "measure"
                        if k["measurement"]
                        else "other"
                        if k["category"].startswith("verb/")
                        else k["category"]
                    ] += 1
                    keys[pos] = [digest(k), digest([scope, k["subject"]])]
        assert sum(counts.values()) == len(records)
        (folder / "keys.json").write_text(json.dumps(keys))
        (folder / "counts.json").write_text(
            json.dumps({"classes": classes, "counts": counts, "keys_sha": digest(keys)})
        )
        return {k: v[0] for k, v in keys.items()}

    return assign


def experiment(root, work, arm):
    assert arm in ("event", "participant")
    target = work / arm
    (target / "stores").mkdir(parents=True, exist_ok=True)
    if not (target / "chain").exists():
        (target / "chain").symlink_to(work / "chain")

    def participant(scope, msgs, records, folder):
        source = work / "event" / "stores" / scope
        keys = load(source / "keys.json")
        assert digest(keys) == load(source / "counts.json")["keys_sha"]
        return {k: v[1] for k, v in keys.items()}

    with classifier() as classify:
        rows = csv_rows(NOTES / "ledger-query" / "datasets.csv")
        for m in sorted(
            rows, key=lambda r: (int(r["key"].split("-")[1]) > 2, int(r["rows"]))
        ):
            print(
                *run(
                    root, target, m, policy(classify) if arm == "event" else participant
                ),
                flush=True,
            )


if __name__ == "__main__":
    experiment(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
