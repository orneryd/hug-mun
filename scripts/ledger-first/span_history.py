"""Check whether existing entity timelines can supply the marked anchor."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save
from reader import digest, load


def topics(events, turn, source, marker):
    found = set()
    if source.count(marker) != 1:
        return found
    pos = source.index(marker)
    for e in events.get(turn, []):
        if e["offset"] <= pos and pos + len(marker) <= e["stop"]:
            assert source[e["offset"] : e["stop"]] == e["quote"]
            found.add(e["occurred"])
    return found


def check(folder, lab):
    last = None
    rows = []
    for r, c in zip(csv_rows(lab / "extraction.csv"), load(lab / "claims.json")):
        if not r["group"].startswith("beam"):
            continue
        scope = r["scope"]
        if scope != last:
            doc = load(folder / (scope + ".json"))
            assert doc["scope"] == scope
            events = {m["turn"]: m["events"] for m in doc["messages"]}
            reports = doc["reports"]
            last = scope
        i, j = int(r["previous"]), int(r["turn"])
        a, b = c["dateQuote"], c["durationQuote"]
        dates = topics(events, i, a["source"], a["marker"])
        spans = topics(events, j, b["source"], b["marker"])
        both = dates & spans
        history = [
            x for x in reports if x["recorded"] <= j and x["subject"] in dates | spans
        ]
        match = [
            x
            for x in history
            if x["subject"] in both and x["since"] == c["axis"]["span"]["day"]
        ]
        rows.append(
            {
                "scope": scope,
                "turn": j,
                "prior": i,
                "day_event": int(bool(dates)),
                "duration_event": int(bool(spans)),
                "both_events": int(bool(dates and spans)),
                "same_topic": int(len(dates) == len(spans) == len(both) == 1),
                "existing": int(bool(history)),
                "earlier": int(any(x["recorded"] < j for x in history)),
                "earlier_match": int(any(x["recorded"] < j for x in match)),
                "same_day": int(bool(match)),
                "history_hash": digest(history),
            }
        )
    assert len(rows) == 113
    save(lab / "history.csv", rows)
    print(Counter({k: sum(x[k] for x in rows) for k in list(rows[0])[3:-1]}))


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
