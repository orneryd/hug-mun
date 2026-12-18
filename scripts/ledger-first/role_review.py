"""Score pre-recorded readings, transitions and checked admissions after inference."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from measure import save
from reader import digest
from role_infer import CODES
from role_votes import original
from summary_ledger import interval


def review(work, out, ratings):
    lookup = {digest(k): v["scope"] for k, v in original(work).items()}
    predictions = {r["digest"]: r for r in csv_rows(out / "predictions.csv")}
    decisions = {r["digest"]: r for r in csv_rows(out / "decisions.csv")}
    assert (
        len(lookup) == 1311 and predictions.keys() == lookup.keys() == decisions.keys()
    )
    reads = {r["digest"]: r for r in csv_rows(ratings)}
    assert {k for k, r in reads.items() if r["uniform"] == "True"} == set(
        sorted(lookup)[:48]
    )
    assert {k for k, r in reads.items() if r["stratified"] == "True"} == {
        k for k, r in predictions.items() if r["sample"] == "True"
    }
    transfers = Counter((r["batch"], r["isolated"]) for r in predictions.values())
    save(
        out / "transitions.csv",
        [{"batch": b, **{s: transfers[b, s] for s in CODES}} for b in CODES],
    )
    paired = []
    admissions = []
    for group in ("uniform", "stratified"):
        subset = {k: r["allowed"] for k, r in reads.items() if r[group] == "True"}
        for unique in (True, False):
            pairs = []
            for k, allowed in subset.items():
                if unique and len(allowed) != 1:
                    continue
                r = predictions[k]
                pairs.append(
                    (
                        lookup[k],
                        int(r["batch"] in allowed),
                        int(r["isolated"] in allowed),
                    )
                )
            delta = interval([(s, new - old, 1) for s, old, new in pairs])
            paired.append(
                {
                    "sample": group,
                    "unambiguous_only": unique,
                    "n": len(pairs),
                    "scopes": len({s for s, _, _ in pairs}),
                    "batch": sum(a for _, a, _ in pairs),
                    "isolated": sum(b for _, _, b in pairs),
                    "wins": sum(b > a for _, a, b in pairs),
                    "losses": sum(b < a for _, a, b in pairs),
                    "low_pp": delta[0],
                    "high_pp": delta[1],
                }
            )
        for arm in (
            "occ",
            "typed",
            "checked",
            "single_occ",
            "single_typed",
            "isolated",
        ):
            codes = {"occurrence": "O", "start": "S"}
            certain = {k: a for k, a in subset.items() if len(a) == 1}
            admitted = {
                k: codes[decisions[k][arm]]
                for k in certain
                if decisions[k][arm] in codes
            }
            supported = sum(certain[k] == label for k, label in admitted.items())
            admissions.append(
                {
                    "sample": group,
                    "arm": arm,
                    "n": len(certain),
                    "possible": sum(a in "OS" for a in certain.values()),
                    "admitted": len(admitted),
                    "supported": supported,
                    "unsupported": len(admitted) - supported,
                }
            )
    save(out / "agreement.csv", paired)
    save(out / "admissions.csv", admissions)


if __name__ == "__main__":
    review(*map(Path, sys.argv[1:]))
