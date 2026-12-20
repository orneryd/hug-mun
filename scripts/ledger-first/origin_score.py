"""Use the origin and rubric keys only after the prediction seal matches."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from claim_links_score import score
from clauses import csv_rows
from competing_audit import interval
from measure import save
from origin_trial import ARMS


class Evaluation:
    arms = ARMS
    study = "temporal-origin-intersection"

    @staticmethod
    def diagnostics(s, notes, lab, prior, decisions, metrics):
        out = lab / "output"
        keys = {
            r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        }
        groups = defaultdict(Counter)
        for r in csv_rows(out / "intersections.csv"):
            k = keys[r["report"]]
            if k["id"] != k["origin"]:
                continue
            c = groups[r["view"], r["cut"], r["arm"]]
            c["n"] += 1
            c["linked"] += bool(r["peers"])
            c["mixed"] += any(
                keys[x]["entity"] != k["entity"] for x in r["peers"].split()
            )
            c["excluded"] += (
                r["reason"] != "unknown" and k["entity"][1:] not in r["options"].split()
            )
            c["withheld"] += r["answer"] == "0"
            c[
                "correct"
                if "v" + r["answer"] == k["entity"]
                else "wrong"
                if int(r["answer"])
                else r["reason"]
            ] += 1
        fields = [
            "n",
            "linked",
            "mixed",
            "correct",
            "wrong",
            "ambiguous",
            "conflict",
            "unknown",
            "withheld",
            "excluded",
        ]
        assert len(groups) == 24 and all(
            c["n"] == {"original": 18, "site": 16, "clock": 3}[v]
            for (v, _, _), c in groups.items()
        )
        save(
            out / "routes-summary.csv",
            [
                {"view": v, "cut": t, "arm": a, **{k: c[k] for k in fields}}
                for (v, t, a), c in groups.items()
            ],
        )
        totals = defaultdict(Counter)
        resolved = defaultdict(dict)
        for r in csv_rows(out / "origins.csv"):
            a = r["arm"]
            key = r["name"] + r["side"]
            if key not in metrics[a, "day"]:
                continue
            c = totals[a]
            c["n"] += 1
            for field in ("ambiguous", "eligible", "resolved"):
                c[field] += int(r[field])
            c["other_turn"] += int(r["peer_turns"]) > 0
            c["used"] += int(r["distinct"]) > 0
            c["narrowed"] += int(r["after"]) < int(r["before"])
            c["conflict"] += int(r["before"]) > 0 and int(r["after"]) == 0
            resolved[a][key] = int(r["resolved"]) * metrics[a, "day"][key]
            c["resolved_match"] += resolved[a][key]
        save(out / "beam-origins.csv", [{"arm": a, **c} for a, c in totals.items()])
        save(
            out / "resolution-pairs.csv",
            [{"arm": a, **interval(resolved["prior"], resolved[a])} for a in ARMS[1:]],
        )


if __name__ == "__main__":
    s, notes, lab, prior = map(Path, sys.argv[1:])
    score(s, notes, lab, prior / "prior/prior/prior", experiment=Evaluation())
