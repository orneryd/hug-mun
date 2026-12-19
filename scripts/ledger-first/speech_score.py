"""Join masked audit labels only after checking the predictions' hashes."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

from answer_passages import roles
from answer_score import dispatch, score
from attach_infer import contexts
from clauses import csv_rows
from frame_score import interval
from group_compare import keyed
from measure import save
from reader import digest, load
from speech_panel import panel
from speech_roles import project
from speech_trial import categories, test_row, verify


def evaluate(b, gn, base, out, gate, n, an, rn):
    score(b, gn, base, out)
    dispatch(gn, out / "tail")
    old = keyed(gate / "results/decisions.csv", "name", "arm", "method")
    new = keyed(out / "decisions.csv", "name", "arm", "method")
    fields = keyed(out / "roles.csv", "uid")
    for (name, arm, _), x in new.items():
        previous = old[name, arm, "explicit"]
        assert all(
            previous["lead" + s] == x["lead" + s]
            and previous["role" + s] == x["role" + s]
            for s in "AB"
        )
    audit = []
    masked = panel(gate, base)
    for i, ((_, name, side, uid, _), label) in enumerate(
        zip(masked, csv_rows(n / "review.csv"), strict=True), 1
    ):
        assert label["index"] == str(i)
        assert old[name, "prior", "explicit"]["stage" + side] == "no_role"
        info = fields[str(uid),]
        for method in ("split", "fields", "agreement"):
            result = new[name, "prior", method]
            assert int(result["lead" + side]) == uid
            audit.append(
                {
                    "index": i,
                    "name": name,
                    "side": side,
                    "uid": uid,
                    "method": method,
                    "year": info["has_year"],
                    "expected": label["role"],
                    "prediction": info[method],
                    "stage": result["stage" + side],
                }
            )
    save(out / "reviewed.csv", audit)
    summary = []
    for method in ("split", "fields", "agreement"):
        items = [r for r in audit if r["method"] == method]
        counts = Counter()
        clusters = defaultdict(lambda: [0, 0])
        for r in items:
            c = r["prediction"]
            target = r["expected"]
            recovered = c == target and target in ("O", "P", "D")
            ok = r["stage"] in ("partial", "full")
            counts["promoted"] += any(k in c for k in "OPD")
            counts["matching"] += recovered
            counts["matching_missing_year"] += recovered and r["year"] == "0"
            counts["accepted"] += ok
            counts["accepted_matching"] += ok and recovered
            counts["accepted_full_matching"] += r["stage"] == "full" and recovered
            counts["observed"] += "O" in c
            counts["false_observed"] += "O" in c and target != "O"
            scope = r["name"].rsplit("-", 1)[0]
            clusters[scope][0] += recovered
            clusters[scope][1] += 1
        lo, hi = interval(clusters)
        summary.append(
            {
                "method": method,
                "n": len(items),
                "distinct": len({r["uid"] for r in items}),
                **counts,
                "scopes": len(clusters),
                "low_pct": lo,
                "high_pct": hi,
            }
        )
    save(out / "recovery.csv", summary)
    controls(base, out, an, rn, fields)


def controls(base, out, an, rn, fields):
    examples = csv_rows(base / "output/examples.csv")
    checks = []
    tests = []
    for group, path in (
        ("control", an / "controls.json"),
        ("extra", rn / "extra.json"),
    ):
        for i, (text, targets) in enumerate(load(path), 1):
            for (stamp, words), want in zip(contexts(text), targets, strict=True):
                a, _, m, d, y = stamp
                selected = [
                    x
                    for x in examples
                    if x["set"] == group
                    and int(x["case"]) == i
                    and int(x["offset"]) == a
                ]
                assert len(selected) == 2
                mid = words.index("TARGET")
                r = {
                    "window": " ".join(words[max(mid - 14, 0) : mid + 15]),
                    "month": m,
                    "day": d,
                    "year": y,
                    "attached": " / ".join(x["guarded"] for x in selected),
                }
                _, pred, x, _ = project(r)
                checks.append(test_row(x, pred))
                tests.append(
                    {
                        "panel": group,
                        "case": i,
                        "offset": a,
                        "want": want.split("|")[0],
                        "explicit": categories(roles(r, True)),
                        **{method: categories(k) for method, k in pred.items()},
                    }
                )
    verify(checks)
    spot = keyed(an / "spot-key.csv", "key")
    for r in load(base / "records.json"):
        key = digest([r["scope"], r["turn"], r["start"]])
        if (key,) in spot:
            row = fields[str(r["uid"]),]
            tests.append(
                {
                    "panel": "spot",
                    "case": r["uid"],
                    "offset": r["start"],
                    "want": spot[key,]["status"],
                    "explicit": categories(roles(r, True)),
                    "split": row["split"],
                    "fields": row["fields"],
                    "agreement": row["agreement"],
                }
            )
    assert len(tests) == 66
    save(out / "checks.csv", tests)
    stats = []
    for panel_name in ("control", "extra", "spot"):
        rows = [x for x in tests if x["panel"] == panel_name]
        for method in ("explicit", "split", "fields", "agreement"):
            stats.append(
                {
                    "panel": panel_name,
                    "method": method,
                    "n": len(rows),
                    "observations": sum("O" in x["want"] for x in rows),
                    "kept": sum("O" in x[method] and "O" in x["want"] for x in rows),
                    "false": sum(
                        "O" in x[method] and "O" not in x["want"] for x in rows
                    ),
                    "new_false": sum(
                        "O" in x[method]
                        and "O" not in x["want"]
                        and "O" not in x["explicit"]
                        for x in rows
                    ),
                }
            )
    save(out / "controls.csv", stats)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
