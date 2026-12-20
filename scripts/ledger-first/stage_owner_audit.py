"""Exploratory failure analysis on sealed choices. Does not change answers."""

import sys
from collections import Counter
from pathlib import Path

from attach_score import compatible, reference
from binding_rules import action
from claim_links_score import first
from clauses import csv_rows
from comparable import archive, compare, details, literal, signature
from contradiction_trial import records
from measure import save, sha
from question_audit import proposals
from reader import digest
from resolve_audit import labels


def inspect(s, notes, lab, base):
    out = lab / "output"
    seal = notes / "temporal-stage-owner/results/frozen.csv"
    assert sha(out / "frozen.csv") == sha(seal)
    for row in csv_rows(seal):
        assert sha(out / row["file"]) == row["sha256"]
    fields = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    cases = {
        r["name"]: r
        for r in csv_rows(out / "scopes.csv")
        if r["arm"] == "stage" and r["alternative"] == "1"
    }
    decisions = {
        (r["name"], r["side"]): r
        for r in csv_rows(out / "decisions.csv")
        if r["arm"] == "prior"
    }
    queries = {
        n: w
        for n, _, w, _ in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }
    refs = {
        n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17") if g
    }
    counts = Counter()
    probes = []
    for n, _, _, _, bank in records(
        s, notes, base / "prior/prior/prior/prior/prior/prior"
    ):
        words = queries[n]
        for i, k in enumerate("ab"):
            r = decisions[n, k]
            alt = cases.get(n, {})
            lead = alt.get("side") == k
            if not lead and (n not in refs or first(r) != "missing_identity"):
                continue
            w = bank[int(alt["pick"]) if lead else int(r["uid"]) // 2]
            qc = fields["question", digest(words)].get(k, {})
            sc = fields["source", digest(w.words)].get("a", {})
            q = signature(words, qc)
            source = signature(w.words, sc)
            match = details(compare(q, source))
            g, pts = refs[n]
            date_ok = w.turn in g[i] and compatible(
                [w.src["year"], *divmod(w.src["day"], 100)], pts[i]
            )
            if lead:
                a, b = [
                    action(literal(ws, code, "action")[0])
                    for ws, code in [(words, qc), (w.words, sc)]
                ]
                probes.append(
                    dict(
                        name=n,
                        side=k,
                        query_action=a,
                        source_action=b,
                        normalized=q["action"],
                        **match,
                        day_match=int(date_ok),
                    )
                )
                continue
            assert not match["support"]
            reason = (
                "missing_both"
                if not q["action"] and not source["action"]
                else "missing_query"
                if not q["action"]
                else "missing_source"
                if not source["action"]
                else "different_actions"
                if not match["action"]
                else "veto"
                if match["veto"]
                else "no_shared_detail"
            )
            counts[reason, "all"] += 1
            counts[reason, "matches"] += int(date_ok)
    assert len(probes) == 3
    assert sum(v for (_, k), v in counts.items() if k == "all") == 180
    assert sum(v for (_, k), v in counts.items() if k == "matches") == 72
    save(out / "leads-audit.csv", probes)
    save(
        out / "identity-audit.csv",
        [
            {"reason": r, "n": counts[r, "all"], "day_matches": counts[r, "matches"]}
            for r in sorted({k for k, _ in counts})
        ],
    )


if __name__ == "__main__":
    inspect(*map(Path, sys.argv[1:]))
