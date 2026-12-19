"""Paired links and calendar outcomes on the same questions as the frozen individual run."""

import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from frame_score import interval
from measure import save, sha


def keyed(path, *names):
    rows = csv_rows(path)
    result = {tuple(x[k] for k in names): x for x in rows}
    assert len(result) == len(rows)
    return result


def compare(rn, lab):
    out = lab / "output"
    folders = {"individual": rn, "numbered": out, "literal": lab / "literal/output"}
    compare_folders(folders, out, "individual")


def compare_folders(folders, out, baseline):
    panel = {k: keyed(v / "pairs.csv", "name") for k, v in folders.items()}
    days = {
        k: keyed(v / "duration-positions.csv", "view", "name")
        for k, v in folders.items()
    }
    summary = []
    comparisons = []
    diagnostic = []
    for method, path in folders.items():
        assert panel[method].keys() == panel[baseline].keys()
        assert days[method].keys() == days[baseline].keys()
        assert all(
            v["plain"] == panel[baseline][key]["plain"]
            for key, v in panel[method].items()
        )
        if method != baseline:
            for r in csv_rows(path / "manifest.csv"):
                assert sha(path.parent / r["file"]) == r["sha256"]
        rows = keyed(path / "scores.csv", "arm")
        for arm in ("plain", "prior", "constrained"):
            diffs = defaultdict(lambda: [0, 0])
            won = lost = 0
            for key, r in panel[method].items():
                delta = int(r[arm]) - int(panel[baseline][key][arm])
                won += int(delta > 0)
                lost += int(delta < 0)
                scope = key[0].rsplit("-", 1)[0]
                diffs[scope][0] += delta
                diffs[scope][1] += 1
            lo, hi = interval(diffs)
            result = rows[arm,]
            assert int(result["both_source_day"]) == sum(
                int(r[arm]) for r in panel[method].values()
            )
            summary.append(
                {
                    "method": method,
                    "arm": arm,
                    "pairs": result["both_source_day"],
                    f"won_vs_{baseline}": won,
                    f"lost_vs_{baseline}": lost,
                    "low_pp": lo,
                    "high_pp": hi,
                }
            )
        coverage = csv_rows(path / "ceiling.csv")[0]
        repeats = csv_rows(path / "recovery.csv")[0]
        claims = csv_rows(path / "projection.csv")[0]
        diagnostic.append(
            {
                "method": method,
                "repeated_cues": repeats["repeated_cues"],
                "claims": claims["beam_claims"],
                "anchors": claims["beam_anchors"],
                "multi_role": claims["multiple_roles"],
                "raw_pairs": coverage["raw_pair"],
                "checked_pairs": coverage["guarded_pair"],
            }
        )
    for view in ("original", "corrected-v1"):
        subset = []
        for key, r in days[baseline].items():
            if key[0] != view or not r["target_days"]:
                continue
            assert all(
                rows[key]["target_days"] == r["target_days"] for rows in days.values()
            )
            if all(
                rows[key][arm]
                for rows in days.values()
                for arm in ("plain", "prior", "constrained")
            ):
                subset.append(key)
        for method, rows in days.items():
            comparisons.append(
                {
                    "view": view,
                    "method": method,
                    "common": len(subset),
                    **{
                        a: sum(
                            rows[key][a] == rows[key]["target_days"] for key in subset
                        )
                        for a in ("plain", "prior", "constrained")
                    },
                }
            )
    save(out / "paired.csv", summary)
    save(out / "calendar.csv", comparisons)
    save(out / "diagnostic.csv", diagnostic)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
