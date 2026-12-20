"""Post-hoc overlap of sealed rankings. Oracle union is never an answer policy."""

import sys
from collections import Counter
from pathlib import Path

from activity_vectors import METHODS
from attach_score import compatible, reference
from clauses import csv_rows
from comparable import archive, literal
from contradiction_trial import records
from measure import save, sha
from question_audit import proposals
from reader import digest
from resolve_audit import labels


def inspect(s, notes, lab, base):
    out = lab / "output"
    for name in ("vector-seal", "frozen"):
        seal = notes / "temporal-activity-action/results" / (name + ".csv")
        for r in csv_rows(seal):
            if r["file"] != "vectors.csv":
                assert sha(out / r["file"]) == r["sha256"]
    ranks = {(r["name"], r["side"]): r for r in csv_rows(out / "rank.csv")}
    traces = {
        (r["name"], r["side"], r["arm"]): r for r in csv_rows(out / "matches.csv")
    }
    fields = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    qs = {
        n: w
        for n, _, w, _ in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    refs = {
        n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17") if g
    }
    counts = {m: Counter() for m in (*METHODS, "any")}
    losses = []
    for n, _, _, _, bank in records(s, notes, base.joinpath(*(["prior"] * 6))):
        if n not in refs:
            continue
        g, dates = refs[n]
        for i, k in enumerate("ab"):
            row = ranks[n, k]
            prior = traces[n, k, "prior"]

            def hit(w, i=i, g=g, dates=dates):
                return bool(
                    w
                    and w.turn in g[i]
                    and compatible(
                        [w.src["year"], *divmod(w.src["day"], 100)], dates[i]
                    )
                )

            w = bank.get(int(prior["selected"]))
            existing = hit(w)
            hits = {m: hit(bank.get(int(row[m]))) for m in METHODS}
            hits["any"] = any(hits.values())
            for m, c in counts.items():
                c["both"] += existing and hits[m]
                c["additional"] += not existing and hits[m]
                c["existing_only"] += existing and not hits[m]
                c["neither"] += not existing and not hits[m]
                c["only_this"] += (
                    m != "any"
                    and not existing
                    and hits[m]
                    and sum(hits[z] for z in METHODS) == 1
                )
            if (
                existing
                and prior["matched"] == "1"
                and traces[n, k, "exact"]["matched"] == "0"
            ):
                q = qs[n]
                losses.append(
                    {
                        "name": n,
                        "side": k,
                        "question": " ".join(
                            literal(q, fields["question", digest(q)][k], "action")
                        ),
                        "source": " ".join(
                            literal(
                                w.words,
                                fields["source", digest(w.words)]["a"],
                                "action",
                            )
                        ),
                    }
                )
    assert all(
        sum(c[k] for k in ("both", "additional", "existing_only", "neither")) == 390
        for c in counts.values()
    )
    save(out / "overlap.csv", [dict(method=m, **c) for m, c in counts.items()])
    save(out / "lost.csv", losses)


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
