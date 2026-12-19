"""Join the question review and old decisions only after freezing all predictions."""

import sys
from pathlib import Path

from answer_score import dispatch, score
from clauses import csv_rows
from group_compare import keyed
from measure import save, sha
from speech_calendar import audit


def compare(b, gn, base, out, speech, n):
    old = speech / "results"
    assert (
        sha(old / "reviewed.csv")
        == "ad41bdcf9863c3006e194355db6851ef4d5e556941faee427c9ea78638427585"
    )
    for row in csv_rows(old / "frozen.csv"):
        assert sha(old / row["file"]) == row["sha256"]
        if row["file"] != "decisions.csv":
            assert sha(out / row["file"]) == row["sha256"]
    score(b, gn, base, out)
    audit(b, base, out)
    dispatch(gn, out / "tail")
    review = keyed(n / "review.csv", "index")
    targets = [
        r
        for r in csv_rows(old / "reviewed.csv")
        if r["method"] == "agreement"
        and r["stage"] == "wrong_role"
        and r["expected"] == r["prediction"] == "P"
    ]
    assert len(targets) == len(review) == 13
    prev = keyed(old / "decisions.csv", "name", "arm", "method")
    current = keyed(out / "decisions.csv", "name", "arm", "method")
    requests = keyed(out / "requests.csv", "name", "side", "method")
    roles = keyed(old / "roles.csv", "uid")
    recovered = []
    changes = []
    for (name, arm, method), r in current.items():
        prior = prev[name, arm, "agreement"]
        for s in "AB":
            assert prior["lead" + s] == r["lead" + s]
            before = prior["id" + s]
            after = r["id" + s]
            if after != "0":
                stored = roles[after,]["agreement"]
                assert (
                    stored
                    == {"1": "O", "2": "O", "3": "O", "4": "P", "5": "D"}[r["role" + s]]
                )
            if before != after or (after != "0" and prior["role" + s] != r["role" + s]):
                changes.append(
                    {
                        "name": name,
                        "arm": arm,
                        "method": method,
                        "side": s,
                        "before": before,
                        "after": after,
                        "old_role": prior["role" + s],
                        "new_role": r["role" + s],
                        "stage": r["stage" + s],
                    }
                )
    for t in targets:
        name, s = t["name"], t["side"]
        reading = review[t["index"],]["request"]
        for method in ("strict", "qualified"):
            r = current[name, "prior", method]
            assert r["lead" + s] == t["uid"]
            accepted = r["id" + s] != "0"
            ask = requests[name, s, method]["ask"]
            assert not accepted or r["role" + s] == "4"
            result = "withheld"
            if accepted:
                result = (
                    "schedule"
                    if ask == reading == "schedule"
                    else "lead"
                    if ask == reading == "nominal"
                    else "other"
                )
            recovered.append(
                {
                    "index": t["index"],
                    "name": name,
                    "side": s,
                    "review": reading,
                    "method": method,
                    "ask": ask,
                    "stage": r["stage" + s],
                    "has_year": t["year"],
                    "result": result,
                }
            )
    save(out / "recovery.csv", recovered)
    save(out / "changes.csv", changes)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
