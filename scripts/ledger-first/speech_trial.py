"""Question-blind speech classification, then unchanged candidate and answer policies."""

import re
import sys
from pathlib import Path

from answer_dispatch import positions
from answer_dispatch import run as dispatch
from answer_trial import run
from clauses import csv_rows
from group_dispatch import TOKENS
from measure import save, sha
from neighbor_trial import proof
from reader import load
from role_rules import CLASS
from speech_roles import INTENT, NEG, QUESTION, UNCERTAIN, has, project, promote


def test_row(x, methods):
    return {
        "x": x,
        "vote": categories(methods["split"]) == "O",
        "accepted": next(iter(methods["agreement"]), 0),
    }


def verify(rows):
    xs = [r["x"] for r in rows]
    expected = [
        [k, x["year"], x["actor"], x["action"], int(bool(x["year"] and k))]
        for x in xs
        for k in [promote(x)]
    ]
    for row, items in zip(rows, expected, strict=True):
        items.append(row["accepted"])
    assert proof("SpeechRole", rows) == expected


def categories(codes):
    return "".join(sorted({CLASS[k] for k in codes})) or "U"


def projection(records, out):
    data = {}
    accepted = {"split": {}, "fields": {}, "agreement": {}}
    details = []
    checks = []
    for uid, r in records.items():
        span, methods, x, meta = project(r)
        assert len(r["window"].split()) <= 29
        assert " ".join(r["window"].split()[meta["start"] : meta["stop"]]) == span
        data[uid] = r | {"window": span}
        checks.append(test_row(x, methods))
        for method, values in methods.items():
            accepted[method][uid] = values
        details.append(
            {
                "uid": uid,
                **meta,
                **{k: int(v) for k, v in x.items() if k != "year"},
                "has_year": int(bool(x["year"])),
                "split": categories(methods["split"]),
                "fields": categories(methods["fields"]),
                "promoted": promote(x),
                "agreement": categories(methods["agreement"]),
            }
        )
    verify(checks)
    save(out / "roles.csv", details)
    return {m: (data, values) for m, values in accepted.items()}


def report_fields(text, pattern, cue):
    # Ambiguity about driving in a different sentence cannot invalidate a tag.
    sentences = re.split(r"(?<=[.!?;])\s+", text)

    def safe(s):
        return not (
            s.endswith("?")
            or re.match(QUESTION, s, re.IGNORECASE)
            or has(UNCERTAIN + "|" + INTENT + "|" + NEG + r"|\b(?:if|unless)\b", s)
        )

    evidence = [s for s in sentences if safe(s)]
    timed = [s for s in evidence if cue and cue in TOKENS.findall(s)]
    reliable = [
        s
        for s in evidence
        if not has(r"\b(?:glare|like|unclear|unsure|perhaps|maybe)\b", s)
    ]
    tag = positions(" ".join(reliable), pattern)
    state = (
        "unknown"
        if len(timed) != 1
        else "approximate"
        if has(r"\b(?:around|about|roughly)\b", timed[0])
        else "stated"
    )
    return tag, state


def split_tail(text):
    return re.sub(
        r",\s+(?=(?:I\s+)?(?:couldn['’]t|didn['’]t|cannot|could not|did not) (?:see|read|get|make out) (?:the rest|more|any more|anything else)\b)",
        ". ",
        text,
        flags=re.IGNORECASE,
    )


def routes(gn, base, out):
    audit = []

    def inspect(r, obs, x):
        tag, state = report_fields(r["text"], obs["pattern"], x["cue"])
        if int(x["checked"]) < 0:
            state = "unknown"
        audit.append(
            {
                "report": r["id"],
                "time": state,
                "pattern": tag,
                "old": positions(r["text"], obs["pattern"]),
            }
        )
        return tag, state != "unknown"

    dispatch(gn, base, out, inspect=inspect)
    save(out / "report-fields.csv", audit)

    def isolate(r, obs, x):
        tag, state = report_fields(split_tail(r["text"]), obs["pattern"], x["cue"])
        return tag, state != "unknown" and int(x["checked"]) >= 0

    (out / "tail").mkdir(exist_ok=True)
    dispatch(gn, base, out / "tail", inspect=isolate)


def predict(base, sn, prev, gn, lab):
    out = lab / "output"
    records = {x["uid"]: x for x in load(base / "records.json")}
    projections = projection(records, out)
    run(base, sn, prev, gn, lab, projections=projections, route=routes)
    frozen = csv_rows(out / "frozen.csv")
    save(
        out / "frozen.csv",
        frozen
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in ("roles.csv", "report-fields.csv", "tail/routes.csv")
        ],
    )


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]))
