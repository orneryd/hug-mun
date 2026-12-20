"""Evaluation only. Authenticate the policy decisions before loading labels."""

import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from activity_instance_trial import ID
from attach_score import compatible, reference
from clauses import csv_rows
from competing_audit import interval
from elapsed_score import reports
from hint_duration import days
from identity_slots_dates import verify
from measure import save, sha
from qualified_follow import expanded
from reader import load
from recursive_reports import READERS, STUDY
from report_answers import prepare
from resolve_audit import labels
from source_reader_score import outcome

POLICIES = ("prior", "wide", "instance", "strict", "retain")


def assess_reports(notes, lab, worlds):
    reports(notes, lab)
    for f in ("clocks.csv", "motion.csv"):
        assert sha(lab / f) == sha(worlds / f)
    key = {r["id"]: r for r in csv_rows(notes / "temporal-agreement/routes-key.csv")}
    records = csv_rows(lab / "pairs.csv")
    rows = []
    for cut, policy in product(("arrival", "final"), ("words", "vehicle")):
        count = Counter()
        for r in records:
            if r["cut"] != cut:
                continue
            a, b = key[r["a"]], key[r["b"]]
            if any(x["origin"] != x["id"] for x in (a, b)):
                assert r["relay"] == "1" and not int(r[policy])
                count["relay"] += 1
                continue
            assert r["relay"] == "0"
            same = a["entity"] == b["entity"]
            linked = int(r[policy])
            count["n"] += 1
            count["positive"] += same
            count["correct"] += linked and same
            count["false_link"] += linked and not same
            count["miss"] += not linked and same
            count["unlinked"] += not linked
            count["opposing_ids"] += linked and int(r["opposed"])
        assert count["n"] == 153 and count["relay"] == 37
        rows.append(dict(cut=cut, policy=policy, **count))
    save(lab / "vehicle.csv", rows)


def coverage(s, notes, prior, worlds, lab):
    pools = defaultdict(list)
    for r in csv_rows(lab / "options.csv"):
        pools[r["name"], r["arm"]].append(r)
    baseline = {(x["name"], x["arm"]): x for x in csv_rows(worlds / "cross/hits.csv")}
    refs = {n: (g, reference(q)) for n, q, _, g in labels(s / "beam-full-2026-12-17")}
    rows = []
    for name, arm, bank, _, _, _ in prepare(s, notes, prior, STUDY, READERS):
        groups, points = refs[name]
        if not groups:
            continue
        pool = pools[name, arm]

        def matched(r, groups=groups, points=points, bank=bank):
            for k, h, g, p in zip("ab", "ij", groups, points, strict=True):
                x = bank[int(r[k]) - 1]
                if x["turn"] not in g or not compatible(x["dates"][int(r[h]) - 1], p):
                    return False
            return True

        hits = [r for r in pool if matched(r)]
        row = {
            "name": name,
            "arm": arm,
            "n": len(pool),
            "available": int(bool(hits)),
            "eligible": int(any(r["eligible"] == "2" for r in hits)),
            "anchored": int(any(r["anchor"] == "1" for r in hits)),
        }
        for col in POLICIES:
            row[col] = int(any(int(r[col]) for r in hits))
            row[col + "_first"] = int(any(r[col] == "1" for r in hits))
        check = baseline.pop((name, arm))
        assert (row["prior"], row["prior_first"]) == (
            int(check["two"]),
            int(check["top"]),
        )
        rows.append(row)
    assert len(rows) == 390 and not baseline
    save(lab / "hits.csv", rows)
    metrics = []
    for arm in READERS:
        subset = [r for r in rows if r["arm"] == arm]

        def values(k, subset=subset):
            return {r["name"]: r[k] for r in subset}

        for key in list(rows[0])[3:]:
            for base in (
                ("prior", "wide")
                if key == "instance"
                else ("prior_first" if key.endswith("_first") else "prior",)
            ):
                metrics.append(
                    dict(
                        arm=arm,
                        policy=key,
                        baseline=base,
                        matched=sum(values(key).values()),
                        **interval(values(base), values(key)),
                    )
                )
    save(lab / "coverage.csv", metrics)
    return {(r["name"], r["arm"]): r for r in rows}


def numeric(s, prior, lab, hits):
    data = csv_rows(lab / "answers.csv")
    answers = {(r["name"], r["arm"], r["method"]): r for r in data}
    assert len(answers) == len(data) == 2000
    results = []
    changes = []
    for view, path in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", prior / "corrected"),
    ):
        texts = {}
        for name in sorted({r["name"] for r in data}):
            scope, num = name.rsplit("-", 1)
            texts[name] = load(path / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
        for scale, parse, count in (("expanded", expanded, 150), ("narrow", days, 121)):
            labels = {n: parse(t) for n, t in texts.items() if parse(t) is not None}
            assert len(labels) == count
            for arm, col in product(
                READERS, ("checked", "conditional", "backed", "backed90")
            ):
                baseline = (
                    "conditional" if col in ("conditional", "backed90") else "checked"
                )

                def vals(policy, field, arm=arm, labels=labels):
                    return {
                        n: outcome(answers[n, arm, policy][field], v)
                        for n, v in labels.items()
                    }

                before = vals("prior", baseline)
                for policy in POLICIES:
                    after = vals(policy, col)
                    c = Counter(after.values())
                    comp = interval(
                        *(
                            {k: int(v == "right") for k, v in row.items()}
                            for row in (before, after)
                        )
                    )
                    details = {
                        "view": view,
                        "scale": scale,
                        "arm": arm,
                        "field": col,
                        "method": policy,
                    }
                    results.append(
                        dict(
                            **details,
                            right=c["right"],
                            wrong=c["wrong"],
                            withheld=c["withheld"],
                            supported=sum(
                                v == "right"
                                and hits.get((n, arm), {}).get(policy + "_first", 0)
                                for n, v in after.items()
                            ),
                            added_errors=sum(
                                v == "wrong" and before[n] != "wrong"
                                for n, v in after.items()
                            ),
                            **comp,
                        )
                    )
                    if scale == "expanded":
                        for n, v in after.items():
                            if before[n] != v:
                                changes.append(
                                    dict(**details, name=n, before=before[n], after=v)
                                )
    save(lab / "scores.csv", results)
    save(lab / "changes.csv", changes)


def score(s, notes, prior, worlds, lab):
    verify(notes, lab, "seal.csv", ID)
    assess_reports(notes, lab, worlds)
    numeric(s, prior, lab, coverage(s, notes, prior, worlds, lab))


if __name__ == "__main__":
    score(*map(Path, sys.argv[1:]))
