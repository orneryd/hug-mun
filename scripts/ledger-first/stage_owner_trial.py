"""Freeze role-local decisions with no access to reference scores."""

import sys
from pathlib import Path

from claim_links import valid, wanted
from claim_links_trial import run
from clauses import csv_rows
from measure import save, sha
from origin_early import distinct
from origin_intersection import verify as verify_peers
from origin_routes import routes
from origin_trial import Intersection, attributed
from precision_trial import Experiment
from question_audit import proposals
from reader import digest
from stage_owner import anchor, choose, controls, query, verify

ARMS = ("prior", "stage", "owner", "both")


def same_reporter(a, b, registry):
    return a["origin"] == b["origin"] and distinct(a, b, registry)


class StageStudy(Intersection):
    arms = ARMS

    def __init__(self, s, notes, out):
        super().__init__(s, notes, out)
        self.queries = {
            n: words
            for n, _, words, _ in proposals(
                s / "temporal-independent-v1/split/packets.json",
                notes / "temporal-actions/literal.csv",
            )
        }
        self.typed = []

    def install(self, db, windows, prior_fields, raw, original):
        self.fields = prior_fields
        return super().install(db, windows, prior_fields, raw, original)

    def reports(self, s, notes, raw, out):
        checks = Experiment.reports(self, s, notes, raw, out)
        routes(s, notes, out, self.tests, extra=same_reporter)
        (out / "distinct.csv").rename(out / "reporter.csv")
        routes(s, notes, out, self.tests, extra=distinct)
        return checks

    def code(self, words, source, side, speaker):
        pointers = self.fields[source, digest(words)].get(side, {})
        key = anchor(words, pointers, speaker)
        return self.names.setdefault(key, len(self.names))

    def narrow(self, n, k, arm, uid, g, bank, options, desc, claims, keys):
        if arm == "prior":
            return g["unique"]
        owner = self.code(self.queries[n], "question", k, "@speaker")
        items = []
        for j in sorted(options):
            w = bank[j]
            codes = claims[keys[j]]
            roles = [c["claim"] for c in codes if valid(c) and not w.src["condition"]]
            items.append(
                {
                    "uid": j,
                    "owner": self.code(w.words, "source", "a", attributed(w)),
                    "roles": roles,
                    "uncertain": not roles or len(codes) != len(roles),
                }
            )
        q = query(wanted(g), owner, items, arm)
        self.typed.append(q)
        candidates, pick = choose(q)
        ambiguous = uid in options and len(options) > 1
        opened = bool(ambiguous and pick == uid)
        self.traces.append(
            {
                "name": n,
                "side": k,
                "arm": arm,
                "options": len(options),
                "ambiguous": int(ambiguous),
                "q_owner": int(bool(owner)),
                "anchored": sum(bool(m["owner"]) for m in items),
                "conflicting": sum(
                    bool(owner and m["owner"] not in (0, owner)) for m in items
                ),
                "selected": uid,
                "role": wanted(g),
                "left": len(candidates),
                "pick": pick,
                "opened": int(opened),
                "alternative": int(bool(pick and pick != uid)),
            }
        )
        return g["unique"] or opened


def run_trial(s, notes, lab, prior):
    out = lab / "output"
    study = StageStudy(s, notes, out)
    save(out / "bikes.csv", controls(study.typed))
    run(
        s,
        notes,
        lab,
        prior / "prior/prior/prior/prior",
        experiment=study,
        narrow=study.narrow,
    )
    verify(study.typed)
    verify_peers(study.tests, [])
    assert len(study.traces) == 1200
    assert sum(t["ambiguous"] for t in study.traces) == 3 * 17
    save(out / "scopes.csv", study.traces)
    assert sha(out / "distinct.csv") == sha(
        notes / "temporal-origin-intersection/early/distinct.csv"
    )
    for f in ("decisions.csv", "predictions.csv"):
        assert [r for r in csv_rows(out / f) if r["arm"] == "prior"] == [
            r for r in csv_rows(prior / "output" / f) if r["arm"] == "prior"
        ]
    save(
        out / "frozen.csv",
        csv_rows(out / "frozen.csv")
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "bikes.csv",
                "scopes.csv",
                "distinct.csv",
                "reporter.csv",
                "routes.csv",
            )
        ],
    )


if __name__ == "__main__":
    run_trial(*map(Path, sys.argv[1:]))
