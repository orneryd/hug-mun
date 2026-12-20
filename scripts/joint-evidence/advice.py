"""Local reviewer of hypothetical proposals, isolated from graph authority."""

import os
import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save, sha
from reader import load

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "constraint-ingest"))
import trial


def run(out, folder, model):
    archive = out / "vehiclesRun"
    os.environ.update(
        GROUP_RUN=str(archive),
        TRAVEL_REVIEW="1",
        TRAVEL_REVIEWER="saved" if model.suffix == ".csv" else "qwen3-0.6b",
    )
    os.environ.pop("TRAVEL_CORES", None)
    os.environ.pop("TRAVEL_SNAPSHOT", None)
    if model.suffix == ".csv":
        os.environ["TRAVEL_CORES"] = str(out / "cores.csv")
        os.environ["TRAVEL_SNAPSHOT"] = str(folder / "database")
    if model.suffix != ".csv":
        assert (
            sha(model)
            == "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a"
        )
    readings = {
        x["id"]: x
        for p in load(archive / "revisions.json")["revisions"]
        if p["change"] == "receipt"
        for x in p["members"]
    }
    reports = []
    for j, row in enumerate(csv_rows(out / "scenarios.csv"), 1):
        if row["status"] == "FEASIBLE":
            continue
        m = readings[row["report"]]
        d = int(row["minutes"])
        assert m["received"] <= int(row["cut"]) and m["hi"] + d <= m["received"]
        reports.append(
            {
                "id": f"case{j}",
                "report": m["id"],
                "stage": row["stage"],
                "place": row["place"],
                "lo": m["lo"] + d,
                "hi": m["hi"] + d,
                "cut": int(row["cut"]),
                "error": row["status"],
                "histories": int(row["rejoined"]),
            }
        )
    trial.PROMPT = """Review a proposed correction to a fictional vehicle report. NO_FEASIBLE_HISTORY means that no possible route satisfies the evidence after the change. Recommend HOLD when the timeline is impossible or the evidence is unclear. Recommend DUPLICATE for an identical account or CORRECT for a supported correction compatible with a possible route. Choose one label. /no_think"""
    results = trial.trial(
        Path(__file__).with_name("travel.sh").resolve(), folder, model, False, reports
    )
    assert len(results) == len(reports) and all(
        r["decision"] == "HELD" and r["members"] == 675 for r in results
    )
    stats = Counter((r["stage"], r["advice"]) for r in results)
    save(
        folder / "summary.csv",
        [{"stage": k, "advice": v, "held": n} for (k, v), n in sorted(stats.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
