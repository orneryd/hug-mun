"""Index observational roles and literal values without reading any questions."""

import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path

from clauses import NOTES, csv_rows
from dual_graph import gate
from event_frames import GENERIC, METRIC, QUANTITY
from measure import save, sha
from reader import load

NUMBER = re.compile(r"(?:(?<!\d)[+−-])?\d+(?:,\d{3})*(?:\.\d+)?")
UPDATE = re.compile(
    r"\b(?:now|currently|actually|instead|previously|originally|no longer|updated?|changed?|revised?|replaced?|switched?|corrected?|increased?|decreased?|reduced?|raised?|lowered?|went from|rose|fell|dropped|reached)\b",
    re.IGNORECASE,
)
NEGATIVE = re.compile(
    r"\b(?:no|not|never|failed|unchanged|without|neither|unable)\b|n['’]t\b",
    re.IGNORECASE,
)
MODAL = re.compile(
    r"\b(?:plan|planning|would|could|might|maybe|if|will|want|intend|hope|should)\b|\?",
    re.IGNORECASE,
)
DATE = re.compile(r"\b(?:19|20)\d{2}\b|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")
WORD = r"[^\W\d_][\w-]*"
POSSESSIVE = re.compile(
    rf"\b({WORD}(?:[ \t]+{WORD})?)['’]s[ \t]+({WORD})\b", re.IGNORECASE
)
PART = re.compile(
    rf"\b({WORD})[ \t]+(?:on|of|in|for)[ \t]+(?:the|my|our|your)[ \t]+({WORD})\b(?:[ \t]+({WORD}))?",
    re.IGNORECASE,
)
EXCLUDE = GENERIC | {
    "a",
    "an",
    "the",
    "your",
    "our",
    "his",
    "her",
    "their",
    "and",
    "or",
    "in",
    "of",
    "on",
    "for",
    "new",
    "old",
    "had",
    "has",
    "have",
    "was",
    "is",
    "are",
    "at",
    "just",
    "with",
    "to",
    "from",
    "by",
    "as",
    "did",
    "can",
    "don't",
    "only",
    "about",
}


def participants(text):
    """Keep a provisional pair or abstain on competing parses."""
    pairs = set()
    for m in POSSESSIVE.finditer(text):
        whole = m[1].casefold().split()
        if len(whole) > 1 and whole[0] in EXCLUDE:
            whole = whole[1:]
        pairs.add((" ".join(whole), m[2].casefold()))
    for m in PART.finditer(text):
        whole = m[2].casefold()
        qualifier = (m[3] or "").casefold()
        if (
            qualifier
            and qualifier not in EXCLUDE
            and not METRIC.fullmatch(qualifier)
            and not UPDATE.fullmatch(qualifier)
            and not re.search(r"(?:ed|ing)$", qualifier)
        ):
            whole += " " + qualifier
        pairs.add((whole, m[1].casefold()))
    if len(pairs) != 1:
        return "", "", len(pairs) > 1
    whole, part = next(iter(pairs))
    if whole in EXCLUDE or part in EXCLUDE or whole == part:
        return "", "", True
    # A price is a property of the object, not a component of it.
    return whole, "" if METRIC.fullmatch(part) else part, False


def features(text, obs):
    whole, part, conflict = participants(text)
    metrics = [m[0].casefold() for m in METRIC.finditer(text)]
    units = []
    for m in QUANTITY.finditer(text):
        units.append((m["unit"] or m["money"]).casefold())
    hints = [
        term.casefold()
        for term in (obs["actor"], obs["target"])
        if term
        and term.casefold() not in EXCLUDE
        and term.casefold() in text.casefold().split()
    ]
    return {
        "participant": whole,
        "part": part,
        "conflict": conflict,
        "hints": hints,
        "metrics": metrics,
        "units": units,
        "dates": DATE.findall(text),
        "update": [m[0].casefold() for m in UPDATE.finditer(text)],
        "negative": bool(NEGATIVE.search(text)) or obs["occurrence"] == "denied",
        "reported": obs["intent"] == "report" and not MODAL.search(text),
        "values": [[m.start(), m.end(), m[0]] for m in NUMBER.finditer(text)],
    }


def request(scope, key, text, row, value):
    start, end, raw = value
    return {
        "scope": scope,
        "event": key,
        "size": len(text),
        "start": start,
        "stop": end,
        "exact": text[start:end] == raw,
        "metric": next(iter(row["metrics"]), ""),
        "participant": row["participant"],
        "part": row["part"],
        "explicitPart": bool(row["part"]),
        "unique": len(row["values"]) == len(row["metrics"]) == 1
        and not row["conflict"]
        and not row["dates"],
        "reported": row["reported"],
        "negative": row["negative"],
    }


def bind(scope, records, texts, apply):
    pending = []
    refs = []

    def flush():
        if not pending:
            return
        for (k, val), (valid, (distinct, candidate)) in zip(
            refs, apply(pending), strict=True
        ):
            if not valid or distinct != bool(records[k]["part"]):
                raise ValueError("invalid source or component")
            val.append(candidate)
        refs.clear()
        pending.clear()

    for key, row in records.items():
        for value in row["values"]:
            pending.append(request(scope, key, texts[key], row, value))
            refs.append((key, value))
            if len(refs) == 512:
                flush()
    flush()


def ingest(prev, root, lab, out):
    seals = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    inventory = []
    with gate("property") as apply:
        for r in csv_rows(NOTES / "shared-events" / "stores.csv"):
            scope = r["scope"]
            path = prev / "stores" / (scope + ".json.gz")
            src = root / "inputs" / (scope + ".json")
            assert (
                sha(path) == r["records_sha"]
                and sha(src) == seals.pop(scope)["input_sha"]
            )
            msgs = dict(load(src))
            with gzip.open(path, "rt") as stream:
                observations = json.load(stream)
            records = {}
            texts = {}
            for k, obs in observations.items():
                assert obs["scope"] == scope and obs["source"] == k
                text = msgs[obs["recorded"]][obs["offset"] : obs["stop"]]
                if (
                    not obs["numeric"]
                    and not POSSESSIVE.search(text)
                    and not PART.search(text)
                ):
                    continue
                row = features(text, obs)
                if row["values"] or row["participant"] or row["conflict"]:
                    records[k] = row
                    texts[k] = text
            bind(scope, records, texts, apply)
            counts = Counter(
                name
                for a in records.values()
                for name in (
                    "participant",
                    "part",
                    "conflict",
                    "metrics",
                    "units",
                    "dates",
                    "negative",
                    "reported",
                    "update",
                    "values",
                )
                if a[name]
            )
            target = lab / "stores" / (scope + ".json.gz")
            target.write_bytes(
                gzip.compress(
                    json.dumps(records, separators=(",", ":")).encode(),
                    compresslevel=2,
                    mtime=0,
                )
            )
            inventory.append(
                {
                    "scope": scope,
                    "clauses": len(observations),
                    "indexed": len(records),
                    **{
                        k: counts[k]
                        for k in (
                            "participant",
                            "part",
                            "conflict",
                            "metrics",
                            "units",
                            "dates",
                            "negative",
                            "reported",
                            "update",
                            "values",
                        )
                    },
                    "literals": sum(len(x["values"]) for x in records.values()),
                    "candidates": sum(
                        v[3] for x in records.values() for v in x["values"]
                    ),
                    "index_sha": sha(target),
                }
            )
            print(scope, flush=True)
    assert len(inventory) == 100 and not seals
    save(out / "stores.csv", inventory)


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
