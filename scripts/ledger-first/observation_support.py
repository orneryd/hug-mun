"""Post hoc source-only coverage scan across full user turns and all date mentions."""

import re
import sys
from collections import Counter
from pathlib import Path

from clock_dates import STAMP, civil
from epoch_ingest import PERIOD
from measure import save, sha
from reader import load

COUNT = re.compile(
    r"\b(?:inclusiv(?:e|ely)|exclusiv(?:e|ely)|(?:the )?(?:start|end) of (?:the )?day|midnight|00:00|23:59|ending at the start of)\b",
    re.IGNORECASE,
)
END = re.compile(
    r"\b(?:finish(?:ed|ing)?|complet(?:e|ed|ing)|end(?:ed|ing)?|until|through|last day|stopped)\b",
    re.IGNORECASE,
)
# Two explicit full dates and a range construction are a separate possible route.
RANGE = re.compile(
    r"\b(?:from|between)\s+"
    + STAMP.pattern
    + r"\s+(?:to|and|through|until)\s+"
    + STAMP.pattern,
    re.IGNORECASE,
)


def scan(base, lab):
    rows = []
    for path in sorted((base / "inputs").glob("*-??.json")):
        counts = Counter()
        for turn, text in load(path):
            counts["reports"] += 1
            dates = []
            for match in STAMP.finditer(text):
                try:
                    civil(match[0])
                except ValueError:
                    continue
                dates.append(match)
            counts["dated"] += bool(dates)
            counts["multi_date"] += len(dates) > 1
            counts["range_words"] += len(dates) > 1 and bool(RANGE.search(text))
            durations = list(PERIOD.finditer(text))
            counts["duration"] += bool(durations)
            counts["both"] += bool(dates and durations)
            counts["all_pairs"] += len(dates) * len(durations)
            if not dates or not durations:
                continue
            counts["end_word"] += bool(END.search(text))
            counts["count_word"] += bool(COUNT.search(text))
            counts["end_and_count"] += bool(END.search(text) and COUNT.search(text))
        rows.append(
            {
                "scope": path.stem,
                "sha256": sha(path),
                **{
                    k: counts[k]
                    for k in (
                        "reports",
                        "dated",
                        "multi_date",
                        "range_words",
                        "duration",
                        "both",
                        "all_pairs",
                        "end_word",
                        "count_word",
                        "end_and_count",
                    )
                },
            }
        )
    assert len(rows) == 100
    save(lab / "support.csv", rows)
    print({k: sum(x[k] for x in rows) for k in list(rows[0])[2:]})


if __name__ == "__main__":
    scan(*map(Path, sys.argv[1:]))
