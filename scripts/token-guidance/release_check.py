"""Offline stale-evidence diagnostic. No streaming or database lock guarantee."""

from collections import Counter
import csv, json, sys
from pathlib import Path
from generate import pair, legal


def validate(draft, rows, day, readable):
    if not readable:
        return "DENIED"
    active = legal(rows, day)
    if len(active) != 1:
        return "CONFLICT" if active else "UNKNOWN"
    if draft.strip() != pair(active[0]):
        return "RETRY"
    return "RELEASE"


def main(out):
    data = json.loads((out / "data.json").read_text())
    histories = data["histories"]
    seen = Counter()
    with (out / "samples.csv").open() as f:
        records = list(csv.DictReader(f))
    for sample in records:
        if sample["mode"] != "vote":
            continue
        i = int(sample["graph"])
        rows = histories[i]
        day = sample["day"]
        draft = sample["output"]
        assert validate(draft, None, day, False) == "DENIED"
        seen["denied"] += 1
        result = validate(draft, rows, day, True)
        answer = data["cases"][int(sample["case"])]["answer"]
        assert (
            result
            == {"conflict": "CONFLICT", "unknown": "UNKNOWN", "status": "RELEASE"}[
                answer["result"]
            ]
        )
        seen[result] += 1
        if result != "RELEASE":
            continue
        # These are counterfactual substitutions, not live concurrent database writes.
        alternate = histories[(i + 1) % len(histories)]
        active = legal(rows, day)[0]
        for name, comparison, want in (
            ("rotated", alternate, "RETRY"),
            ("source_only", [dict(active, source="R9999")], "RETRY"),
            ("withdrawn", [], "UNKNOWN"),
            ("contested", rows + alternate, "CONFLICT"),
            ("order", list(reversed(rows)), "RELEASE"),
        ):
            assert validate(draft, comparison, day, True) == want
            seen[name] += 1
    assert seen == Counter(
        denied=32,
        RELEASE=16,
        UNKNOWN=8,
        CONFLICT=8,
        rotated=16,
        source_only=16,
        withdrawn=16,
        contested=16,
        order=16,
    )
    print(seen)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
