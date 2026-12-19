"""Post hoc diagnostic. Repeated source words across distinct dates and explicit deadline comparisons."""

import itertools
import re
import sys
from collections import defaultdict
from pathlib import Path

from hint_panel import read_codes
from leads_luna import identity
from measure import save
from reader import digest, load
from role_epochs import distinct_roles, materialize
from role_extract import KINDS, entries, task
from role_panel import target_index
from role_rules import decode, project

BRIDGE = re.compile(
    r"\s*,?\s*(?:ahead of|before|after|past|beyond|prior to)\s+(?:the\s+|its\s+)?",
    re.IGNORECASE,
)


def explicit(text, earlier, later):
    if earlier >= later:
        return False
    return BRIDGE.fullmatch(text[earlier:later]) is not None


def recover(data):
    new = []
    for a, b in itertools.pairwise(data):
        if not explicit(a["text"], a["end"], b["start"]) or b["label"] not in (
            "deadline",
            "cutoff",
        ):
            continue
        if b["verified"]:
            continue
        shared = set(b["anchors"]) & {
            r["event"] for r in a["verified"] if r["role"] == 2
        }
        if len(shared) != 1:
            continue
        cue = b["target"] + 1
        new.append(
            {
                "event": next(iter(shared)),
                "role": 5,
                "origin": b["origin"],
                "day": b["day"],
                "since": b["since"],
                "cue": cue,
                "action": cue,
                "link": cue,
                "slot": 2,
                "hint": "explicit comparison",
            }
        )
    return new


def run(f, prior, part, pn, an, n, lab, readings=None):
    indexed = {(r["scope"], r["turn"], r["start"]) for r in load(lab / "records.json")}
    codes = read_codes(lab / "fields.csv") if readings is None else None
    groups = defaultdict(list)
    raw = defaultdict(set)
    kept = defaultdict(set)
    labels = {}
    for i, (scope, t, stamp, words, text, expected) in enumerate(
        entries(f, prior, part, pn, an, n), 1
    ):
        start, end, m, day, y = stamp
        if not expected and (scope, t, start) not in indexed:
            continue
        req = task(words)
        slots = (
            project(words, decode(req, codes[identity(req)]))
            if readings is None
            else readings[i]
        )
        target = target_index(text, start)
        mid = words.index("TARGET")
        base = target - (mid + 1)
        group = scope if expected else "beam"
        label = words[mid + 1].lower() if mid + 1 < len(words) else ""
        rec = {
            "text": text,
            "start": start,
            "end": end,
            "target": target,
            "label": label,
            "verified": [],
            "anchors": [],
            "origin": i,
            "day": f"{y:04}-{m:02}-{day:02}" if y else f"--{m:02}-{day:02}",
            "since": t + 1,
        }
        for x in slots:
            s = x["source"]
            if not s["event"] or not s["status"]:
                continue
            event = digest([scope, t, base + s["event"]])
            labels[event] = (group, t + 1)
            rec["anchors"].append(event)
            key = (group, event, base + s["cue"], s["status"])
            if s["cue"]:
                raw[key].add(i)
            if x["accepted"]:
                kept[key].add(i)
                rec["verified"].append(
                    {
                        "event": event,
                        "role": s["status"],
                        "origin": i,
                        "day": rec["day"],
                        "since": t + 1,
                        "cue": base + s["cue"],
                        "action": base + s["action"],
                        "link": base + s["link"] if s["link"] else 0,
                        "slot": x["slot"],
                        "hint": "checked",
                    }
                )
        groups[group, scope, t].append(rec)
    base_rows = distinct_roles(
        [x for rows in groups.values() for r in rows for x in r["verified"]]
    )
    extra = [x for rows in groups.values() for x in recover(rows)]
    before = materialize(lab, base_rows, "before.log")
    after = materialize(lab, base_rows + extra, "after.log")
    assert sorted(x for x in before if x[1] == 2) == sorted(
        x for x in after if x[1] == 2
    )
    events = defaultdict(set)
    for event, role, *_ in after:
        events[event].add(role)
    examples = []
    summary = []
    for group in ("beam", "control", "extra"):

        def repeated(source, group=group):
            return sum(len(h) > 1 for k, h in source.items() if k[0] == group)

        summary.append(
            {
                "set": group,
                "mentions": sum(len(v) for k, v in groups.items() if k[0] == group),
                "repeated_cues": repeated(raw),
                "retained_repeats": repeated(kept),
                "deadlines_added": sum(labels[x["event"]][0] == group for x in extra),
                "paired_events": sum(
                    labels[k][0] == group and {2, 5} <= roles
                    for k, roles in events.items()
                ),
            }
        )
    for event, role, _, day, cue, _, _, _, source in after:
        group, case = labels[event]
        if group != "beam" and {2, 5} <= events[event]:
            examples.append(
                {
                    "set": group,
                    "case": case,
                    "role": KINDS[role],
                    "day": day,
                    "cue": cue,
                    "source": source,
                }
            )
    save(lab / "output" / "recovery.csv", summary)
    if not examples:
        (lab / "output/coexist.csv").write_text("set,case,role,day,cue,source\n")
        return
    save(
        lab / "output" / "coexist.csv",
        sorted(examples, key=lambda x: (x["set"], x["case"], x["role"])),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
