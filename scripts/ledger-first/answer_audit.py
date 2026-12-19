"""Post-score attrition. The labels here never reach the gate."""

import sys
from collections import Counter
from pathlib import Path

from answer_passages import clause, roles
from attach_infer import contexts
from clauses import csv_rows
from group_compare import keyed
from measure import save, sha
from reader import load
from role_rules import CLASS


def audit(base, out, an, rn):
    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    records = {x["uid"]: x for x in load(base / "records.json")}
    pairs = keyed(base / "output/pairs.csv", "name")
    day = keyed(base / "output/duration-positions.csv", "view", "name")
    alignment = []
    for (view, name), sample in day.items():
        if sample["target_days"] and sample["prior"]:
            alignment.append(
                {
                    "view": view,
                    "name": name,
                    "day_equal": int(sample["target_days"] == sample["prior"]),
                    "both_sources_and_dates": pairs.get((name,), {}).get("prior", ""),
                }
            )
    save(out / "arithmetic.csv", alignment)
    rows = []
    for r in csv_rows(out / "decisions.csv"):
        if r["arm"] != "prior" or r["method"] != "explicit":
            continue
        n = r["name"]
        hit = pairs.get((n,), {}).get("prior") == "1"
        comparable = bool(
            day["original", n]["prior"] and day["original", n]["target_days"]
        )
        if not hit and not comparable:
            continue
        for side in "AB":
            x = records[int(r["lead" + side])]
            rows.append(
                {
                    "name": n,
                    "side": side,
                    "retrieved": int(hit),
                    "comparable": int(comparable),
                    "year": int(bool(x["year"])),
                    "provisional": int(bool(x["prior"])),
                    "stored": int(bool(x["attached"])),
                    "second_date": int("OTHER" in x["window"].split()),
                    "question": int("?" in x["window"]),
                    "clause": int(bool(clause(x["window"]))),
                    "result": r["stage" + side],
                }
            )
    save(out / "attrition.csv", rows)
    summary = []
    for subset in ("retrieved", "comparable"):
        selected = [x for x in rows if x[subset]]
        outrow = {"subset": subset, "endpoints": len(selected)}
        for k in ("year", "provisional", "stored", "clause", "second_date", "question"):
            outrow[k] = sum(x[k] for x in selected)
        # These counts partition only no_role, other reasons are in stages.csv.
        reject = [x for x in selected if x["result"] == "no_role"]
        outrow["no_role"] = len(reject)
        outrow["never_joined"] = sum(not x["provisional"] for x in reject)
        outrow["dropped_before_read"] = sum(
            x["provisional"] and not x["stored"] for x in reject
        )
        outrow["filtered_at_read"] = sum(x["stored"] for x in reject)
        summary.append(outrow)
    save(out / "losses.csv", summary)
    examples = csv_rows(base / "output/examples.csv")
    results = []
    for panel, path in (
        ("control", an / "controls.json"),
        ("extra", rn / "extra.json"),
    ):
        for method in ("stored", "explicit"):
            counts = Counter()
            for i, (text, targets) in enumerate(load(path), 1):
                for (stamp, words), want in zip(contexts(text), targets, strict=True):
                    selected = [
                        x
                        for x in examples
                        if x["set"] == panel
                        and int(x["case"]) == i
                        and int(x["offset"]) == stamp[0]
                    ]
                    assert len(selected) == 2
                    j = words.index("TARGET")
                    rec = {
                        "window": " ".join(words[max(j - 14, 0) : j + 15]),
                        "attached": " / ".join(x["guarded"] for x in selected),
                    }
                    observed = any(
                        CLASS[k] == "O" for k in roles(rec, method == "explicit")
                    )
                    gold = "O" in want.split("|")[0]
                    counts["mentions"] += 1
                    counts["observations"] += gold
                    counts["kept"] += observed and gold
                    counts["false"] += observed and not gold
            results.append({"panel": panel, "method": method, **counts})
    save(out / "controls.csv", results)


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
