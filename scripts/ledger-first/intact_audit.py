"""Post-hoc attribution of misses with the prior two-speaker policy."""

import sys
from pathlib import Path

from clauses import csv_rows
from guided_events import STUDY as PRIOR
from guided_replies import sentences
from guided_reply_score import coverage
from identity_slots_dates import verify
from measure import save


def diagnose(docs, refs, visible, assistant):
    users = {x for x in refs if x.startswith("u")}
    replies = refs - users
    assert replies and all(a.startswith("a") for a in replies)
    lost = users - visible
    missing = replies - assistant
    parent_missing = 0
    unusable = 0
    minimum = 0
    for a in replies:
        key = f"u{int(a[1:]) - 1}"
        if key not in docs or not docs[key][3]:
            unusable += 1
            continue
        text = docs[key][3]
        spans = sentences(text)
        if not spans:
            unusable += 1
            continue
        parent_missing += int(key not in visible)
        minimum += min(b - start for start, b, _ in spans) + len(
            f"[assistant {a} replying to {key}] \n"
        )
    reason = (
        "user"
        if lost
        else "format"
        if unusable
        else "parent"
        if parent_missing
        else "minimum"
        if minimum > 8000
        else "packing"
        if missing
        else "complete"
    )
    assert (reason == "complete") == (refs <= visible | assistant)
    return {
        "users": len(users),
        "replies": len(replies),
        "lost_users": len(lost),
        "lost_replies": len(missing),
        "unusable": unusable,
        "missing_parents": parent_missing,
        "min_chars": minimum if not unusable else "",
        "first_gap": reason,
    }


def audit(s, notes, old, out):
    verify(notes, old, "seal.csv", PRIOR + "/replies")
    details = []

    def add(name, category, docs, refs, visible, assistant, method, _q, _extra):
        if method != "paired":
            return
        details.append(
            {
                "name": name,
                "category": category,
                **diagnose(docs, refs, visible, assistant),
            }
        )

    replay = coverage(s, old, audit=add)
    baseline = csv_rows(notes / PRIOR / "replies/role-cases.csv")
    for new, prev in zip(replay, baseline, strict=True):
        assert {k: str(v) for k, v in new.items()} == prev
    assert len(details) == 289
    save(out / "mixed.csv", details)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
