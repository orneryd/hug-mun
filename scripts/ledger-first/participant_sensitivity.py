"""Exposed grammar sensitivity and source-only descriptive links. No label input."""

import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from clauses import csv_rows
from event_spelling import fold
from measure import save, sha
from participant_roles import Role, extract, request, revision
from participant_trial import run
from reader import load
from speech_roles import project


def explicit(text):
    s = re.sub(r"\bi first\b", "i", text, flags=re.IGNORECASE)
    found = request(s)
    if not found:
        return None
    name, k = found
    if name == "i" or re.search(
        rf"\b(?:when|after|before|by)\s+{re.escape(name)}\b", s, re.IGNORECASE
    ):
        return name, k
    return None


def descriptor(span):
    before = fold(span).split("TARGET")[0]
    # No ID inference. Retain only same-scope cases sharing activity words and a named anchor.
    m = re.search(
        r"\b(at|with|in)\s+([A-Z][\w'’-]*(?:\s+[\w'’-]+){0,3}?)\s+(?:on|for)\s*$",
        before,
    )
    if not m:
        return None
    prefix = re.sub(r"\bto (?:attend|join|go to)\s*$", "", before[: m.start()])
    words = re.findall(r"\b[\w'-]+\b", prefix.casefold())
    ignore = {
        "the",
        "a",
        "an",
        "my",
        "to",
        "host",
        "attend",
        "meeting's",
        "i",
        "have",
        "got",
        "our",
        "for",
    }
    topic = []
    for word in reversed(words):
        if word in ignore or word.endswith("'s") or len(topic) == 2:
            break
        topic.append(word)
    if topic:
        return (tuple(topic), m[1], m[2].casefold())
    return None


def audit(base, out):
    groups = defaultdict(list)
    counts = Counter()
    for r in load(base / "records.json"):
        span, methods, *_ = project(r)
        accepted = bool(methods["agreement"])
        cue = bool(
            re.search(
                r"\b(?:reschedul\w*|postpon\w*|moved|chang\w*|delay\w*|cancell?\w*)\b",
                span,
                re.IGNORECASE,
            )
        )
        counts["all"] += 1
        counts["change_word"] += cue
        counts["revision"] += revision(span)
        counts["accepted_change_word"] += accepted and cue
        counts["accepted_revision"] += accepted and revision(span)
        desc = descriptor(span)
        if accepted and desc:
            counts["with_descriptor"] += 1
            tags = " ".join(sorted({Role(k).name.lower() for _, k, _ in extract(span)}))
            groups[r["scope"], desc].append((r, tags))
    details = []
    for group in groups.values():
        for (a, ra), (b, rb) in combinations(group, 2):
            same = (a["month"], a["day"]) == (b["month"], b["day"])
            full = bool(a["year"] and b["year"])
            details.append(
                {
                    "a": a["uid"],
                    "b": b["uid"],
                    "roles_a": ra,
                    "roles_b": rb,
                    "same_month_day": int(same),
                    "both_years": int(full),
                    "change": "unresolved",
                }
            )
    counts["linked_pairs"] = len(details)
    save(out / "cue_counts.csv", [dict(sorted(counts.items()))])
    if details:
        save(out / "provisional.csv", details)
    else:
        (out / "provisional.csv").write_text(
            "a,b,roles_a,roles_b,same_month_day,both_years,change\n"
        )


if __name__ == "__main__":
    base, sn, prev, gn, qi, old, lab = map(Path, sys.argv[1:])
    run(base, sn, prev, gn, qi, old, lab, parse=explicit)
    out = lab / "output"
    audit(base, out)
    save(
        out / "frozen.csv",
        csv_rows(out / "frozen.csv")
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in ("cue_counts.csv", "provisional.csv")
        ],
    )
