"""Preserve reported expectations and observed events in different views."""

import re
import sys
from datetime import date
from pathlib import Path

import httpx

from clauses import csv_rows
from frame_dates import FULL, candidate, canonical
from frame_infer import infer, tokens
from measure import save
from reader import digest, load
from shared_frame import positions
from subject_index import action

CLOCK = re.compile(r"\b(1[0-2]|[1-9])(?::([0-5]\d))?\s*(am|pm)\b", re.IGNORECASE)


def run(n, lab):
    rows = [
        ("example", str(i), s, None)
        for i, s in enumerate(load(n / "expectations.json"), 1)
    ]
    with httpx.Client(
        base_url="http://127.0.0.1:18782", trust_env=False, timeout=150
    ) as client:
        infer(client, rows, lab, "arrival")


def supported(base, pool, cut):
    if base["tick"] > cut:
        return None
    literal = base["literal"]
    out = {"original": literal, "view": literal, "basis": "stated", "support": []}
    if not re.fullmatch(r"--\d\d-\d\d", literal):
        return out
    fields = ("scope", "subject", "event", "verb", "status")
    if not all(base.get(k) for k in (*fields, "origin")):
        return out
    matches = []
    for x in pool:
        if (
            x["tick"] > cut
            or not x["attested"]
            or not x["origin"]
            or x["origin"] == base["origin"]
            or any(x[k] != base[k] for k in fields)
            or (x["clock"] and base["clock"] and x["clock"] != base["clock"])
            or not FULL.fullmatch(x["literal"])
            or not x["literal"].endswith(literal[1:])
        ):
            continue
        try:
            date.fromisoformat(x["literal"])
        except ValueError:
            continue
        matches.append(x)
    values = {x["literal"] for x in matches}
    if len(values) == 1:
        out.update(view=next(iter(values)), basis="corroborated")
    elif values:
        out["basis"] = "conflict"
    out["support"] = sorted({x["origin"] for x in matches})
    return out


def head(text, code, people):
    words = tokens(text)
    decoded = positions(code, words)
    if not decoded:
        return None
    status, (actor, verb, *_) = decoded
    if not actor or not verb or status not in {"D", "P"}:
        return None
    person = people.get(words[actor[0] - 1].casefold())
    if not person or (status == "P") != bool(
        re.search(r"\bwill\b", text, re.IGNORECASE)
    ):
        return None
    return person, action(words[verb[0] - 1].casefold()), status


MAIN = re.compile(
    r"^(?:(?:when (will|did) )?([a-z]+) )(will )?([a-z]+)\b", re.IGNORECASE
)
UNSAFE = re.compile(
    r"""\b(?:if|unless|not|never|maybe|might|perhaps|or|said|denied|without|no|possibly|probably|only)\b|["“”;]""",
    re.IGNORECASE,
)


def explicit_head(text, code, people):
    m = MAIN.match(text)
    decoded = positions(code, tokens(text))
    if not m or not decoded or UNSAFE.search(text) or len(CLOCK.findall(text)) > 1:
        return None
    aux, name, will, verb = m.groups()
    person = people.get(name.casefold())
    if not person or decoded[1][0] != [3 if aux else 1] or (aux and will):
        return None
    if aux:
        status = "P" if aux.lower() == "will" else "D"
    elif will:
        status = "P"
    elif verb.casefold().endswith("ed"):
        status = "D"
    else:
        return None
    if verb.casefold() in {
        "have",
        "be",
        "do",
        "did",
        "will",
        "goes",
        "say",
        "get",
        "try",
        "plan",
    }:
        return None
    return person, action(verb.casefold()), status


def grade(n, lab):
    show(n, lab, head, "arrival-results.csv")
    show(n, lab, explicit_head, "tense-results.csv")


def show(n, lab, read, filename):
    sentences = load(n / "expectations.json")
    codes = [r["frame"] for r in csv_rows(lab / "arrival.csv")]
    people = {"mara": digest(["demo", "mara"])}
    # These source IDs and event bindings are supplied by the fixture, not inferred.
    records = []
    outputs = []
    parsed = [read(s, c, people) for s, c in zip(sentences, codes, strict=True)]
    for tick, i in enumerate([0, 2, 3], 1):
        if not parsed[i]:
            continue
        uid, verb, status = parsed[i]
        main = re.split(
            r"\s+to\s+|\s+and\s+", sentences[i], maxsplit=1, flags=re.IGNORECASE
        )[0]
        clock = CLOCK.search(main)
        if not clock or canonical(candidate(main)) == "U":
            continue
        minutes = (int(clock[1]) % 12 + 12 * int(clock[3].lower() == "pm")) * 60 + int(
            clock[2] or 0
        )
        records.append(
            {
                "tick": tick,
                "scope": "demo",
                "subject": uid,
                "verb": verb,
                "status": status,
                "clock": f"{minutes // 60:02d}:{minutes % 60:02d}",
                "literal": canonical(candidate(main)),
                "origin": ["message", "calendar", "observation"][tick - 1],
                "event": "visit-7",
                "attested": True,
            }
        )
    for i in (1, 4, 5, 6):
        for cut in (1, 2, 3):
            options = [
                x
                for x in records
                if x["tick"] <= cut
                and parsed[i] == (x["subject"], x["verb"], x["status"])
            ]
            out = {
                "question": i + 1,
                "cut": cut,
                "clock": "",
                "literal": "",
                "shown": "",
                "basis": "unknown",
            }
            if options:
                base = options[0]
                status = supported(base, options, cut)
                out.update(
                    clock=base["clock"],
                    literal=status["original"],
                    shown=status["view"],
                    basis=status["basis"],
                )
            outputs.append(out)
    save(n / filename, outputs)
    print("arrival", [(x[1:] if x else None) for x in parsed])
    print(
        [
            (x["question"], x["cut"], x["shown"], x["clock"])
            for x in outputs
            if x["clock"]
        ]
    )


if __name__ == "__main__":
    {"run": run, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
