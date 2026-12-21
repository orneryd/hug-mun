"""Normalize source-local observations before reading question text. No gold IDs."""

import json
import re
import sys
from datetime import date
from pathlib import Path

from answer_passages import direct
from clock_dates import ANCHOR, META
from endpoint_refs import fragments
from field_retain import mentions
from query_intent import classify, compile_roles
from role_extract import KINDS

BOUNDARY = re.compile(r"\n+|(?<=[.!?;])\s+")
MONEY = re.compile(
    r"(?<![\w.-])(?:\$|€|£)(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\w|[.,]\d)|(?<![\w.,$€£-])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:%|\s+(?:days?|months?|weeks?|years?|hours?|minutes?|seconds?|miles?|kilometers?|dollars?|euros?))(?=\W|$)",
    re.IGNORECASE,
)
BLOCK = re.compile(
    r"\b(?:if|unless|maybe|possibly|apparently|around|roughly|could|might|would|instead|not|never|no|or|cancelled|canceled|correction|corrected|reportedly|\w+n['’]t)\b|\?",
    re.IGNORECASE,
)


def extract(text):
    clean = re.sub(r"\s*->->\s*[\d,]+\s*$", "", text)
    for label in BOUNDARY.split(clean):
        if not label.strip():
            continue
        spans = list(mentions(label))
        for lo, hi, m, d, y in spans:
            try:
                date(y or 2000, m, d)
            except ValueError:
                continue
            prefix = label[:lo]
            context = prefix + " TARGET " + label[hi:]
            status = "reported"
            role = 0
            if META.search(prefix) or ANCHOR.search(prefix):
                status = "report_clock"
            elif BLOCK.search(label):
                status = "qualified"
            elif len(spans) > 1:
                status = "attachment_open"
            elif re.search(
                r"\b(?:before|after|by|until|since)\s*$", prefix, re.IGNORECASE
            ):
                role = 7
            else:
                role = direct(" ".join(context.lower().strip(" .!;").split()))
            if not role and status == "reported":
                status = "role_open"
            yield [
                "date",
                f"{y:04}-{m:02}-{d:02}",
                KINDS[role],
                status,
                "day" if y else "missing_year",
                label,
                lo,
                hi,
            ]
        for a in MONEY.finditer(label):
            yield [
                "quantity",
                a[0],
                "unbound",
                "qualified" if BLOCK.search(label) else "measure_open",
                "literal",
                label,
                *a.span(),
            ]


def parse(text):
    refs = fragments(text)
    q = text.lower().strip()
    if refs and all(x.strip() for x in refs):
        op = "interval"
        field = "date"
    else:
        refs = [text]
        if re.search(
            r"\b(?:order in which|timeline|sequence in which|chronological)\b", q
        ):
            op, field = "history", "report"
        elif re.search(r"\b(?:when|what date|which day|deadline)\b", q):
            op, field = "lookup", "date"
        elif re.search(
            r"\b(?:how (?:many|much|long)|price|amount|budget|percentage|cost)\b", q
        ):
            op, field = "lookup", "quantity"
        else:
            op, field = "unparsed", "report"
    return {
        "operation": op,
        "field": field,
        "requests": [
            {
                "text": r,
                "intent": classify(r).name if field == "date" else "UNKNOWN",
                "roles": [KINDS[i] for i in compile_roles(classify(r), False)]
                if field == "date"
                else [],
            }
            for r in refs
        ],
    }


def prepare(old, out):
    folder = out / "typed"
    folder.mkdir()
    files = sorted((old / "input").glob("*.json"))
    assert len(files) == 100
    for p in files:
        raw = json.loads(p.read_text())
        fields = []
        for row in raw["reports"]:
            for f in extract(row["text"]):
                fields.append([row["id"], *f])
        (folder / p.name).write_text(json.dumps(fields))
    plans = {
        p.stem: [parse(q["text"]) for q in json.loads(p.read_text())["questions"]]
        for p in files
    }
    (out / "plans.json").write_text(json.dumps(plans))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
