"""Summarize public historical Seattle dispatch fields locally. No event keys in output."""

import csv
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path


def collect(csv_path):
    events = defaultdict(list)
    with csv_path.open() as f:
        rows = list(csv.reader(f))
    assert rows.pop(0) == [
        "cad_event_number",
        "cad_event_original_time_queued",
        "call_sign_dispatch_time",
        "cad_event_arrived_time",
        "initial_call_type",
        "final_call_type",
    ]
    assert 0 < len(rows) < 50000
    for event, q, d, a, initial, final in rows:
        assert event and "2024-01-22" <= q < "2024-01-29"
        times = [datetime.fromisoformat(t) if t else None for t in (q, d, a)]
        events[event].append((*times, initial, final))
    return summarize(events.values())


def summarize(groups):
    stats = defaultdict(int)
    for group in groups:
        stats["rows"] += len(group)
        stats["events"] += 1
        stats["multiple_rows"] += int(len(group) > 1)
        queue, dispatch, arrival, initial, final = [
            set(x) - {None, ""} for x in zip(*group, strict=True)
        ]
        stats["multiple_dispatch_times"] += int(len(dispatch) > 1)
        stats["multiple_queue_times"] += int(len(queue) > 1)
        stats["multiple_arrival_times"] += int(len(arrival) > 1)
        stats["no_arrival"] += int(not arrival)
        stats["no_dispatch"] += int(not dispatch)
        stats["single_initial_and_final"] += int(len(initial) == len(final) == 1)
        stats["different_labels"] += int(
            len(initial) == len(final) == 1 and initial != final
        )
        if arrival and queue:
            stats["arrival_before_queue"] += int(min(arrival) < min(queue))
        if arrival and dispatch:
            stats["arrival_before_any_dispatch"] += int(min(arrival) < min(dispatch))
            stats["some_dispatch_after_arrival"] += int(min(arrival) < max(dispatch))
    return dict(stats)


def paired(rows):
    count = defaultdict(int)
    for _, _, dispatch, first, unit in rows:
        count["rows"] += 1
        if not (dispatch and first and unit):
            count["incomplete"] += 1
            continue
        d, a, u = map(datetime.fromisoformat, (dispatch, first, unit))
        count["complete"] += 1
        count["before_dispatch_event_clock"] += int(a < d)
        count["before_dispatch_unit_clock"] += int(u < d)
        count["only_event_clock_flags"] += int(a < d <= u)
        count["only_unit_clock_flags"] += int(u < d <= a)
        count["both_clocks_flag"] += int(max(u, a) < d)
    return dict(count)


def unit_check(folder):
    with (folder / "units.csv").open() as stream:
        rows = list(csv.reader(stream))
    assert rows.pop(0) == [
        "cad_event_number",
        "cad_event_original_time_queued",
        "call_sign_dispatch_time",
        "cad_event_arrived_time",
        "call_sign_at_scene_time",
    ]
    with (folder / "calls.csv").open() as stream:
        base = list(csv.reader(stream))[1:]
    assert sorted(r[:4] for r in rows) == sorted(r[:4] for r in base)
    return paired(rows)


def audit(folder, out):
    html = (folder / "sir.html").read_text()
    paragraphs = re.findall(r'<p class="wp-block-paragraph">(.*?)</p>', html, re.DOTALL)
    assert paragraphs
    summary = {
        "sha256": {
            name: sha256((folder / name).read_bytes()).hexdigest()
            for name in ("calls.csv", "sir.html", "meta.json", "units.csv")
        },
        "unit_check": unit_check(folder),
        "dispatch": collect(folder / "calls.csv"),
        "narratives": {
            "headers": sum(bool(re.match(r"<strong>#2024-", p)) for p in paragraphs),
            "time_markers": sum(
                len(re.findall(r"\b(?:[01]\d|2[0-3])[0-5]\d hours\b", p))
                for p in paragraphs
            ),
        },
    }
    (out / "dispatch.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
