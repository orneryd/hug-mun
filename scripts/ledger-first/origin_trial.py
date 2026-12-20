"""Replay precision, then apply independently attributed constraints before verification."""

import re
import sys
from pathlib import Path

from claim_links import valid, wanted
from claim_links_trial import run
from clauses import csv_rows
from comparable import compare, supports
from measure import save, sha
from origin_intersection import controls, intersect, report, verify
from origin_routes import routes
from precision_trial import Experiment
from provenance import extract

ARMS = ("prior", "turn", "wording", "both")


def attributed(w):
    # Require an explicit observer in the target sentence. Ordinary first-person
    # accounts share a narrator within this single-user conversation.
    parts = re.split(r"[.!?;]", " ".join(w.words))
    text = next(x for x in parts if "TARGET" in x)
    mode, name, _, safe = extract(text, True)
    if mode == "observation" and safe:
        return name
    if mode != "unknown" or re.search(
        r'["“”]|\b(?:heard|said|repeated|recap|according|correction|withdraw|quoted|reported)\b',
        text,
        re.IGNORECASE,
    ):
        return ""
    return "@speaker" if re.search(r"\bI\b", text) else ""


class Intersection(Experiment):
    arms = ARMS

    def __init__(self, s, notes, out):
        super().__init__(s, notes, out)
        self.tests = []
        self.updates = []
        self.traces = []
        self.names = {"": 0}

    def install(self, *args):
        combined = super().install(*args)["both"]
        return {arm: combined for arm in self.arms}

    def reports(self, s, notes, raw, out):
        checks = super().reports(s, notes, raw, out)
        controls(out, self.tests, self.updates)
        routes(s, notes, out, self.tests)
        return checks

    def narrow(self, n, k, arm, uid, g, bank, options, desc, claims, keys):
        peers = []
        role = wanted(g)

        def stamp(j):
            s = bank[j].src
            return s["year"] * 10000 + s["day"] if s["year"] and s["day"] else 0

        def origin(j):
            if arm != "both":
                return bank[j].turn + 1
            name = attributed(bank[j])
            return self.names.setdefault(name, len(self.names))

        def grounded(j):
            return not bank[j].src["condition"] and any(
                valid(c) and c["claim"] == role for c in claims[keys[j]]
            )

        def compatible(j, d):
            s = bank[j].src
            return not d or (
                (not s["day"] or s["day"] == d % 10000)
                and (not s["year"] or s["year"] == d // 10000)
            )

        dates = sorted({stamp(j) for j in options})
        ambiguous = uid in options and len(options) > 1
        eligible = bool(ambiguous and role and g["safe"] and grounded(uid))
        base = report(origin(uid) if eligible else 0, dates, direct=eligible)
        if eligible and arm != "prior":
            for j in sorted(options - {uid}):
                if bank[j].turn == bank[uid].turn:
                    continue
                different = bool(
                    bank[j].src["wording"]
                    and bank[uid].src["wording"]
                    and bank[j].src["wording"] != bank[uid].src["wording"]
                )
                peers.append(
                    report(
                        origin(j),
                        [d for d in dates if compatible(j, d)],
                        direct=grounded(j),
                        different=arm == "turn" or different,
                        linked=supports(compare(desc[uid], desc[j])),
                    )
                )
        self.tests.append([base, peers])
        flags, common = intersect(base, peers)
        resolved = bool(
            any(flags) and g["full"] and common == [stamp(uid)] and common[0] > 0
        )
        self.traces.append(
            {
                "name": n,
                "side": k,
                "arm": arm,
                "options": len(options),
                "ambiguous": int(ambiguous),
                "eligible": int(eligible),
                "peer_turns": len(peers),
                "distinct": len(
                    {r["origin"] for r, ok in zip(peers, flags, strict=True) if ok}
                ),
                "before": len(dates),
                "after": len(common),
                "resolved": int(resolved),
            }
        )
        return g["unique"] or resolved


def freeze(s, notes, lab, prior):
    out = lab / "output"
    exp = Intersection(s, notes, out)
    run(s, notes, lab, prior / "prior/prior/prior", experiment=exp, narrow=exp.narrow)
    verify(exp.tests, exp.updates)
    ref = notes / "temporal-precision/results"
    assert sha(out / "routes.csv") == sha(ref / "routes.csv")
    original = [
        r | {"arm": "prior"}
        for r in csv_rows(ref / "decisions.csv")
        if r["arm"] == "both"
    ]
    assert [
        r for r in csv_rows(out / "decisions.csv") if r["arm"] == "prior"
    ] == original
    assert len(exp.traces) == 1600
    save(out / "origins.csv", exp.traces)
    save(
        out / "frozen.csv",
        csv_rows(out / "frozen.csv")
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in ("routes.csv", "intersections.csv", "histories.csv", "origins.csv")
        ],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
