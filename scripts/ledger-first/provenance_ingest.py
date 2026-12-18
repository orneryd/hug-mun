"""Assign lineage before question access. Keep only identifiers for replay."""

import re
import sys
from collections import Counter
from itertools import groupby
from pathlib import Path

from assertion_trial import read_index
from clauses import csv_rows
from joint_refs import SENTENCE
from leads_luna import write
from measure import save, sha
from provenance import PUNCT, Ledger, check
from reader import digest, load

MODES = ("observation", "quotation", "summary", "correction", "report", "unknown")


def contexts(text, spans=()):
    """Preserve the outer quotation even if it contains sentence boundaries."""
    clean = re.sub(r"\s*->->\s*[\d,]+\s*$", "", text).translate(PUNCT)
    if '"' in clean:
        # Mask punctuation inside paired or unfinished quotes for boundary detection.
        # Preserve the original assertion index when a saved span straddles the close.
        ends = {m.start() + 1 for m in re.finditer(r'[.!?]"(?=\s+[A-Z])', clean)}
        ends = {
            i
            for i in ends
            if clean.count('"', 0, i) % 2 == 1
            and not any(s["lo"] <= i and i + 1 < s["hi"] for s in spans)
        }
        pieces = clean.split('"')
        for i in range(1, len(pieces), 2):
            pieces[i] = re.sub(r"[;.!?\n]", " ", pieces[i])
        clean = '"'.join(pieces)
        if ends:
            clean = "".join("." if i in ends else c for i, c in enumerate(clean))
    for m in SENTENCE.finditer(clean):
        yield m.start(), m.end(), text[m.start() : m.end()].strip()


def ingest(scope, raw, cells, dated, bind=False):
    ledger = Ledger(scope, bind)
    tally = Counter()
    mapped = {}
    records = []
    for turn, group in groupby(cells, lambda r: r["turn"]):
        text = raw[turn]
        group = list(group)
        parents = iter(contexts(text, group))
        stop = -1
        for c in group:
            lo, hi = c["lo"], c["hi"]
            assert c["scope"] == scope and 0 <= lo < hi <= len(text)
            while lo >= stop:
                start, stop, body = next(parents)
                e = ledger.add(body)
                if e["mode"] != "unknown":
                    records.append(e)
            assert start <= lo < hi <= stop
            mode = e["mode"]
            tally[mode] += 1
            actor = bool(c["actor"] in ("i", "we") and c["occurred"] and c["safe"])
            if mode == "unknown" and actor:
                tally["self_activity"] += 1
            speaker = bool(
                bind
                and mode == "unknown"
                and c["actor"] == "i"
                and actor
                and re.match(r"^I\b", text[lo:hi])
                and '"' not in body.translate(PUNCT)
                and not re.search(
                    r"\b(?:said|if|told|reportedly|heard|according|suppose|perhaps|quoted|recap|summary|correction)\b|[?]",
                    body,
                    re.IGNORECASE,
                )
            )
            if speaker:
                tally["self_report"] += 1
            if turn in dated:
                key = digest([scope, turn, lo, hi, text[lo:hi]])
                if key in dated[turn]:
                    mapped[key] = {
                        "uid": e["uid"],
                        "mode": mode,
                        "origin": e["origin"] if e["created"] else "",
                        "parent": e["parent"],
                        "participant": actor,
                        "claim": e["claim"],
                    }
                    if bind:
                        mapped[key]["self_report"] = speaker
    assert set(mapped) == {k for g in dated.values() for k in g}
    tally["contexts"] = len(ledger.events)
    for e in records:
        for field in ("parent", "created", "retract", "independent"):
            tally[field] += int(bool(e[field]))
        tally[e["mode"] + "_contexts"] += 1
    return tally, mapped, records, ledger.cases


def run(f, fields, prior, lab, notes, bind=False):
    dest = lab / ("speaker" if bind else "provenance")
    dest.mkdir(exist_ok=True)
    counts = []
    tests = []
    manifest = {
        r["path"]: r["sha256"]
        for r in csv_rows(notes.parent / "temporal-assertions/hashes.csv")
    }
    assert sha(prior / "inventory.csv") == manifest["inventory.csv"]
    for inv in csv_rows(prior / "inventory.csv"):
        scope = inv["scope"]
        source = f / "inputs" / (scope + ".json")
        split = fields / "store" / source.name
        assert sha(source) == inv["input"] and sha(split) == inv["cells"]
        index = read_index(prior, inv)
        ids = {t: {x["key"] for x in xs} for t, xs in index.items()}
        counts0, labels, records, cases = ingest(
            scope, dict(load(source)), load(split), ids, bind
        )
        tests.extend(cases)
        assert sum(counts0[k] for k in MODES) == int(inv["assertions"])
        path = dest / source.name
        write(path, {"labels": labels, "events": records})
        keys = [
            *MODES,
            "self_activity",
            "contexts",
            *[k + "_contexts" for k in MODES[:-1]],
            "created",
            "parent",
            "retract",
            "independent",
        ]
        if bind:
            keys.append("self_report")
        counts.append(
            {
                "scope": scope,
                **{k: counts0[k] for k in keys},
                "dated": len(labels),
                "sha": sha(path),
            }
        )
    assert len(counts) == 100
    check(tests)
    save(notes / ("speaker-ingest.csv" if bind else "ingest.csv"), counts)
    print(
        "checked", len(tests), {k: sum(r[k] for r in counts) for k in [*keys, "dated"]}
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
