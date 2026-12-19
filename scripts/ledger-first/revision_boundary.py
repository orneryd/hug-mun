"""Exploratory post-score audit. Never modify the trial's stored windows or decisions."""

import re
import sys
from pathlib import Path

from measure import save
from reader import load
from speech_roles import project

TITLE = re.compile(r"\b(Dr|Mr|Mrs|Ms|Prof|Rev|Sr|Jr) \. (?=[A-Z])")


def audit(records):
    for r in records:
        window = r["window"]
        folded = TITLE.sub(r"\1. ", window)
        if window == folded:
            continue
        before, old, _, _ = project(r)
        after, new, _, _ = project(r | {"window": folded})
        yield {
            "uid": r["uid"],
            "additional_tokens": len(after.split())
            - len(TITLE.sub(r"\1. ", before).split()),
            "first_before": int("first" in before.lower().split()),
            "first_after": int("first" in after.lower().split()),
            "role_before": next(iter(old["agreement"]), 0),
            "role_after": next(iter(new["agreement"]), 0),
        }


if __name__ == "__main__":
    save(Path(sys.argv[2]), list(audit(load(Path(sys.argv[1]) / "records.json"))))
