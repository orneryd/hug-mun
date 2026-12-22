"""Diagnostic only. Never import this file in the reader."""

import ast
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from inventory import addresses
from measure import save
from read_review import snapshot

STAMP = r"(?:\d{4}-\d\d-\d\d|[a-z]+\s+\d{1,2},\s+\d{4})"
INTERVAL = re.compile(
    rf"\b(?:from|between)\s+({STAMP})\s+(?:to|and)\s+({STAMP})\b", re.IGNORECASE
)


def calendar(text):
    match = INTERVAL.search(text)
    if not match:
        return False

    def parse(value):
        if value[0].isdigit():
            return date.fromisoformat(value)
        return datetime.strptime(value, "%B %d, %Y").date()

    try:
        return parse(match[1]) <= parse(match[2])
    except ValueError:
        return False


def audit(s, out):
    totals = defaultdict(Counter)
    whole = defaultdict(Counter)
    for name, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        pos = {k: i for i, k in enumerate(docs)}
        reader, _, parents, _, _, _ = snapshot(s, name, ts)
        tagged = {reader.episode[k] for k in reader.keys if docs[k].get("time_anchor")}
        with np.load(out / "rows" / (name + ".npz")) as f:
            data = dict(f)
        for i, (cat, q) in enumerate(
            (cat, q) for cat, qs in ast.literal_eval(meta).items() for q in qs
        ):
            for arm in ("resume", "both", "sessions", "shifted"):
                whole[arm].update(
                    n=1,
                    whole=int(data[arm][i].all()),
                    changed=int(not np.array_equal(data[arm][i], data["resume"][i])),
                )
            raw = q.get("source_chat_ids")
            if sources(raw, ix)[0] not in ("valid", "nonuser") or not flatten(raw):
                continue
            ids = {ix[j][0] for j in flatten(raw)}
            interval = calendar(q["question"])
            old, main, other, shift = (
                {k for k in ids if not data[a][i, pos[k]]}
                for a in ("resume", "both", "sessions", "shifted")
            )
            for panel in ("full", cat):
                totals[panel, "calendar" if interval else "other"].update(
                    n=1,
                    explicit=int(data["kind"][i] == "explicit"),
                    missing_before=int(bool(old)),
                    missing_after=int(bool(main)),
                    missing_ids=len(main),
                    direct_tag=sum(bool(docs[k].get("time_anchor")) for k in main),
                    episode_tag=sum(
                        reader.episode[parents.get(k, k)] in tagged for k in main
                    ),
                    main_only=int(not main and bool(other)),
                    sessions_only=int(not other and bool(main)),
                    shifted_only=int(not shift and bool(main)),
                    both_win=int(bool(old) and not other and not main),
                    combined_still_missing=int(bool(main & other)),
                    all_sources=len(ids),
                )
    save(
        out / "calendar.csv",
        [dict(panel=p, range=r, **v) for (p, r), v in sorted(totals.items())],
    )
    save(out / "whole.csv", [dict(arm=a, **v) for a, v in whole.items()])


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
