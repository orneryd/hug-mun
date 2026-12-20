"""Apply four action policies to the frozen BEAM and report contexts."""

import re
import sys
from pathlib import Path

from activity_action import (
    ARMS,
    install_frames,
    modes,
    pair,
    release,
    summarize,
    verify,
)
from activity_fields import LABELS, PATTERNS, maneuver
from claim_links import valid, wanted
from claim_links_trial import run
from clauses import csv_rows
from comparable import signature
from measure import save, sha
from origin_early import distinct
from origin_intersection import verify as verify_peers
from origin_routes import routes
from origin_trial import Intersection
from precision_trial import Experiment
from question_audit import proposals
from reader import digest


def motion(text):
    phrase = maneuver(text)
    return next((i for i, p in enumerate(PATTERNS, 1) if re.fullmatch(p, phrase)), 0)


def exact_motion(a, b, registry):
    left, right = motion(a["text"]), motion(b["text"])
    if left and left == right:
        return distinct(a, b, registry)
    # An independently unique plate fragment remains sufficient.
    return distinct(a | {"moving": False}, b | {"moving": False}, registry)


class Trial(Intersection):
    arms = ARMS

    def __init__(self, s, notes, out):
        super().__init__(s, notes, out)
        self.questions = {
            n: words
            for n, _, words, _ in proposals(
                s / "temporal-independent-v1/split/packets.json",
                notes / "temporal-actions/literal.csv",
            )
        }
        self.symbols = {"": 0}
        self.pairs = []
        self.choices = []
        self.pool = {}

    def install(self, db, windows, prior_fields, raw, original):
        self.source, self.verbs = install_frames(db, windows, prior_fields, raw)
        self.ask = {}
        for n, words in self.questions.items():
            key = "question", digest(words)
            for k in "ab":
                code = prior_fields[key].get(k, {})
                self.ask[n, k] = (
                    signature(words, code),
                    summarize(words, code, [raw[key].get(k)]),
                )
        return super().install(db, windows, prior_fields, raw, original)

    def reports(self, s, notes, raw, out):
        checks = Experiment.reports(self, s, notes, raw, out)
        routes(s, notes, out, self.tests, extra=exact_motion)
        save(
            out / "exact-motion.csv",
            [r | {"arm": "exact"} for r in csv_rows(out / "distinct.csv")],
        )
        routes(s, notes, out, self.tests, extra=distinct)
        rows = []
        for r in csv_rows(notes / "temporal-agreement/reports.csv"):
            value = motion(r["text"])
            for cut in ("arrival", "final"):
                for i, label in enumerate(LABELS, 1):
                    p = {
                        "activity": bool(value),
                        "veto": False,
                        "request": {"primary": i, "secondary": 0},
                        "observed": {"primary": value, "secondary": 0},
                        "actor": True,
                        "objectOK": True,
                        "direct": bool(value),
                        "claim": value,
                    }
                    self.pairs.append(p)
                    rows.append(
                        {
                            "report": r["id"],
                            "cut": cut,
                            "label": label,
                            "broad": int(bool(value)),
                            "exact": int(modes(p)[0][1]),
                        }
                    )
        save(out / "maneuvers.csv", rows)
        return checks

    def narrow(self, n, k, arm, uid, g, bank, options, desc, claims, keys):
        if arm == "prior":
            q, x = self.ask[n, k]
            role = wanted(g)
            pool = {}
            for j, w in sorted(bank.items()):
                key = keys[j]
                eligible = [
                    v
                    for c, v in zip(claims[key], self.verbs[key], strict=True)
                    if role
                    and not w.src["condition"]
                    and valid(c)
                    and c["claim"] == role
                ]
                direct = len(eligible) == 1
                p = pair(
                    self.symbols,
                    q,
                    desc[j],
                    x,
                    self.source[key],
                    direct,
                    eligible[0] if direct else "",
                )
                if not p["activity"] and j != uid:
                    assert j not in options
                    continue
                self.pairs.append(p)
                pool[j] = (p, [[j in options, j in options and direct], *modes(p)])
            self.pool[n, k] = pool
        pool = self.pool[n, k]
        index = ARMS.index(arm)
        matches = [j for j, (_, rows) in pool.items() if rows[index][0]]
        eligible = [j for j, (_, rows) in pool.items() if rows[index][1]]
        opened = release(uid, eligible)
        self.choices.append([uid, eligible])
        pick = eligible[0] if len(eligible) == 1 else 0
        self.traces.append(
            {
                "name": n,
                "side": k,
                "arm": arm,
                "selected": uid,
                "activities": sum(p["activity"] for p, _ in pool.values()),
                "located": int(bool(uid and pool[uid][0]["activity"])),
                "identities": len(matches),
                "matched": int(uid in matches),
                "eligible": len(eligible),
                "pick": pick,
                "same": int(opened),
                "old": int(g["prior"]),
            }
        )
        if arm == "prior":
            assert set(matches) == options
            return g["unique"]
        g["identity"] = uid in matches
        return opened


def freeze(s, notes, lab, base):
    out = lab / "output"
    study = Trial(s, notes, out)
    run(
        s,
        notes,
        lab,
        base / "prior/prior/prior/prior",
        experiment=study,
        narrow=study.narrow,
    )
    verify(study.pairs, study.choices)
    verify_peers(study.tests, [])
    assert len(study.traces) == 1600
    save(out / "matches.csv", study.traces)
    prev = notes / "temporal-stage-owner/results"
    old = {
        (r["name"], r["side"]): r["pick"]
        for r in csv_rows(prev / "scopes.csv")
        if r["arm"] == "stage"
    }
    assert all(
        int(old[t["name"], t["side"]]) == t["pick"]
        for t in study.traces
        if t["arm"] == "prior"
    )
    for f in ("decisions.csv", "predictions.csv"):
        assert [r for r in csv_rows(out / f) if r["arm"] == "prior"] == [
            r for r in csv_rows(prev / f) if r["arm"] == "prior"
        ]
    assert sha(out / "distinct.csv") == sha(
        notes / "temporal-origin-intersection/early/distinct.csv"
    )
    save(
        out / "frozen.csv",
        csv_rows(out / "frozen.csv")
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in (
                "matches.csv",
                "routes.csv",
                "exact-motion.csv",
                "distinct.csv",
                "maneuvers.csv",
            )
        ],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
