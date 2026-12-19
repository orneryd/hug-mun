"""Score endpoint selections and separately inspect previously untyped leads."""

import sys
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from measure import save, sha
from participant_score import evaluate
from reader import load
from resolve_audit import labels


def run(b, gn, base, lab):
    out = lab / "output"
    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    control = lab / "control"
    evidence = control / "participants/output"
    revisions = {r["uid"] for r in csv_rows(control / "output/revisions.csv")}
    known = {r["uid"] for r in csv_rows(evidence / "links.csv")} | revisions
    phrases = csv_rows(out / "phrases.csv")
    uids = {r["uid"] for r in phrases}
    evaluate(
        b,
        gn,
        base,
        out,
        evidence=evidence,
        added_plans=sorted(revisions | (uids - known)),
    )
    trace = csv_rows(out / "trace.csv")
    rec = {r["uid"]: r for r in load(base / "records.json")}
    refs = {name: (groups, reference(q)) for name, q, _, groups in labels(b) if groups}
    summary = []
    leads = []
    for mode in ("raw", "titles"):
        claims = [r for r in phrases if r["method"] == mode]
        for arm in ("plain", "prior", "constrained"):
            rows = [r for r in trace if r["method"] == mode and r["arm"] == arm]
            selected = [
                r
                for r in rows
                if r["lead"] == "1"
                and r["uid"] not in known
                and r["selected_before"] == "0"
            ]
            matched = 0
            related = 0
            for r in selected:
                j = "AB".index(r["side"])
                source = day = ""
                if r["name"] in refs:
                    x = rec[int(r["uid"])]
                    groups, dates = refs[r["name"]]
                    source = int(x["turn"] in groups[j])
                    day = int(
                        compatible([x[k] for k in ("year", "month", "day")], dates[j])
                    )
                leads.append(r | {"source": source, "day": day})
                if int(r["context"]):
                    related += 1
                    matched += int(source == day == 1)
            summary.append(
                {
                    "method": mode,
                    "arm": arm,
                    "phrases": len(claims),
                    "new": sum(r["uid"] not in known for r in claims),
                    "ordinal": sum(int(r["ordinal"]) for r in claims),
                    "full_year": sum(int(r["year"]) for r in claims),
                    "appearances": len(rows),
                    "new_leads": len(selected),
                    "related": related,
                    "matching_related": matched,
                    "offered_leads": sum(int(r["offered"]) for r in selected),
                }
            )
    save(out / "summary.csv", summary)
    save(out / "leads.csv", leads)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
