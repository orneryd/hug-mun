"""Score frozen policies, including losses away from the rejected subset."""

import sys
from collections import defaultdict
from pathlib import Path

from claim_links_score import first, score
from clauses import csv_rows
from competing_audit import interval
from measure import save
from qualifier_scope import ARMS


class Evaluation:
    study = "temporal-qualifier-scope"
    arms = ARMS

    @staticmethod
    def diagnostics(s, notes, lab, prior, decisions, metrics):
        out = lab / "output"
        cases = csv_rows(out / "cohort.csv")
        changes = []
        values = defaultdict(dict)
        for case in cases:
            n, k = case["name"], case["side"]
            key = n + k
            if key not in metrics["prior", "day"]:
                continue
            old = decisions[n, "prior", k]["eligible"]
            for arm in ARMS:
                r = decisions[n, arm, k]
                match = metrics[arm, "day"][key]
                fields = r["eligible"].split()
                requested = r["wanted"] in fields
                groups = ["all"]
                if int(case["blocked"]):
                    assert not old
                    groups.append("blocked")
                for group in groups:
                    for measure, flag in {
                        "day": match,
                        "eligible": bool(fields),
                        "eligible_day": bool(fields) and match,
                        "requested": requested,
                        "requested_day": requested and match,
                        "occurrence": "1" in fields,
                        "verified": int(r["verified"]),
                    }.items():
                        values[group, arm, measure][key] = int(flag)
                if r["eligible"] != old:
                    changes.append(
                        {
                            **case,
                            "arm": arm,
                            "match": match,
                            "wanted": r["wanted"],
                            "before": old,
                            "after": r["eligible"],
                            "gate": first(r),
                        }
                    )
        assert (
            len(values["blocked", "prior", "day"]) == 102
            and sum(values["blocked", "prior", "day"].values()) == 41
        )
        save(out / "changes.csv", changes)
        save(
            out / "comparison.csv",
            [
                {
                    "split": g,
                    "arm": a,
                    "metric": m,
                    "before": sum(values[g, "prior", m].values()),
                    "after": sum(v.values()),
                    **interval(values[g, "prior", m], v),
                }
                for (g, a, m), v in values.items()
                if a != "prior"
            ],
        )
        old = csv_rows(notes / "temporal-claim-links/fragment/sightings.csv")
        current = csv_rows(out / "sightings.csv")
        fields = ["place", "pattern", "options", "reason", "answer"]
        diff = []
        for l, r in zip(old, current, strict=True):
            tag = {k: r[k] for k in ("report", "cut", "arm")}
            assert all(l[k] == v for k, v in tag.items())
            diff.append({**tag, **{k: int(l[k] != r[k]) for k in fields}})
        save(out / "sighting-changes.csv", diff)


if __name__ == "__main__":
    s, notes, lab, prior = map(Path, sys.argv[1:])
    score(s, notes, lab, prior / "prior", experiment=Evaluation())
