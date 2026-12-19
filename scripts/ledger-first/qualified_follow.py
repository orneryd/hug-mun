"""Exploratory evidence queries and label sensitivity. No change to answers."""

import re
import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from client import DB
from competing_audit import interval
from hint_duration import days
from measure import save, sha
from qualified_rules import clean, core, mention
from qualified_trial import check_row, contexts, evidence
from question_audit import proposals, valid
from reader import load
from reconstruct_luna import inputs


def expanded(t):
    return days(
        re.sub(r"^LLM response should mention: ", "LLM response should state: ", t)
    )


def topic(text):
    m = re.fullmatch(r"the ([a-z0-9 ]+) date", clean(text))
    if m and len(core(m[1]).split()) >= 2:
        return core(m[1])
    return ""


def triples(ws):
    # Adjacent word triples in the 12 tokens just before the date.
    j = ws.index("TARGET")
    words = [clean(w) for w in ws[max(0, j - 12) : j]]
    return {
        tuple(words[i : i + 3])
        for i in range(len(words) - 2)
        if all(w.isalpha() and w != "other" for w in words[i : i + 3])
    }


def leads(s, notes, lab, prior):
    bank = defaultdict(dict)
    tokens = {}
    for i, (k, words) in enumerate(inputs(s, notes), 1):
        if k[0] == "beam":
            _, scope, t, _, _, m, d, y = k
            bank[scope, t][i] = mention(scope, t, m, d, y, words)
            tokens[i] = words
    names = {}
    for name, _, words, x in proposals(
        s / "temporal-independent-v1/split/packets.json",
        notes / "temporal-actions/literal.csv",
    ):
        for k in "ab":
            r = x[k]
            names[name, k] = (
                topic(" ".join(words[r["lo"] - 1 : r["hi"]])) if valid(r) else ""
            )
    selected = defaultdict(list)
    for r in csv_rows(lab / "output/audit.csv"):
        selected[r["name"]].append(r)
    candidates = []
    edges = []
    lookup = []
    for name, scope, turns in contexts(s, notes):
        visible = {u: f for t in turns for u, f in bank[scope, t].items()}
        for uid, src in visible.items():
            _, _, year, keep, _ = check_row(src, visible, max(turns), True, True)
            if keep:
                edges.append(
                    {
                        "scope": name,
                        "topic": src["event"].split("/", 1)[1],
                        "uid": uid,
                        "day": src["day"],
                        "year": year,
                        "condition": src["condition"],
                    }
                )
        for r in selected[name]:
            uid = int(r["uid"])
            src = visible[uid]
            if name in {e["scope"] for e in edges}:
                lookup.append((name, r["side"], uid, names[name, r["side"]]))
            if src["year"] or not int(r["same_day"]):
                continue
            same = {
                j: m
                for j, m in visible.items()
                if m["year"] and m["turn"] != src["turn"] and m["day"] == src["day"]
            }
            assert len(same) == int(r["same_day"])
            linked = [j for j in same if triples(tokens[uid]) & triples(tokens[j])]
            candidates.append(
                {
                    "name": name,
                    "side": r["side"],
                    "uid": uid,
                    "same_day": len(same),
                    "distinct_years": len({d["year"] for d in same.values()}),
                    "overlap_slots": " ".join(map(str, sorted(linked))),
                    "promoted": int(r["filled"]),
                }
            )
    save(lab / "output/overlap.csv", candidates)
    records = []
    with DB(prior / "prior/prior/prior/ledgerprobe", lab / "leads.log") as db:
        db.run(
            """UNWIND $rows AS r CREATE (:Schedule {scope:r.scope,topic:r.topic,uid:r.uid,day:r.day,year:r.year})
              -[:CONDITIONAL_SCHEDULE]->(:Prerequisite {phrase:r.condition})""",
            {"rows": edges},
        )
        for name, k, uid, term in lookup:
            got = db.run(
                """MATCH (p:Schedule {scope:$scope,topic:$topic,uid:$uid})-[:CONDITIONAL_SCHEDULE]->(c:Prerequisite)
                 WHERE c.phrase <> '' RETURN p.day,p.year,c.phrase""",
                {"scope": name, "topic": term, "uid": uid},
            )
            want = [
                [r["day"], r["year"], r["condition"]]
                for r in edges
                if (r["scope"], r["uid"], r["topic"]) == (name, uid, term)
            ]
            assert got == want
            records.append(
                {
                    "name": name,
                    "side": k,
                    "uid": uid,
                    "date_phrase": int(bool(term)),
                    "qualified": len(got),
                }
            )
        # Isolate the constructed positive. No raw reports or labels are added.
        src = mention(
            "control",
            1,
            3,
            8,
            0,
            ["We", "finished", "the", "Atlas", "trial", "on", "TARGET"],
        )
        donor = mention(
            "control",
            2,
            3,
            8,
            2024,
            ["We", "finally", "finished", "the", "Atlas", "trial", "on", "TARGET"],
        )
        _, ids, y, _, ok = check_row(src, {2: donor}, 2, True, True)
        assert ids == {2} and y == 2024 and ok
        evidence(
            db,
            [
                {
                    "uid": "control/1",
                    "source": 2,
                    "rel": "CORROBORATED_BY",
                    "qualification": "",
                    "day": src["day"],
                    "year": y,
                }
            ],
        )
    save(lab / "output/lookup.csv", records)


def run(s, notes, lab, prior):
    out = lab / "output"
    assert sha(out / "frozen.csv") == sha(
        notes / "temporal-qualified/results/frozen.csv"
    )
    for r in csv_rows(out / "frozen.csv"):
        assert sha(out / r["file"]) == r["sha256"]
    leads(s, notes, lab, prior)
    results = []
    pairs = {r["name"] for r in csv_rows(prior / "amended/output/pairs.csv")}
    for view, root in (
        ("original", s / "beam-full-2026-12-17/data"),
        ("corrected-v1", prior / "prior/prior/prior/corrected"),
    ):
        scores = defaultdict(dict)
        wrong = defaultdict(int)
        withheld = defaultdict(int)
        for r in csv_rows(out / "predictions.csv"):
            n, arm = r["name"], r["arm"]
            scope, num = n.rsplit("-", 1)
            text = load(root / scope / "rubrics.json")["temporal_reasoning"][
                int(num) - 1
            ]["rubric"][0]
            gold = expanded(text)
            if gold is None:
                assert not r["days"]
                continue
            sent = r["days"] != ""
            exact = sent and int(r["days"]) == gold
            scores[arm][n] = int(exact and n in pairs)
            wrong[arm] += sent and not exact
            withheld[arm] += not sent
        for arm, score in scores.items():
            results.append(
                {
                    "view": view,
                    "arm": arm,
                    "supported": sum(score.values()),
                    "wrong": wrong[arm],
                    "withheld": withheld[arm],
                    **interval(scores["baseline"], score),
                }
            )
    save(out / "sensitivity.csv", results)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
