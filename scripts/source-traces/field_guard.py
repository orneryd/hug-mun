"""Never spread a matched phrase's source to every statement in the message."""

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import csv_rows
from discover import graph
from identity_slots_dates import verify
from measure import save, sha
from reader import load

from lineage import QUOTE, probe, signals
from scoped import scope

NAMED = re.compile(r"\b[A-Z][a-z]+\s+(?:said|wrote|stated|reported)\b")
TIME = re.compile(r"\b\d{1,2}:\d\d\b")
ATTRIBUTE = re.compile(r"\b(blue|green|white|dark)\b", re.IGNORECASE)


def checked(message, passage):
    claim = scope(message)
    if claim.role not in {"relay", "summary", "mixed", "quote"}:
        return False
    target = signals(claim.focus)
    source = signals(passage)
    if not signals(message)[1] <= source[1] or target[2] != source[2]:
        return False
    if claim.role in {"mixed", "quote"}:
        if NAMED.search(QUOTE.sub("", message)):
            return False
        return claim.focus in passage
    return target[0] <= source[0]


def variants(text):
    def show(t):
        return f'The earlier note reads: "{t}"'

    yield "unchanged", show(text)
    yield "unmappedAuthor", f'Mara said: "{text}"'
    yield "negated", show("It is not true that " + text)
    yield "own", "I independently observed " + text
    if TIME.search(text):
        yield "time", show(TIME.sub("19:53", text, 1))
    if ATTRIBUTE.search(text):
        yield "attribute", show(ATTRIBUTE.sub("purple", text, 1))


def extensions(notes, prior, out, originals):
    folder = out / "edits"
    folder.mkdir()
    (folder / "probe").symlink_to(prior / "base/graph/probe")
    observations = {
        k: (cut, text) for k, cut, text in load(out / "masked.json") if k in originals
    }
    rows = []
    with graph(folder) as execute:
        for key, (cut, text) in observations.items():
            # Insert variants after the factual inputs, in isolated histories.
            for tag, message in variants(text):
                result = probe(
                    execute,
                    observations,
                    message,
                    1 + max(t for t, _ in observations.values()),
                    scope,
                )
                source = result["guarded"]
                strict = (
                    source
                    if source and checked(message, observations[source][1])
                    else None
                )
                rows.append(
                    {
                        "key": key,
                        "edit": tag,
                        "paths": result["paths"],
                        "guided": result["guided"] or "",
                        "scoped": source or "",
                        "literal": strict or "",
                    }
                )
    save(folder / "proposals.csv", rows)
    save(
        out / "edit-seal.csv",
        [{"file": "edits/proposals.csv", "sha256": sha(folder / "proposals.csv")}],
    )
    data = defaultdict(Counter)
    for r in rows:
        for m in ("guided", "scoped", "literal"):
            group = data[r["edit"], m]
            group["cases"] += 1
            group["correct"] += int(r["edit"] == "unchanged" and r[m] == r["key"])
            group["wrong"] += int(
                bool(r[m]) and (r["edit"] != "unchanged" or r[m] != r["key"])
            )
            group["held"] += int(not r[m])
    save(
        out / "edits.csv",
        [{"edit": tag, "method": m, **row} for (tag, m), row in sorted(data.items())],
    )


def run(notes, prior, out):
    for name in ("inputs-seal", "focus-seal"):
        verify(notes, out, name + ".csv", "source-traces")
    cases = load(out / "cases.json")
    inputs = load(out / "inputs.json")
    masked = load(out / "masked.json")
    decisions = {}
    for row in csv_rows(out / "focused.csv"):
        uid = row["id"]
        past, text = inputs[uid]
        letter = row["guarded"]
        decisions[uid] = (
            letter if letter and checked(text, past[ord(letter) - 65]) else ""
        )
    truth = {
        r["id"]: r["origin"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    data = defaultdict(Counter)
    chosen = {}
    for uid, decision in decisions.items():
        rec, kind, target = cases[uid]
        dataset = "constructed"
        if kind == "fiction":
            dataset = "fixture"
            cut = next(t for k, t, _ in masked if k == rec)
            history = [k for k, t, _ in masked if t < cut]
            decision = history[ord(decision) - 65] if decision else ""
            chosen[rec] = decision
            target = truth[rec] if rec != truth[rec] else None
        for c in ("all", kind):
            row = data[dataset, c]
            row["cases"] += 1
            row["needed"] += int(bool(target))
            row["correct"] += int(bool(decision) and decision == target)
            row["wrong"] += int(bool(decision) and decision != target)
            row["missed"] += int(bool(target) and not decision)
    save(
        out / "checked.csv",
        [{"group": ds, "case": c, **row} for (ds, c), row in sorted(data.items())],
    )
    save(
        out / "filter.csv",
        [{"source": k, "parent": v} for k, v in sorted(chosen.items())],
    )
    keep = {k for k, v in chosen.items() if not v}
    assert len(keep) == 18 and all((chosen[k] or k) == v for k, v in truth.items())
    extensions(notes, prior, out, keep)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
