"""Offline scoring and graph input. No access to external services."""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[2] / "notes/ai-generated/luna-ingestion"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "event-links"))
import ingest


def load(name):
    return json.loads((HERE / name).read_text())


def label(item, state, correction):
    return item + ":" + state + (":correction" if correction else "")


def rules(text):
    output = []
    for fragment in re.split(r"(?<=[.?!])\s+| and ", text.lower()):
        match = ingest.ASSERTION.fullmatch(fragment)
        if match:
            correction, item, state = match.groups()
            output.append(label(item, state, correction))
    return output


def validated(text, proposal):
    supported = []
    for fact in proposal:
        item, state, correction, quote = (fact[k] for k in ("item", "state", "correction", "quote"))
        if item not in ("bike", "lamp") or state not in ingest.TRACK or type(correction) is not bool:
            raise ValueError("invalid fields")
        if not quote or quote not in text or not re.search(r"\b" + item + r"\b", quote, re.IGNORECASE):
            continue
        if correction != text.lower().startswith("correction:"):
            continue
        supported.append(label(item, state, correction))
    return list(dict.fromkeys(supported))


def combine(direct, candidates):
    def axis(f):
        item, state, *_ = f.split(":")
        return item, ingest.TRACK[state]

    locked = {axis(f) for f in direct}
    multiplicity = Counter(map(axis, candidates))
    return direct + [f for f in candidates if axis(f) not in locked and multiplicity[axis(f)] == 1]


def source_order(text, claims, proposals):
    """Preserve clause ordinals for the historical fixture, including held fragments.

    Only uniquely identifiable single-clause quotes can fill a missing source.
    Ambiguous mappings stay unasserted instead of guessing a citation.
    """
    spans = re.split(r"(?<=[.?!])\s+| and ", text)
    bound = [None] * len(spans)
    for claim in claims:
        trusted = [i for i, frag in enumerate(spans) if claim in rules(frag)]
        quotes = {f["quote"] for f in proposals if claim in validated(text, [f])}
        locations = trusted or [i for i, frag in enumerate(spans) if any(q in frag for q in quotes)]
        if len(locations) == 1:
            i = locations[0]
            if bound[i] is not None:
                raise ValueError("cannot assign multiple claims to a single clause key")
            bound[i] = claim
    return bound


def serialize(facts):
    output = []
    for fact in facts:
        if fact is None:
            output.append("Held.")
            continue
        item, state, *correction = fact.split(":")
        if (
            item not in ("bike", "lamp")
            or state not in ingest.TRACK
            or correction not in ([], ["correction"])
        ):
            raise ValueError("unexpected assertion")
        output.append(("Correction: " if correction else "") + f"The {item} is {state}.")
    return " ".join(output)


def compare(out):
    inputs = load("inputs.json")
    history = load("history.json")
    texts = inputs + [r[3] for r in history]
    records = load("response.json")
    if sorted(r["index"] for r in records) != list(range(len(texts))):
        raise ValueError("missing, repeated or extra model record")
    methods = {k: [] for k in ("rules", "model", "supported", "combined")}
    for t, r in zip(texts, sorted(records, key=lambda r: r["index"]), strict=True):
        direct = rules(t)
        candidates = validated(t, r["facts"])
        methods["rules"].append(direct)
        methods["model"].append([label(f["item"], f["state"], f["correction"]) for f in r["facts"]])
        methods["supported"].append(candidates)
        methods["combined"].append(combine(direct, candidates))
    records = sorted(records, key=lambda r: r["index"])
    methods["source_bound"] = [
        source_order(t, claims, record["facts"])
        for t, claims, record in zip(
            texts[len(inputs) :],
            methods["combined"][len(inputs) :],
            records[len(inputs) :],
            strict=True,
        )
    ]
    for method in ("rules", "supported", "combined", "source_bound"):
        rows = methods[method] if method == "source_bound" else methods[method][len(inputs) :]
        fixtures = (
            history
            if method == "rules"
            else [(*r[:3], serialize(facts)) for r, facts in zip(history, rows, strict=True)]
        )
        with patch.object(ingest, "SOURCE", fixtures):
            cypher, held = ingest.generate()
        (out / (method + ".cypher")).write_text(cypher)
        print(method, "held:", held)
    del methods["source_bound"]
    expected = load("gold.json")
    with (out / "comparison.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["index", "method", "expected", "observed", "exact", "correct", "extra", "missed"])
        for name, claims in methods.items():
            counts = Counter()
            for i, (gold, prediction) in enumerate(zip(expected, claims[: len(inputs)], strict=True)):
                truth, pred = Counter(gold), Counter(prediction)
                row = {
                    "exact": int(truth == pred),
                    "correct": sum((truth & pred).values()),
                    "extra": sum((pred - truth).values()),
                    "missed": sum((truth - pred).values()),
                }
                counts.update(row)
                w.writerow([i, name, "|".join(gold), "|".join(prediction), *row.values()])
            print(name, dict(counts))


if __name__ == "__main__":
    import sys

    compare(Path(sys.argv[1]))
