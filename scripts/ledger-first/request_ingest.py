"""Question-blind overlay for reported assertions preceding requests."""

import re
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from fields_ingest import UNSAFE, parse
from joint_diagnostic import spans
from joint_refs import SENTENCE
from leads_luna import write
from measure import save, sha
from reader import load

ASK = r"(?:how|what|when|where|which|who|whose|why|any|should|is|are|was|were|am|do|does|did|can|could|would|will|has|have|had|may|might|please|help me|tell me|remind me|let me know|check whether)\b"
HEAD = re.compile(ASK, re.IGNORECASE)
BOUNDARY = re.compile(
    r"(?:[,:\u2013\u2014]\s*|\s+-\s+|\s+(?:and|but|so)\s+)(?:(?:and|but|so|now|then)\s+)*(?="
    + ASK
    + r")",
    re.IGNORECASE,
)
DOUBT = re.compile(
    r"\b(?:suppose|imagine|hypothetical|assuming|possibly|perhaps|probably|whether|wonder|wondering|think|thought|guess|unsure|sure|say|let.s say|pretend|example|hypothetically|assuming|supposing|what if|might|may|isn.t|don.t|haven.t|hasn.t|wasn.t|wouldn.t|didn.t|should|must|can|cannot)\b|[\"“”]",
    re.IGNORECASE,
)
TRAIL = re.compile(
    r"^(?:(?:is|are|was|were|did|do|does|have|has|had)n['’]t\b|(?:did|do|was|am|have|can|could|would)\s+I\b|(?:right|correct|yes|no)\b)",
    re.IGNORECASE,
)


def route(lo, hi, cut, end, request, declarative, safe):
    if not (lo <= hi <= end and lo < end):
        return "blocked"
    if not request:
        return "plain" if hi == end and cut == end else "blocked"
    if lo < hi <= cut < end and declarative and safe:
        return "mixed"
    return "blocked"


def classify(text, lo, hi):
    raw = text[lo:hi]
    sep = BOUNDARY.search(raw)
    is_request = bool(
        raw.endswith("?")
        or HEAD.match(raw)
        or sep
        and re.match(
            r"(?:please|tell me|remind me|help me|let me know|check whether)\b",
            raw[sep.end() :],
            re.IGNORECASE,
        )
    )
    end = lo + sep.start() if is_request and sep else hi
    cut = lo + sep.end() if is_request and sep else hi
    prefix = text[lo:end].strip()
    ok = bool(
        is_request and sep and not HEAD.match(raw) and not TRAIL.match(text[cut:hi])
    )
    safe = ok and not (UNSAFE.search(prefix) or DOUBT.search(prefix))
    args = parse(prefix) if safe else {}
    declarative = bool(
        args.get("actor") and args["action"] and (args["occurred"] or args["plan"])
    )
    flags = [lo, end, cut, hi, is_request, declarative, bool(safe)]
    return route(*flags), flags


def overlay(text):
    for m in SENTENCE.finditer(text):
        lo = m.start() + len(m[0]) - len(m[0].lstrip())
        hi = m.start() + len(m[0].rstrip())
        if lo >= hi:
            continue
        role, flags = classify(text, lo, hi)
        rows = []
        if role == "mixed":
            for i, j, part in spans(text[lo : flags[1]], "split"):
                a = parse(part)
                if (
                    a["safe"]
                    and a["actor"]
                    and a["action"]
                    and (a["plan"] or a["occurred"])
                ):
                    assert text[lo + i : lo + j] == part and lo + j <= flags[2]
                    rows.append({"lo": lo + i, "hi": lo + j, **a})
        yield role, flags, rows


def ingest(root, fields, lab):
    folder = lab / "roles"
    folder.mkdir(exist_ok=True)
    inventory = []
    patterns = Counter()
    for r in csv_rows(fields / "inventory.csv"):
        scope = r["scope"]
        f = root / "inputs" / (scope + ".json")
        assert sha(f) == r["input_sha"]
        records = {}
        count = Counter()
        raw = load(f)
        for turn, text in raw:
            text = re.sub(r"\s*->->\s*[\d,]+\s*$", "", text)
            for role, flags, rows in overlay(text):
                lo, hi, cut, end, q, d, s = flags
                patterns[
                    lo < hi, hi <= cut, cut < end, hi == end, cut == end, q, d, s, role
                ] += 1
                count[role] += 1
                if role != "plain":
                    records.setdefault(str(turn), []).append([flags, rows])
                count["assertions"] += len(rows)
                count["plans"] += sum(x["plan"] for x in rows)
                count["empty"] += int(role == "mixed" and not rows)
        path = folder / f.name
        write(path, records)
        inventory.append(
            {
                "scope": scope,
                "reports": len(raw),
                **{
                    k: count[k]
                    for k in (
                        "plain",
                        "blocked",
                        "mixed",
                        "assertions",
                        "plans",
                        "empty",
                    )
                },
                "input_sha": r["input_sha"],
                "store_sha": r["store_sha"],
                "roles_sha": sha(path),
            }
        )
    assert len(inventory) == 100
    save(lab / "inventory.csv", inventory)
    write(lab / "patterns.json", [[list(k), v] for k, v in sorted(patterns.items())])
    print(
        {
            k: sum(x[k] for x in inventory)
            for k in inventory[0]
            if isinstance(inventory[0][k], int)
        }
    )


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
