"""Evaluate frozen choices and count which independent checks lose dated sources."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from binding_rules import ARMS, CONTRACTIONS
from clauses import csv_rows
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from reader import load
from reconstruct_luna import identity, inputs, packet
from reconstruct_rules import isolate
from resolve_audit import labels
from whole_question import PRONOUNS


def actor_audit(s, notes, missing, out):
    """Post-score audit. One lowest-slot example per endpoint lacking a source actor."""
    bank = {
        r["request"]: json.loads(r["code"])
        for r in csv_rows(notes / "temporal-reconstruction/proposals.csv")
    }
    reasons = {}
    contracted = {}
    for uid, (key, words) in enumerate(inputs(s, notes), 1):
        if key[0] != "beam":
            continue
        ws, code = isolate(words, bank[identity(packet(words))])
        for k, (_, _, i, j, *_) in enumerate(code):
            w = ws[i - 1].lower() if i else ""
            contracted[uid * 2 + k] = w.replace("’", "'") in CONTRACTIONS
            if not i:
                cause = "no_pointer"
            elif i == j:
                cause = "same_as_action"
            elif w in ("my", "our", "your", "his", "her", "their", "its"):
                cause = "possessive_form"
            elif w in PRONOUNS or w in ("me", "us", "you"):
                cause = "other_pronoun"
            elif not ws[i - 1].istitle():
                cause = "not_title_case"
            else:
                cause = "other"
            reasons[uid * 2 + k] = cause
    counts = Counter(reasons[uid] for uid in missing)
    print(
        len(missing),
        "missing source examples including",
        sum(contracted[i] for i in missing),
        "first-person contractions",
        flush=True,
    )
    save(
        out / "actor_audit.csv",
        [{"reason": k, "endpoints": v} for k, v in sorted(counts.items())],
    )


def dispatch(notes, out):
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    totals = defaultdict(Counter)
    for r in csv_rows(out / "vehicles.csv"):
        k = keys[r["report"]]
        assert (k["origin"] != r["report"]) == (r["role"] == "relay")
        if r["role"] == "relay":
            continue
        c = totals[r["arm"], r["cut"]]
        c["reports"] += 1
        c[r["role"] + "_role"] += 1
        if r["answer"]:
            c["correct" if r["answer"] == k["entity"] else "wrong"] += 1
        else:
            c["abstain"] += 1
            c[r["reason"]] += 1
    assert len(totals) == 4 and all(c["reports"] == 18 for c in totals.values())
    fields = [
        "reports",
        "witness_role",
        "mover_role",
        "correct",
        "wrong",
        "abstain",
        "ambiguous",
        "unknown",
        "conflict",
        "mismatch",
        "unsupported",
    ]
    save(
        out / "dispatch.csv",
        [
            {"arm": arm, "cut": cut, **{k: c[k] for k in fields}}
            for (arm, cut), c in totals.items()
        ],
    )


def run(s, notes, lab, prior, extension=False, contractions=False):
    extension = extension or contractions
    arms = ("pooled", "ties", "bonus", "strict", "compatible") if extension else ARMS
    folder = "contractions" if contractions else "extension" if extension else "results"
    out = lab / "output"
    assert (out / "frozen.csv").read_bytes() == (
        notes / "temporal-bindings" / folder / "frozen.csv"
    ).read_bytes()
    for r in csv_rows(out / "frozen.csv"):
        assert (
            sha(
                (
                    lab
                    if r["file"] in ("trace.csv", "dates.csv", "availability.csv")
                    else out
                )
                / r["file"]
            )
            == r["sha256"]
        )
    dispatch(notes, out)
    b = s / "beam-full-2026-12-17"
    target = {n: (g, reference(q)) for n, q, _, g in labels(b) if g}
    assert len(target) == 195
    dates = {
        r["slot"]: [int(r[k]) for k in ("year", "month", "day")]
        for r in csv_rows(lab / "dates.csv")
    }
    trace = defaultdict(list)
    for t in csv_rows(lab / "trace.csv"):
        trace[t["name"], t["side"]].append(t)
    gates = ["actor", "role", "action", "object", "time", "order"]
    if extension:
        status = {
            (r["name"], r["side"], r["slot"]): r
            for r in csv_rows(lab / "availability.csv")
        }
        availability = defaultdict(Counter)
        missing = []
    audit = []
    for name, (groups, points) in target.items():
        for side, g, point in zip("ab", groups, points, strict=True):
            pool = trace[name, side]
            source = [x for x in pool if int(x["turn"]) in g]
            dated = [x for x in source if compatible(dates[x["slot"]], point)]
            candidates = [x for x in dated if int(x["pooled"])]
            if extension and candidates:
                for k in gates[:-1]:
                    states = {
                        status[name, side, x["slot"]][k + "_state"] for x in candidates
                    }
                    state = next(
                        v
                        for v in ("match", "different", "source", "query", "both")
                        if v in states
                    )
                    availability[k][state] += 1
                    if k == "actor" and state in ("source", "both"):
                        missing.append(
                            min(
                                int(x["slot"])
                                for x in candidates
                                if status[name, side, x["slot"]]["actor_state"] == state
                            )
                        )
            good = [x for x in candidates if all(int(x[k]) for k in gates)]
            audit.append(
                {
                    "name": name,
                    "side": side,
                    "source": int(bool(source)),
                    "date": int(bool(dated)),
                    "pooled": int(bool(candidates)),
                    **{k: int(any(int(x[k]) for x in candidates)) for k in gates},
                    "all": int(bool(good)),
                    "safe": int(any(int(x["safe"]) for x in good)),
                    "full": int(
                        any(int(x["safe"]) and dates[x["slot"]][0] for x in good)
                    ),
                }
            )
    save(out / "audit.csv", sorted(audit, key=lambda r: (r["name"], r["side"])))
    save(
        out / "coverage.csv",
        [{k: sum(r[k] for r in audit) for k in audit[0] if k not in ("name", "side")}],
    )
    if extension:
        actor_audit(s, notes, missing, out)
        assert all(sum(c.values()) == 195 for c in availability.values())
        save(
            out / "availability.csv",
            [
                {
                    "field": field,
                    **{
                        k: c[k]
                        for k in ("match", "different", "source", "query", "both")
                    },
                }
                for field, c in availability.items()
            ],
        )
    panels = defaultdict(dict)
    calendar = defaultdict(Counter)
    predictions = csv_rows(out / "predictions.csv")
    previous = csv_rows(prior / "output/predictions.csv")
    for row in predictions + previous:
        name, arm = row["name"], row["arm"]
        metrics = Counter()
        if name in target:
            groups, points = target[name]
            for i, side in enumerate("ab"):
                t = int(row[side])
                hit = bool(t and t in groups[i])
                metrics["selected"] += bool(t)
                metrics["hit"] += hit
                metrics["wrong"] += bool(t and not hit)
                metrics["opposite"] += bool(t and not hit and t in groups[1 - i])
                metrics["abstain"] += not t
                if arm in arms:
                    metrics["date_hit"] += bool(
                        hit and compatible(dates[row[side + "_slot"]], points[i])
                    )
                    metrics["usable"] += int(row[side + "_usable"])
            metrics["both"] = int(metrics["hit"] == 2)
            assert name not in panels[arm]
            panels[arm][name] = metrics
        scope, num = name.rsplit("-", 1)
        for view, root in (
            ("original", b / "data"),
            ("corrected-v1", prior / "corrected"),
        ):
            c = calendar[arm, view]
            c["questions"] += 1
            c["all_issued"] += bool(row["days"])
            val = days(
                load(root / scope / "rubrics.json")["temporal_reasoning"][int(num) - 1][
                    "rubric"
                ][0]
            )
            if val is not None:
                c["labels"] += 1
                if row["days"]:
                    c["equal" if int(row["days"]) == val else "wrong"] += 1
                else:
                    c["abstain"] += 1
    assert len(panels) == len(arms) + 3 and all(
        len(values) == 195 for values in panels.values()
    )
    assert all(c["questions"] == 200 and c["labels"] == 121 for c in calendar.values())
    fields = ["questions", "all_issued", "labels", "equal", "wrong", "abstain"]
    save(
        out / "calendar.csv",
        [
            {"arm": a, "view": v, **{k: c[k] for k in fields}}
            for (a, v), c in calendar.items()
        ],
    )
    save(
        out / "summary.csv",
        [
            {
                "arm": arm,
                **{
                    k: sum(m[k] for m in rows.values())
                    if k in next(iter(rows.values()))
                    else ""
                    for k in [
                        "selected",
                        "hit",
                        "wrong",
                        "opposite",
                        "abstain",
                        "both",
                        "date_hit",
                        "usable",
                    ]
                },
            }
            for arm, rows in panels.items()
        ],
    )
    paired = []
    comparisons = (
        [("pooled", "ties"), ("pooled", "bonus")]
        if extension
        else [(k, "strict") for k in ("pooled", "checked", "compatible")]
    )
    if contractions:
        comparisons = []
        for row in csv_rows(notes / "temporal-bindings/extension/predictions.csv"):
            name = row["name"]
            if name not in target:
                continue
            groups = target[name][0]
            turns = [int(row[k]) for k in "ab"]
            hit = sum(bool(t and t in g) for t, g in zip(turns, groups, strict=True))
            panels["before_" + row["arm"]][name] = {
                "hit": hit,
                "wrong": sum(map(bool, turns)) - hit,
                "both": int(hit == 2),
            }
        comparisons = [("before_" + a, a) for a in arms]
    for arm, variant in comparisons:
        for metric in ("hit", "wrong", "both"):
            a, b1 = [
                {
                    name: r[metric] / (1 if metric == "both" else 2)
                    for name, r in panels[k].items()
                }
                for k in (arm, variant)
            ]
            paired.append(
                {
                    "base": arm,
                    **({"variant": variant} if extension else {}),
                    "metric": metric,
                    **interval(a, b1),
                }
            )
    save(out / "paired.csv", paired)


if __name__ == "__main__":
    run(
        *map(Path, sys.argv[1:5]),
        extension=sys.argv[5:] == ["--explore"],
        contractions=sys.argv[5:] == ["--contractions"],
    )
