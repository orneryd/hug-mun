"""Extract candidate civil days before loading any questions."""

import calendar
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from clauses import NOTES, csv_rows
from dual_infer import observations
from event_frames import propose
from reader import digest, load

MONTHS = {
    name.lower(): i
    for table in (calendar.month_name, calendar.month_abbr)
    for i, name in enumerate(table)
    if i
}
M = "(?:" + "|".join(MONTHS) + r")\.?"
D = r"\d{1,2}(?:st|nd|rd|th)?"
STAMP = re.compile(
    rf"(?<![\w-])(?:\d{{4}}-\d{{2}}-\d{{2}}|(?:{M}\s+{D}|{D}\s+{M}),?\s+\d{{4}})(?![\w-])",
    re.IGNORECASE,
)
ANCHOR = re.compile(r"\b(?:today is|today['’]s date is)\s*$", re.IGNORECASE)
META = re.compile(
    r"\b(?:time anchor|reference date|current date)(?:\s+(?:of|is))?[:\s]*$",
    re.IGNORECASE,
)
REL = re.compile(r"\b(yesterday|today|tomorrow|(\d{1,3}) days? ago)\b", re.IGNORECASE)
FIX = re.compile(
    r"^\s*(?:correction\b|i was wrong\b|i meant\b|to correct (?:my|the)\b)",
    re.IGNORECASE,
)


def civil(s):
    if "-" in s:
        return date.fromisoformat(s).toordinal()
    a, b, y = s.lower().replace(",", "").replace(".", "").split()
    if a[0].isdigit():
        a, b = b, a
    return date(int(y), MONTHS[a], int(re.match(r"\d+", b)[0])).toordinal()


def dates(text):
    marks = []
    anchors = []
    blocked = []
    try:
        for m in STAMP.finditer(text):
            day = civil(m[0])
            before = text[: m.start()]
            if a := ANCHOR.search(before):
                anchors.append(day)
                blocked.append(a.start())
            elif not META.search(before):
                marks.append((m.start(), m.end(), day))
    except ValueError:
        return []
    if len(set(anchors)) > 1:
        return []
    for m in REL.finditer(text):
        if m.start() in blocked:
            continue
        delta = (
            int(m[2])
            if m[2]
            else {"today": 0, "yesterday": 1, "tomorrow": -1}[m[1].lower()]
        )
        day = (
            anchors[0] - delta
            if anchors and delta >= 0 and anchors[0] > delta
            else None
        )
        marks.append((m.start(), m.end(), day))
    return marks


def unique(marks):
    days = {d for _, _, d in marks}
    return days.pop() if len(days) == 1 else None


def extract(scope, root, prior, oc, raw):
    groups = load(prior / "stores" / scope / "groups.json")
    msgs = dict(load(root / "inputs" / (scope + ".json")))
    marks = {turn: dates(s) for turn, s in msgs.items()}
    counts = Counter(
        turns=len(msgs), dated_reports=sum(bool(unique(m)) for m in marks.values())
    )
    rows = []
    with (root / "parsed" / (scope + ".jsonl")).open() as stream:
        for obs, line in zip(observations(scope, root, oc, raw), stream, strict=True):
            counts["observations"] += 1
            if not obs["happened"]:
                continue
            counts["happened"] += 1
            stamps = marks[obs["turn"]]
            if not stamps:
                continue
            local = [m for m in stamps if obs["start"] <= m[0] and m[1] <= obs["stop"]]
            day = unique(local or stamps)
            if not day:
                continue
            counts["local_day" if local else "inherited_day"] += 1
            r = json.loads(line)
            sub = propose(scope, r, obs["text"])["subject"]["text"].casefold()
            if not sub:
                continue
            pos = obs["id"]
            # Separate any resolved identity from unassigned references.
            rows.append(
                {
                    "scope": scope,
                    "id": pos,
                    "turn": obs["turn"],
                    "day": day,
                    "topic": digest([scope, sub, groups.get(pos)]),
                    "field": "occurrence",
                    "action": r["action"].casefold(),
                    "correction": bool(FIX.search(obs["text"])),
                    "local": bool(local),
                    "text": obs["text"],
                    "start": obs["start"],
                    "stop": obs["stop"],
                }
            )
    return {"counts": counts, "rows": rows}


def prepare(work, root, prior, oc):
    folder = work / "dates"
    folder.mkdir(exist_ok=True)
    for raw in csv_rows(NOTES / "ledger-query" / "datasets.csv"):
        scope = raw["key"]
        data = extract(scope, root, prior, oc, raw)
        (folder / (scope + ".json")).write_text(json.dumps(data))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
