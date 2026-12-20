"""Freeze extraction and temporal query outputs before consulting any new scores."""

import sys
from pathlib import Path

from claim_links import valid
from claim_links_trial import run
from clauses import csv_rows
from comparable import signature
from contradiction_trial import records
from event_precision import decide, evidence, inspect, verify
from measure import save, sha
from precision_routes import trial
from qualifier_scope import attach
from reader import digest
from scope_luna import data
from scope_trial import Study

ARMS = ("prior", "boundary", "split", "both")


def materialize(db, rows):
    props = list(rows[0])[1:]
    query = (
        "UNWIND $rows AS r MATCH (c:TimeClaim {uid:r.uid}) CREATE (c)-[:HAS_PRECISION]->(:Precision {"
        + ",".join(f"{k}:r.{k}" for k in props)
        + "})"
    )
    for i in range(0, len(rows), 80):
        db.run(query, {"rows": rows[i : i + 80]})
    got = db.run(
        "MATCH (c:TimeClaim)-[:HAS_PRECISION]->(p:Precision) RETURN c.uid,"
        + ",".join("p." + k for k in props)
    )
    assert sorted(got) == sorted([list(r.values()) for r in rows])
    print(len(got), "precision readings read back", flush=True)
    return {(uid, arm): dict(zip(props[1:], v, strict=True)) for uid, arm, *v in got}


class Experiment(Study):
    arms = ARMS

    def reports(self, s, notes, raw, out):
        checks = super().reports(s, notes, raw, out)
        trial(s, notes, out, raw)
        return checks

    def install(self, db, windows, prior_fields, raw, original):
        previous = super().install(db, windows, prior_fields, raw, original)
        prior = {"prior": previous["both"], "boundary": previous["boundary"]}
        rows = []
        items = []
        for key, words in windows.items():
            code = prior_fields["source", key].get("a", {})
            act = signature(words, code)["action"]
            claims = raw["source", key]
            order = sorted(
                (str(c["action"] or side), side)
                for side, c in claims.items()
                if c["state"] != "absent"
            )
            for i, (_, side) in enumerate(order):
                c = claims[side]
                if c["role"] != "occurred":
                    continue
                model = self.models["source", digest(data(words, c))]
                choices, (_, reading), _ = attach(words, c, act, model)
                uid = key + "/" + side
                items.append((key, i, uid))
                for arm in ARMS:
                    if arm in prior:
                        assert (
                            choices["both" if arm == "prior" else arm]
                            == prior[arm][key][i]
                        )
                        ok = valid(prior[arm][key][i])
                        e = evidence(ok, True, 2 if ok else 0, 0)
                    else:
                        e = inspect(words, c, code, model, reading, arm == "both")
                    # Date tokens are masked in this layer. Restore completeness
                    # only for the actual selected occurrence of the window.
                    rows.append(dict(uid=uid, arm=arm, **e))
        fields = materialize(db, rows)
        checks = [[e, []] for e in fields.values()]
        verify(checks)
        self.bank = {(key, a): [] for key in windows for a in ARMS}
        results = prior | {
            a: {key: links.copy() for key, links in prior[b].items()}
            for a, b in (("split", "boundary"), ("both", "prior"))
        }
        for key, i, uid in items:
            for arm in ARMS:
                e = fields[uid, arm]
                self.bank[key, arm].append(e)
                if arm in prior:
                    continue
                # Only a precise, supported relation can reach the existing
                # full-date/identity/revision gate. An undated event cannot.
                ok = decide(e)[0] and e["timeLinked"] and e["timeSharp"]
                results[arm][key][i] = {
                    "claim": 1,
                    "stated": e["asserted"],
                    "anchored": ok,
                    "aligned": ok,
                    "cue": ok,
                }
        return results


def freeze(s, notes, lab, prior):
    out = lab / "output"
    study = Experiment(s, notes, out)
    run(s, notes, lab, prior / "prior/prior", experiment=study)
    assert sha(out / "sightings.csv") == sha(
        notes / "temporal-qualifier-scope/results/sightings.csv"
    )
    decisions = {
        (r["name"], r["side"], r["arm"]): r for r in csv_rows(out / "decisions.csv")
    }
    for r in csv_rows(notes / "temporal-qualifier-scope/results/decisions.csv"):
        if r["arm"] in ("both", "boundary"):
            a = "prior" if r["arm"] == "both" else "boundary"
            assert decisions[r["name"], r["side"], a] == r | {"arm": a}
    positions = []
    checks = []
    for n, _, _, _, bank in records(s, notes, prior / "prior/prior/prior/prior"):
        for k in "ab":
            for a in ARMS:
                r = decisions[n, k, a]
                uid = int(r["uid"]) // 2
                fields = study.bank[digest(bank[uid].words), a] if uid else []
                evidence_rows = [e | {"full": bool(int(r["full"]))} for e in fields]
                checks.extend([e, []] for e in evidence_rows)
                events = [e for e in evidence_rows if decide(e)[0]]
                precise = any(decide(e)[1] for e in events)
                assert precise == ("1" in r["eligible"].split() and r["full"] == "1")
                positions.append(
                    {
                        "name": n,
                        "side": k,
                        "arm": a,
                        "event": int(bool(events)),
                        "exact": int(precise),
                        "approximate": int(
                            any(e["timeLinked"] and not e["timeSharp"] for e in events)
                        ),
                        "nearby": int(
                            any(e["siteLinked"] and not e["siteSharp"] for e in events)
                        ),
                        "named": int(any(decide(e)[2] for e in events)),
                    }
                )
    verify(checks)
    assert len(positions) == 1600
    save(out / "positions.csv", positions)
    save(
        out / "frozen.csv",
        csv_rows(out / "frozen.csv")
        + [
            {"file": f, "sha256": sha(out / f)}
            for f in ("routes.csv", "positions.csv", "fields.csv", "controls.csv")
        ],
    )


if __name__ == "__main__":
    freeze(*map(Path, sys.argv[1:]))
