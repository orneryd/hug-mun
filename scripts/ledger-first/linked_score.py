"""Join only stored decisions and ordered ranks with reference labels."""

import sys
from collections import Counter
from pathlib import Path

from answer_score import score
from attach_score import compatible, reference
from clauses import csv_rows
from linked_trial import MODES
from measure import save
from reader import load
from resolve_audit import labels
from speech_calendar import audit


def run(b, gn, base, out):
    from measure import sha

    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    score(b, gn, base, out)
    audit(b, base, out)
    records = {r["uid"]: r for r in load(base / "records.json")}
    targets = {
        name: (groups, reference(q)) for name, q, _, groups in labels(b) if groups
    }
    summary = []
    rows = csv_rows(out / "rank.csv")
    for row, extra in zip(rows, csv_rows(out / "directed.csv"), strict=True):
        assert all(row[k] == extra[k] for k in ("name", "side"))
        row.update(extra)
    for method, control in zip(
        (*MODES, "directed"),
        ["seven", "seven", "shared", "initial", "shared", "literal", "shared"],
        strict=True,
    ):
        c = Counter()
        hits = Counter()
        for r in rows:
            name = r["name"]
            if name not in targets:
                continue
            j = "AB".index(r["side"])
            sources, dates = targets[name]

            def check(k, r=r, sources=sources, j=j, dates=dates):
                x = records.get(int(r[k]))
                ok = bool(x and x["turn"] in sources[j])
                return ok, bool(
                    ok and compatible([x["year"], x["month"], x["day"]], dates[j])
                )

            prior, _ = check(control)
            source, match = check(method)
            c["selected"] += int(r[method]) != 0
            c["matched"] += match
            c["source"] += source
            hits[name] += source
            c["changed"] += r[method] != r[control]
            c["gain"] += source and not prior
            c["loss"] += prior and not source
        summary.append(
            {
                "method": method,
                "versus": control,
                "mapped": len(targets) * 2,
                **dict(c),
                "both_sources": sum(v == 2 for v in hits.values()),
            }
        )
    save(out / "rank-score.csv", summary)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
