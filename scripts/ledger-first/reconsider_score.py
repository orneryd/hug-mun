"""Use source mappings and both duration rubrics only after the prediction seal."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from parallel_search import passage
from qualified_follow import expanded
from reader import digest, load
from reconstruct_luna import inputs
from requery import index
from resolve_audit import labels


def police(notes, out):
    keys = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    totals = defaultdict(Counter)
    for r in csv_rows(out / "sightings.csv"):
        k = keys[r["report"]]
        if k["id"] != k["origin"]:
            continue
        c = totals[r["cut"]]
        c["reports"] += 1
        old, chosen, answer = [int(r[x]) for x in ("before", "chosen", "answer")]
        true = int(k["entity"][1:])
        c["fills"] += bool(chosen and not old)
        c["repairs"] += bool(old and old != true and chosen == true)
        c["lost"] += bool(old == true and chosen != true)
        c["unverified_leads"] += bool(chosen and not answer)
        c["unverified_wrong"] += bool(chosen and not answer and chosen != true)
        if answer:
            c["correct" if answer == true else "wrong"] += 1
        else:
            c["withheld"] += 1
            c[r["reason"]] += 1
    cols = [
        "reports",
        "fills",
        "repairs",
        "lost",
        "unverified_leads",
        "unverified_wrong",
        "correct",
        "wrong",
        "withheld",
        "ambiguous",
        "conflict",
        "unknown",
    ]
    assert len(totals) == 2 and all(c["reports"] == 18 for c in totals.values())
    save(
        out / "dispatch.csv",
        [{"cut": k, **{x: c[x] for x in cols}} for k, c in totals.items()],
    )


def score(s, notes, lab, prior, guard=False):
    out = lab / "output"
    assert sha(out / "frozen.csv") == sha(
        notes
        / "temporal-reconsider"
        / ("guarded" if guard else "results")
        / "frozen.csv"
    )
    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    police(notes, out)
    b = s / "beam-full-2026-12-17"
    targets = {n: (g, reference(q)) for n, q, _, g in labels(b) if g}
    partial = {
        r["name"]
        for r in csv_rows(notes / "temporal-fact-times/results/pairs.csv")
        if r["both_years"] == "0"
    }
    assert len(targets) == 195 and len(partial) == 19
    known = {
        key[1:]: i for i, (key, _) in enumerate(inputs(s, notes), 1) if key[0] == "beam"
    }
    contexts = {
        r["name"]: r
        for r in csv_rows(prior / "protected/output/retrieval.csv")
        if r["arm"] == "question"
    }
    last = question = None
    counts = defaultdict(Counter)
    metrics = defaultdict(dict)
    changes = []
    for r in csv_rows(out / "selections.csv"):
        n, arm, k = r["name"], r["arm"], r["side"]
        if n not in targets:
            continue
        scope = n.rsplit("-", 1)[0]
        if last != scope:
            last = scope
            raw = dict(load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json")))
        if question != n:
            question = n
            v = {t: passage(raw[t]) for t in map(int, contexts[n]["turns"].split())}
            assert digest(list(v.values())) == contexts[n]["context"]
            bank, _ = index(scope, v, known)
        uid, old = int(r["uid"]), int(r["old"])
        w = bank.get(uid // 2)
        assert int(r["turn"]) == (w.turn if w else 0)
        g, pts = targets[n]
        side = "ab".index(k)
        source = bool(w and w.turn in g[side])
        valid = bool(
            source
            and compatible([w.src["year"], *divmod(w.src["day"], 100)], pts[side])
        )
        code = n + k
        metrics[arm, "day"][code] = int(valid)
        metrics[arm, "source"][code] = int(source)
        if k == "b":
            for key in ("day", "source"):
                metrics[arm, key + "_pair"][n] = (
                    int(valid if key == "day" else source) * metrics[arm, key][n + "a"]
                )
        before = metrics["locked", "day"][code]
        changed = old != uid
        if changed:
            changes.append(
                {
                    "name": n,
                    "arm": arm,
                    "side": k,
                    "from": old,
                    "to": uid,
                    "added": r["new_turn"],
                    "old_source": metrics["locked", "source"][code],
                    "new_source": int(source),
                    "old_day": before,
                    "new_day": int(valid),
                    "verified": r["verified"],
                }
            )
        for group in ("all", "partial" if n in partial else "remaining"):
            c = counts[arm, group]
            c["n"] += 1
            c["selected"] += bool(uid)
            c["empty"] += not uid
            c["sources"] += source
            c["dates"] += valid
            c["verified"] += int(r["verified"])
            c["full_matches"] += bool(valid and w.src["year"])
            if k == "b":
                c["paired_sources"] += metrics[arm, "source_pair"][n]
                c["paired_dates"] += metrics[arm, "day_pair"][n]
            if changed:
                c["added_passage"] += int(r["new_turn"])
                if old:
                    c["replaced"] += 1
                    c[
                        ["wrong_to_wrong", "repair", "loss", "right_to_right"][
                            2 * before + int(valid)
                        ]
                    ] += 1
                else:
                    c["good_fill" if valid else "bad_fill"] += 1
    fields = [
        "n",
        "selected",
        "empty",
        "sources",
        "dates",
        "full_matches",
        "paired_sources",
        "paired_dates",
        "verified",
        "added_passage",
        "replaced",
        "repair",
        "loss",
        "wrong_to_wrong",
        "right_to_right",
        "good_fill",
        "bad_fill",
    ]
    assert [
        counts["locked", "all"][x]
        for x in ("n", "sources", "dates", "paired_sources", "paired_dates")
    ] == [390, 123, 109, 32, 29]
    save(
        out / "summary.csv",
        [
            {"arm": a, "split": k, **{f: c[f] for f in fields}}
            for (a, k), c in counts.items()
        ],
    )
    save(out / "changes.csv", changes)
    save(
        out / "paired.csv",
        [
            {
                "from": a,
                "to": b2,
                "outcome": k,
                **interval(metrics[a, k], metrics[b2, k]),
            }
            for a, b2 in (
                [("locked", "guard")]
                if guard
                else [("locked", "added"), ("locked", "open"), ("added", "open")]
            )
            for k in ("source", "day", "source_pair", "day_pair")
        ],
    )
    totals = defaultdict(Counter)
    for r in csv_rows(out / "predictions.csv"):
        n, arm = r["name"], r["arm"]
        scope, num = n.rsplit("-", 1)
        assert contexts[n]["context"] == r["context"]
        for view, root in [
            ("original", b / "data"),
            ("corrected-v1", prior / "prior/prior/prior/prior/prior/corrected"),
        ]:
            text = load(root / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
            for mode, parser in [("strict", days), ("expanded", expanded)]:
                c = totals[arm, view, mode]
                gold = parser(text)
                sent = bool(r["days"])
                c["panel"] += 1
                c["outside"] += gold is None and sent
                if gold is None:
                    continue
                c["labels"] += 1
                ok = sent and int(r["days"]) == gold
                c["right"] += ok
                c["supported"] += bool(ok and metrics[arm, "day_pair"].get(n))
                c["wrong"] += sent and not ok
                c["withheld"] += not sent
    assert len(totals) == (8 if guard else 12) and all(
        c["panel"] == 200 and c["labels"] == (121 if m == "strict" else 150)
        for (_, _, m), c in totals.items()
    )
    save(
        out / "calendar.csv",
        [{"arm": a, "view": v, "mode": m, **c} for (a, v, m), c in totals.items()],
    )


if __name__ == "__main__":
    assert sys.argv[5:] in ([], ["--guard"])
    score(*map(Path, sys.argv[1:5]), guard=bool(sys.argv[5:]))
