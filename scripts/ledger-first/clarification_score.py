"""Open labels after checking the prediction manifest."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from claim_links_score import score
from clauses import csv_rows
from measure import save
from origin_trial import ARMS


class Evaluation:
    study = "temporal-clarification"
    arms = ARMS

    @staticmethod
    def diagnostics(s, notes, lab, prior, decisions, metrics):
        out = lab / "output"
        keys = {
            r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
        }
        totals = defaultdict(Counter)
        for file in ("distinct", "delayed"):
            for r in csv_rows(out / (file + ".csv")):
                if r.get("view", "original") != "original":
                    continue
                key = keys[r["report"]]
                if key["id"] != key["origin"]:
                    continue
                c = totals[r["cut"], r["arm"]]
                c["n"] += 1
                c["split"] += int(r.get("split", 0))
                c["withheld"] += r["answer"] == "0"
                c[
                    "correct"
                    if key["entity"] == "v" + r["answer"]
                    else "wrong"
                    if int(r["answer"])
                    else r["reason"]
                ] += 1
        assert len(totals) == 8 and all(c["n"] == 18 for c in totals.values())
        fields = [
            "n",
            "split",
            "correct",
            "wrong",
            "ambiguous",
            "conflict",
            "unknown",
            "withheld",
        ]
        save(
            out / "reports.csv",
            [
                dict(cut=cut, arm=a, **{k: c[k] for k in fields})
                for (cut, a), c in totals.items()
            ],
        )
        counts = defaultdict(Counter)
        for r in csv_rows(out / "groups.csv"):
            a = r["arm"]
            key = r["name"] + r["side"]
            if key not in metrics[a, "day"] or not int(r["ambiguous"]):
                continue
            c = counts[a]
            c["ambiguous"] += 1
            c["merged"] += int(r["merged"])
            c["verified"] += int(decisions[r["name"], a, r["side"]]["verified"])
            c["matches"] += metrics[a, "checked_day"][key]
        assert all(c["ambiguous"] == 17 for c in counts.values())
        save(out / "ambiguous.csv", [dict(arm=a, **c) for a, c in counts.items()])


if __name__ == "__main__":
    s, notes, lab, prior = map(Path, sys.argv[1:])
    score(s, notes, lab, prior / "prior/prior/prior/prior", experiment=Evaluation())
