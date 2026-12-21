"""Offline source-position audit. A link never verifies a contradiction or identity."""

import ast
import json
import sys
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from runpy import run_path

from dialogue_pack import chats
from dual_pack import sources
from measure import save
from reader import load
from temporal_overlay import FIXES, correct

# ordering/score.py already occupies the "score" module name.
check = run_path(str(Path(__file__).resolve().parents[1] / "evidence-hold/score.py"))[
    "check"
]
STAGES = ("candidate", "exact", "nli", "hold")


def frozen(folder, field):
    records = {}
    filename = "links.jsonl" if field == "links" else "results.jsonl"
    with (folder / filename).open() as lines:
        for line in lines:
            r = json.loads(line)
            assert r["scope"] not in records
            records[r["scope"]] = r[field]
    assert len(records) == 100
    return records


def graph(rows, known):
    stages = {s: set() for s in STAGES}
    for a, b, stage in rows or []:
        assert a != b and a in known and b in known
        stages[stage].add(frozenset((a, b)))
    return stages


def reachable(edges, roots):
    # Always intersect the original seeds. Reusing a newly reached endpoint
    # would let A--B and B--C smuggle in C without direct evidence from A.
    return {pair for pair in edges if pair & roots}


def endpoints(edges):
    return {k for pair in edges for k in pair}


def link_counts(pairs, refs, seeds):
    covered = refs & endpoints(pairs)
    cited = [pair for pair in pairs if pair <= refs]
    return {
        "with_link": bool(pairs),
        "any_cited": bool(covered),
        "both_in_one_pair": bool(cited),
        "both_already_selected": any(p <= seeds for p in cited),
        "pair_visits": len(pairs),
        "usable_pair_visits": len(pairs) if refs else 0,
        "both_cited_pair_visits": len(cited),
        "all_cited_linked": bool(refs and refs == covered),
        "unique_citations": len(refs),
        "linked_citations": len(covered),
    }


def reach_counts(roots, links, refs, control):
    extended = roots | endpoints(links)
    new = extended - roots
    return {
        "sources": len(extended),
        "added": len(new),
        "added_usable": len(new) if refs else 0,
        "added_cited": len(new & refs),
        "unique_citations": len(refs),
        "covered_citations": len(refs & extended),
        "any_cited": bool(refs & extended),
        "complete": bool(refs and refs <= extended),
        "completed_by_link": refs <= extended and not refs <= roots,
        "gained_vs_prior": refs <= extended and not refs <= control,
        "lost_vs_prior": refs <= control and not refs <= extended,
    }


def shortlists(row):
    cut = row["before"]
    guided = set(row["guided"][:cut])
    prefix = set(row["wide"][:cut])
    assert len(guided) == len(prefix) == cut
    return {"prefix": prefix, "guided": guided, "wide": set(row["wide"])}


def audit(s, out):
    if not __debug__:
        raise RuntimeError("Run without -O")
    current = frozen(out, "answers")
    prior = frozen(s / "evidence-hold-v1", "answers")
    links = frozen(out, "links")
    totals = defaultdict(Counter)
    changed = set()
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        known = set()
        for i, t in enumerate(turns, 1):
            user = t["role"] == "user"
            index[t["id"]].append(("u" if user else "a") + str(i))
            if user:
                known.add(f"u{i}")
        stages = graph(links.pop(scope), known)
        original = ast.literal_eval(labels)
        overlay = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
        blind = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")
        assert list(original) == list(overlay) and len(original) == 10
        tasks = [
            (c, i, q) for c, items in original.items() for i, q in enumerate(items, 1)
        ]
        for (cat, i, q), query, row, old in zip(
            tasks, blind, current.pop(scope), prior.pop(scope), strict=True
        ):
            _, actual = check(row, known)
            _, baseline = check(old, known)
            assert row["base"] == old["base"]
            seeds, previous = shortlists(row), shortlists(old)
            assert len(overlay[cat]) == len(original[cat]) == 2
            alt = overlay[cat][i - 1]
            assert q["question"] == query["question"] == alt["question"]
            key = (scope, i)
            if cat == "temporal_reasoning" and key in FIXES:
                assert alt == correct(key, q, turns) and alt != q
                changed.add(key)
            else:
                assert alt == q
            raw = q.get("source_chat_ids")
            assert alt.get("source_chat_ids") == raw
            status, refs = sources(raw, index)
            assert sources(alt.get("source_chat_ids"), index) == (status, refs)

            def count(table, arm, stage, metrics, cat=cat, refs=refs):
                for group in (cat, "all"):
                    c = totals[table, group, arm, stage]
                    c.update(questions=1, usable=bool(refs), multiple=len(refs) > 1)
                    c.update(metrics)

            control = previous["wide"]
            for name, trial, disputes in (
                ("prior", previous, baseline),
                ("current", seeds, actual),
            ):
                a, b = trial["prefix"], trial["guided"]
                count(
                    "matched",
                    name,
                    "before",
                    {
                        "sources": len(a),
                        "prefix_complete": bool(refs and refs <= a),
                        "guided_complete": bool(refs and refs <= b),
                        "only_prefix": refs <= a and not refs <= b,
                        "only_guided": refs <= b and not refs <= a,
                    },
                )
                count(
                    "expansion",
                    name + "_wide",
                    "none",
                    reach_counts(trial["wide"], (), refs, control),
                )
                count(
                    "expansion",
                    name + "_guided",
                    "none",
                    reach_counts(b, (), refs, control),
                )
                # These are actual connected-component hits, not one-hop approvals.
                count(
                    "expansion",
                    name + "_guided",
                    "graph",
                    reach_counts(b, disputes, refs, control),
                )
            for stage, edges in stages.items():
                for name in ("ingest", "guided", "wide"):
                    roots = seeds.get(name, set())
                    pairs = edges if name == "ingest" else reachable(edges, roots)
                    count("links", name, stage, link_counts(pairs, refs, roots))
                    if name != "ingest":
                        count(
                            "expansion",
                            "current_" + name,
                            stage,
                            reach_counts(roots, pairs, refs, control),
                        )
                count(
                    "expansion",
                    "prior_wide",
                    stage,
                    reach_counts(control, reachable(edges, control), refs, control),
                )
    assert not current and not prior and not links and changed == FIXES.keys()
    tables = defaultdict(list)
    for (table, cat, arm, stage), counts in sorted(totals.items()):
        if cat == "all":
            assert (counts["questions"], counts["usable"]) == (2000, 1444)
        row = dict(category=cat, arm=arm, stage=stage, **counts)
        if table == "expansion":
            row["mean_added"] = counts["added"] / counts["questions"]
        if arm == "ingest":
            row["both_already_selected"] = ""
        tables[table].append(row)
    for table, rows in tables.items():
        save(out / f"anchor-{table}.csv", rows)


class OneHopTest(unittest.TestCase):
    def test_paths(self):
        a, b, c = "u1", "u3", "u5"
        links = graph(
            [(a, b, "exact"), (b, a, "exact"), (b, c, "candidate"), (b, c, "exact")],
            {a, b, c},
        )
        self.assertEqual(len(links["exact"]), 2)
        self.assertFalse(reachable(links["candidate"], {a}))
        reached = reachable(links["exact"], {a})
        self.assertEqual(endpoints(reached), {a, b})
        self.assertTrue(reach_counts({a}, reached, {a, b}, {a})["completed_by_link"])
        self.assertFalse(reach_counts({a}, reached, {a, c}, {a})["complete"])

    def test_disjoint_pairs(self):
        links = {frozenset(("a", "b")), frozenset(("c", "d"))}
        counts = link_counts(links, {"a", "c"}, {"a", "c"})
        self.assertTrue(counts["all_cited_linked"])
        self.assertFalse(counts["both_in_one_pair"])
        self.assertFalse(reach_counts({"a"}, links, set(), set())["complete"])
        self.assertTrue(
            link_counts(links, {"a", "b", "c"}, {"a", "b"})["both_already_selected"]
        )


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        unittest.main(argv=sys.argv[:1])
    else:
        audit(*map(Path, sys.argv[1:]))
