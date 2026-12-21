"""Probe attachment independently of the numeric BEAM inventory."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from measure import save
from read_slot import words
from reports import table

from examples import NOTES, fixtures, reports
from ownership import binding, scoped

COLORS = re.compile(
    r"\b(?:black|white|grey|gray|blue|red|orange|green|brown|pink|yellow|dark|purple)\b",
    re.IGNORECASE,
)
VEHICLE = words("car hatchback sedan truck van compact vehicle")


def extract(text, ts, attach):
    out = []
    for m in COLORS.finditer(text):
        spans, flags = attach(ts, 0, m.start(), m.end())
        if "?" in text:
            flags.append("question")
        args = words(" ".join(text[a:b] for a, b, _, _ in spans))
        out.append(
            {
                "value": m[0].lower(),
                "args": sorted(args),
                "flags": flags,
                "span": list(m.span()),
                "decision": None,
            }
        )
    return out


def choose(text, subject, items, mode):
    terms = words(subject)
    match = [
        x
        for x in items
        if terms and terms <= (words(text) if mode == "window" else set(x["args"]))
    ]
    return {x["value"] for x in match if not set(x["flags"]) - {"coordination"}}


def run(out, attach):
    parses = json.loads((out / "examples.json").read_text())
    tests = {str(i): s for i, (s, _) in enumerate(fixtures())}
    texts = {**tests, **{x["id"]: x["text"] for x in reports()}}
    bank = {i: extract(t, parses[i], attach) for i, t in texts.items()}
    (out / "colors.json").write_text(json.dumps(bank, sort_keys=True))
    rows = []
    for mode in ("window", "argument"):
        c = Counter()
        for i, (text, queries) in enumerate(fixtures()):
            for subject, key in queries:
                got = choose(text, subject, bank[str(i)], mode)
                if key in ("blue", "green"):
                    c.update(
                        n=1,
                        exact=int(got == {key}),
                        recovered=int(key in got),
                        other=int(bool(got - {key})),
                        missing=int(not got),
                    )
                else:
                    c.update(unsupported=1, withheld=int(not got))
        rows.append(dict(mode=mode, **c))
    save(out / "swaps.csv", rows)
    # Keep both the linked options and the full, uncertainty-bearing tail.
    slots = json.loads((out / "fiction/slots.json").read_text())
    keys = table(NOTES / "routes-key.csv")
    rows = []
    for stage in ("arrival", "final", "later31"):
        c = Counter()
        for r in slots:
            if r["stage"] != stage or r["origin"] != r["id"]:
                continue
            items = bank[r["id"]]
            explicit = {x["value"] for x in items}
            linked = {x["value"] for x in items if VEHICLE.intersection(x["args"])}
            key = keys[r["id"]]
            if key["color"] == "unknown":
                c.update(unknown=1, competing=len(explicit), linked_unknown=len(linked))
                continue
            c.update(
                known=1,
                mentioned=int(key["color"] in explicit),
                vehicle_link=int(key["color"] in linked),
                linked_extra=len(linked - {key["color"]}),
                time_and_link=int(
                    key["color"] in linked
                    and r["minute"] is not None
                    and r["minute"] == int(key["minute"])
                ),
                missing_time=int(r["minute"] is None),
            )
        rows.append(dict(stage=stage, **c))
    save(out / "vehicles.csv", rows)


if __name__ == "__main__":
    run(Path(sys.argv[1]), {"base": binding, "split": scoped}[sys.argv[2]])
