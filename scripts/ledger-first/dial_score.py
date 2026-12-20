"""Score sealed first choices only. No retrieval or fitting here."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from contradiction_trial import records
from dial_rank import METHODS
from measure import save, sha
from resolve_audit import labels

ARMS = (*METHODS, "native", "stage2")


def reports(notes, out):
    rows = []
    for r, native in zip(
        csv_rows(out / "motion.csv"), csv_rows(out / "native-motion.csv"), strict=True
    ):
        assert (r["cut"], r["report"]) == (native["cut"], native["report"])
        r.update(native)
        rows.append(r)
    counts = movement_counts(notes, rows, ARMS[1:])
    assert len(counts) == 36
    save(out / "motion-scores.csv", counts)


def movement_counts(notes, rows, arms):
    refs = {"r01": 1, "r05": 2, "r08": 3, "r10": 3}
    origins = {
        r["id"]: r["origin"]
        for r in csv_rows(notes / "temporal-agreement/routes-key.csv")
    }
    counts = defaultdict(Counter)
    for r in rows:
        rid = r["report"]
        for a in arms:
            uid = int(r[a])
            for group in ("all", "originals" if origins[rid] == rid else "relays"):
                c = counts[r["cut"], a, group]
                c["n"] += 1
                c["correct_positive"] += uid == refs.get(rid)
                c["false_positive"] += bool(uid and uid != refs.get(rid))
                c["miss"] += rid in refs and uid != refs[rid]
                c["withheld"] += not uid
    return [dict(cut=t, arm=a, group=g, **c) for (t, a, g), c in counts.items()]


def score(s, notes, base, lab):
    out = lab / "output"
    study = notes / "temporal-attention-dials/results"
    assert sha(out / "sealed.csv") == sha(study / "sealed.csv")
    for r in csv_rows(out / "sealed.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    assert sha(out / "native-seal.csv") == sha(study / "native-seal.csv")
    for r in csv_rows(out / "native-seal.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    for name in ["calendar.csv", "reports.csv", "rank.csv", "matches.csv"]:
        assert sha(base / "output" / name) == sha(
            notes / "temporal-activity-action/results" / name
        )
    assert sha(out / "gate-seal.csv") == sha(study / "gate-seal.csv")
    assert sha(out / "gate.csv") == csv_rows(out / "gate-seal.csv")[0]["sha256"]
    gates = {(r["name"], r["side"], r["arm"]): r for r in csv_rows(out / "gate.csv")}
    assert len(gates) == 800
    assert sha(out / "speaker-seal.csv") == sha(study / "speaker-seal.csv")
    assert sha(out / "speaker.csv") == csv_rows(out / "speaker-seal.csv")[0]["sha256"]
    speakers = {
        (r["name"], r["side"], r["arm"]): r for r in csv_rows(out / "speaker.csv")
    }
    assert speakers.keys() == gates.keys()
    assert sha(out / "ablation-seal.csv") == sha(study / "ablation-seal.csv")
    assert sha(out / "ablation.csv") == csv_rows(out / "ablation-seal.csv")[0]["sha256"]
    off = {(r["name"], r["side"]): r["ungated"] for r in csv_rows(out / "ablation.csv")}
    assert len(off) == 440
    reports(notes, out)
    motion = csv_rows(out / "native-motion.csv")
    assert len(motion) == 40 and all(
        off[r["report"], r["cut"]] == r["stage2"] for r in motion
    )
    contrasts = []
    refs = {
        n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17") if g
    }
    decisions = {(r["name"], r["side"]): r for r in csv_rows(out / "picks.csv")}
    native = {(r["name"], r["side"]): r for r in csv_rows(out / "native.csv")}
    assert native.keys() == decisions.keys()
    pooled = {(r["name"], r["side"]): r for r in csv_rows(base / "output/rank.csv")}
    prior = {
        (r["name"], r["side"]): r
        for r in csv_rows(base / "output/matches.csv")
        if r["arm"] == "prior"
    }
    assert len(decisions) == 400 and decisions.keys() == prior.keys() == pooled.keys()
    values = defaultdict(dict)
    details = defaultdict(Counter)
    rows = []
    for n, _, ctx, _, bank in records(
        s, notes, base.joinpath("base", *(["prior"] * 6))
    ):
        if n not in refs:
            continue
        g, dates = refs[n]
        for i, k in enumerate("ab"):
            row = decisions[n, k]
            assert row["context"] == ctx == pooled[n, k]["context"]
            assert row["prior"] == prior[n, k]["selected"]
            assert native[n, k]["context"] == ctx
            row.update(native[n, k])
            row["ungated"] = off[n, k]
            hits = {}
            row["pooled"] = pooled[n, k]["pooled"]
            for a in ("prior", "pooled", *ARMS[1:]):
                row["fill_" + a] = row["prior"] if int(row["prior"]) else row[a]
            for choice in ("pooled", "stage2"):
                r = gates[n, k, choice]
                assert r["old"] == row["prior"] and r["candidate"] == row[choice]
                row["gate_" + choice] = r["picked"]
                row["speaker_" + choice] = speakers[n, k, choice]["picked"]
            for a in (
                "prior",
                "pooled",
                *ARMS[1:],
                *("fill_" + a for a in ("pooled", *ARMS[1:])),
                "gate_pooled",
                "gate_stage2",
                "speaker_pooled",
                "speaker_stage2",
                "ungated",
            ):
                uid = int(row[a])
                assert not uid or uid in bank
                w = bank.get(uid)
                source = bool(w and w.turn in g[i])
                right = source and compatible(
                    [w.src["year"], *divmod(w.src["day"], 100)], dates[i]
                )
                hits[a] = values[a][n + k] = int(right)
                c = details[a]
                c["n"] += 1
                c["sent"] += bool(uid)
                c["source"] += source
                c["day"] += int(right)
                c["changed"] += str(uid) != row["prior"]
                c["locked_disagreement"] += int(row["locked"]) * (
                    str(uid) != row["prior"]
                )
                c["pooled_gain"] += int(
                    right and not hits["prior"] and hits.get("pooled", 0)
                )
                if i == 1:
                    c["pairs"] += values[a][n + "a"] * int(right)
            contrasts.append(
                {
                    "name": n,
                    "side": k,
                    "off": hits.pop("ungated"),
                    "on": hits["stage2"],
                    "changed": int(row["stage2"] != row["ungated"]),
                }
            )
            rows.append(dict(name=n, side=k, **hits))
    save(out / "ablation-hits.csv", contrasts)
    save(
        out / "ablation-comparison.csv",
        [
            {
                "changed": sum(r["changed"] for r in contrasts),
                **interval(values["ungated"], values["stage2"]),
            }
        ],
    )
    save(
        out / "ablation-scores.csv",
        [dict(arm=a, **details[a]) for a in ("native", "ungated", "stage2")],
    )
    del details["ungated"]
    assert len(rows) == 390 and details["pooled"]["pooled_gain"] == 32
    funnel = defaultdict(Counter)
    for r in rows:
        for choice in ("pooled", "stage2"):
            g = gates[r["name"], r["side"], choice]
            for group in (
                "all",
                "potential" if r[choice] and not r["prior"] else "others",
            ):
                c = funnel[choice, group]
                c["n"] += 1
                ok = True
                for k in (
                    "missing",
                    "candidate",
                    "sameAction",
                    "participant",
                    "compatible",
                    "direct",
                    "fullDate",
                ):
                    ok = ok and (
                        not int(g["old"]) if k == "missing" else bool(int(g[k]))
                    )
                    c[k] += ok
                assert bool(int(g["review"])) == ok
    save(
        out / "funnel.csv", [dict(arm=a, group=b, **c) for (a, b), c in funnel.items()]
    )
    save(out / "hits.csv", rows)
    save(out / "scores.csv", [dict(arm=a, **c) for a, c in details.items()])
    save(
        out / "paired.csv",
        [
            dict(before=a, after=b, **interval(values[a], values[b]))
            for i, a in enumerate(ARMS)
            for b in ARMS[i + 1 :]
        ],
    )


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
