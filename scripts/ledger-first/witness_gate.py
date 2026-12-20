"""Source pointers constrain evidence. Only code produces numbers."""

import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from activity_fields import PATTERNS, maneuver
from clauses import csv_rows
from endpoint_refs import fragments
from independent_search import terms
from measure import save, sha
from parallel_search import structured
from reader import digest
from window_pack import questions
from witness_reader import body, cases, mark

DUE = re.compile(r"\b(?:due|deadline|no later than|by)\b", re.IGNORECASE)
PLAN = re.compile(
    r"\b(?:schedul\w*|plan(?:s|ned|ning)?|will|booked|expect\w*|intend\w*|upcoming|going to|hope\w*|aim\w*)\b",
    re.IGNORECASE,
)
REJECT = re.compile(
    r"\b(?:not|no|never|maybe|unsure|unclear|might|could|would|should|unless|if|or|before|after|probably|correction|wrong|cancel\w*|instead|mistaken|reschedul\w*|tentative\w*|withdrawn|revised|reportedly|possibly|pending)\b|n['’]t\b|\?",
    re.IGNORECASE,
)
BOUNDARY = re.compile(r"[;.!?\n]|\b(?:but|whereas)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Witness:
    reason: str
    day: date | None = None
    key: tuple | None = None


def role(text):
    return "D" if DUE.search(text) else "S" if PLAN.search(text) else "O"


def requests(ask):
    question, words, x = ask
    parts = fragments(question) or ("", "")
    return [
        (p + " " + structured(words, x, k, True)).strip()
        for k, p in zip("ab", parts, strict=True)
    ]


def local_check(text, word, stamp, dates, requested, claimed, event):
    a, b = word
    u, v = stamp[:2]
    # Keep the exact sentence around the date, including a terminating question mark.
    lo = max((m.end() for m in BOUNDARY.finditer(text, 0, u)), default=0)
    edge = BOUNDARY.search(text, v)
    hi = edge.end() if edge else len(text)
    # A conjunction may introduce another action with its own date.
    bridge = text[b:u] if b <= u else text[v:a]
    if not (lo <= a < b <= hi) or re.search(
        r"\b(?:and|then|while)\b", bridge, re.IGNORECASE
    ):
        return "boundary"
    sentence = text[lo:hi]
    if event["condition"] or REJECT.search(sentence):
        return "qualified"
    if sum(lo <= x[0] < hi for x in dates) != 1:
        return "competing_date"
    if role(requested) != claimed or role(sentence) != claimed:
        return "role"
    if not terms(text[a:b]).keys() & terms(requested).keys():
        return "word"
    return "accept"


def witness(event, sources, answer, requested):
    if not event:
        return Witness("empty_slot")
    if answer == "U":
        return Witness("abstained")
    if not re.fullmatch(r"[OSD][1-9][0-9]{0,2}/[1-9][0-9]{0,2}", answer):
        return Witness("malformed")
    text = sources[str(event["turn"])]
    _, words, dates = mark(text)
    w, d = map(int, answer[1:].split("/"))
    if w > len(words) or d > len(dates):
        return Witness("out_of_bounds")
    stamp = dates[d - 1]
    start, end, m, day, year = stamp
    if (m, day, year or None) != (event["month"], event["day"], event["year"]):
        return Witness("different_date")
    if not year:
        return Witness("missing_year")
    reason = local_check(text, words[w - 1], stamp, dates, requested, answer[0], event)
    return Witness(reason, date(year, m, day), (event["turn"], start, end))


def elapsed(a, b, strict):
    if a.day is None or b.day is None:
        return "U"
    if strict and (a.reason != "accept" or b.reason != "accept" or a.key == b.key):
        return "U"
    return str(abs((a.day - b.day).days))


def movement(text, answer):
    _, words, _ = mark(text)
    pos = int(answer) if answer.isdigit() else 0
    if not 1 <= pos <= len(words):
        return 0, 0
    start, end = words[pos - 1]
    for code, pattern in enumerate(PATTERNS, 1):
        match = re.compile(pattern, re.IGNORECASE).match(text, start)
        if match and match.end() >= end:
            # A repeated verb could refer to another maneuver in the same report.
            unique = len(list(re.finditer(pattern, text, re.IGNORECASE))) == 1
            ok = unique and match.group().casefold() == maneuver(text)
            return code, code if ok else 0
    return 0, 0


def freeze(s, notes, lab):
    rows = csv_rows(lab / "pointers.csv")
    replies = {r["name"]: r for r in rows}
    assert len(replies) == len(rows) == 220
    asks = questions(s, notes)
    parity = {"pairs": [], "reports": []}
    choices = []
    controls = []
    for n, data, sources, control in cases(s, notes):
        row = replies.pop(n)
        assert row["request"] == digest(body(data, sources, control))
        if control:
            a, b = movement(sources[n], row["reply"])
            text = sources[n]
            literal = next(
                (
                    i
                    for i, p in enumerate(PATTERNS, 1)
                    if re.fullmatch(p, maneuver(text))
                ),
                0,
            )
            single = bool(
                a and len(re.findall(PATTERNS[a - 1], text, re.IGNORECASE)) == 1
            )
            parity["reports"].append([a, [literal, single]])
            controls.append({"report": n, "pointer": a, "strict": b})
            continue
        codes = row["reply"].split() if row["reply"] != "invalid" else ["invalid"] * 2
        a, b = [
            witness(e, sources, c, q)
            for e, c, q in zip(data["timeline"], codes, requests(asks[n]), strict=True)
        ]
        parity["pairs"].append(
            [
                {
                    "ordinal": x.day.toordinal() if x.day else None,
                    "key": list(x.key or ()),
                    "localOK": x.reason == "accept",
                }
                for x in (a, b)
            ]
        )
        delta = data["candidate_elapsed_days"]
        choices.append(
            {
                "name": n,
                "left": a.reason,
                "right": b.reason,
                "same": int(a.key is not None and a.key == b.key),
                "calendar": "U" if delta is None else str(delta),
                "pointer": elapsed(a, b, False),
                "strict": elapsed(a, b, True),
            }
        )
    assert not replies and len(choices) == 200 and len(controls) == 20
    (lab / "private.json").write_text(json.dumps(parity))
    save(lab / "answers.csv", choices)
    save(lab / "reports.csv", controls)
    save(
        lab / "seal.csv",
        [
            {"file": f, "sha256": sha(lab / f)}
            for f in ("pointers.csv", "answers.csv", "reports.csv")
        ],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
