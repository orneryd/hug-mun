"""Replay the frozen claim panel. No reference scoring here."""

import sys
from pathlib import Path

from claim_links import valid, within
from claim_links_fragments import revised
from claim_links_trial import run
from clauses import csv_rows
from comparable import signature
from comparable_reports import police
from contradiction import canon
from contradiction_trial import records
from measure import save, sha
from neighbor_trial import proof
from qualifier_scope import ARMS, attach, verify
from reader import digest
from reconstruct_luna import inputs
from scope_luna import controls, data, readings


def store(db, rows):
    for i in range(0, len(rows), 80):
        db.run(
            """UNWIND $rows AS r MATCH (c:TimeClaim {uid:r.uid})
        CREATE (c)-[:QUALIFIED_BY]->(:Qualifier {cue:r.cue,governor:r.governor,field:r.field,witness:r.witness})""",
            {"rows": rows[i : i + 80]},
        )
    got = db.run(
        "MATCH (c:TimeClaim)-[:QUALIFIED_BY]->(q:Qualifier) RETURN c.uid,q.cue,q.governor,q.field,q.witness"
    )
    assert sorted(got) == sorted([list(r.values()) for r in rows])
    print(len(rows), "proposed modifier links read back", flush=True)


def sighting(c, fields):
    current = c.copy()
    current["siteCertain"] = c["siteCertain"] and fields.get("site") == "clear"
    for key in ("first", "second"):
        current[key] = c[key] | {
            "clear": c[key]["clear"] and fields.get(key) == "clear"
        }
    return current


class Study:
    arms = ARMS

    def __init__(self, s, notes, out):
        self.models = readings(s, notes)
        self.notes = notes
        self.out = out
        self.rejected = set()

    def reports(self, s, notes, raw, out):
        tests = []

        def get(words, c):
            return self.models[
                "fiction",
                digest([words, {k: c[k]["token"] for k in ("first", "second")}]),
            ]

        def policy(words, c, places, previous, location, checks):
            return revised(
                words,
                sighting(c, get(words, c)),
                places,
                previous,
                location,
                checks,
                tests=tests,
            )

        checks = police(s, notes, raw, out, policy=policy)
        assert tests and proof("PlateWord", tests) == [all(x.values()) for x in tests]
        print(len(tests), "literal checks matched Lean", flush=True)
        fields = []
        for key, words in inputs(s, notes):
            if key[0] == "beam":
                break
            if key[0] == "fiction":
                fields.append(
                    {"report": key[1], **get(words, raw["fiction", digest(words)])}
                )
        assert len(fields) == 20
        save(out / "fields.csv", fields)
        return checks

    def install(self, db, windows, prior_fields, raw, original):
        results = {a: {key: [] for key in windows} for a in ARMS}
        pairs = []
        cases = []
        for k, words, c in controls(self.notes):
            model = self.models["control", digest(data(words, c))]
            choices, pair, _ = attach(words, c, canon("repaired"), model)
            pairs.append(pair)
            cases.append({"id": k, **{a: int(valid(v)) for a, v in choices.items()}})
        save(self.out / "controls.csv", cases)
        rows = []
        for key, words in windows.items():
            act = signature(words, prior_fields["source", key].get("a", {}))["action"]
            mark = words.index("TARGET") + 1
            anchors = []

            # Match install_claims' readback order by mention key and claim key.
            def mention(item):
                side, claim = item
                return (str(claim.get("action") or side), side)

            for side, c in sorted(raw["source", key].items(), key=mention):
                if c["state"] == "absent":
                    continue
                model = self.models["source", digest(data(words, c))]
                choices, pair, _ = attach(words, c, act, model)
                pairs.append(pair)
                for a in ARMS:
                    results[a][key].append(choices[a])
                e = choices["prior"]
                if (
                    1 <= e["claim"] <= 5
                    and e["stated"]
                    and 1 <= c["lo"] <= mark <= c["hi"]
                    and within(c)
                    and c["action"] < mark
                    and c["predicate"] < mark
                ):
                    anchors.append(e["anchored"])
                for m, u in zip(
                    model.get("modifiers", []), pair[1]["mods"], strict=True
                ):
                    rows.append(
                        {
                            "uid": key + "/" + side,
                            "cue": m["cue"],
                            "governor": m["governor"],
                            "field": u["target"],
                            "witness": u["witnessed"],
                        }
                    )
            if anchors and not any(anchors):
                self.rejected.add(key)
        assert results["prior"] == original
        verify(pairs)
        store(db, rows)
        return results


def freeze(s, notes, lab, prior):
    out = lab / "output"
    study = Study(s, notes, out)
    run(s, notes, lab, prior / "prior", experiment=study)

    def selected(path, arm):
        return {
            (r["name"], r["side"]): r | {"arm": "prior"}
            for r in csv_rows(path / "decisions.csv")
            if r["arm"] == arm
        }

    fixed = selected(out, "prior")
    assert fixed == selected(prior / "output", "both")
    cohort = []
    for n, _, _, _, bank in records(s, notes, prior / "prior/prior/prior"):
        for k in "ab":
            uid = int(fixed[n, k]["uid"]) // 2
            cohort.append(
                {
                    "name": n,
                    "side": k,
                    "blocked": int(
                        bool(uid and digest(bank[uid].words) in study.rejected)
                    ),
                }
            )
    assert len(cohort) == 400
    save(out / "cohort.csv", cohort)
    save(
        out / "frozen.csv",
        csv_rows(out / "frozen.csv")
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in ("controls.csv", "cohort.csv", "fields.csv")
        ],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
