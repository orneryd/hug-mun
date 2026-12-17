"""Retrospective audit of existing BEAM pair hypotheses. No identity labels or model calls."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from chain_ingest import key
from clauses import NOTES, csv_rows
from identity import RISK, anchor, kernel, proposals
from measure import save, sha
from minimum_evidence import mention, resolver, trial
from reader import digest, load


def raw_reference(r):
    return mention(
        [], source=r["source"], kind=r["kind"], scope=r["scope"], owner=r["owner"]
    )


def reasons(msgs, records, pairs):
    details = {}
    qualifiers = defaultdict(set)
    risk = set()
    for row in records:
        text = msgs[row["src"]][row["start"] : row["stop"]]
        found = anchor(row, text)
        if not found:
            continue
        head, detail = found
        details[key(row["src"], row["start"])] = detail
        if detail:
            qualifiers[head].add(detail)
        if RISK.search(text):
            risk.add(head)
    counts = Counter()
    for p in pairs:
        k = p["a"]["kind"]
        variants = len(qualifiers[k]) > 1
        flagged = k in risk
        assert p["ambiguous"] == (variants or flagged)
        if p["ambiguous"]:
            counts[
                "both" if variants and flagged else "variants" if variants else "risk"
            ] += 1
            a, b = (details[p[n]["source"]] for n in ("a", "b"))
            counts[
                "no_detail"
                if not (a or b)
                else "one_detail"
                if not (a and b)
                else "same_detail"
                if a == b
                else "different_detail"
            ] += 1
    return counts


def run(root, out):
    frozen = {r["key"]: r for r in csv_rows(NOTES / "ledger-identity" / "stores.csv")}
    reports = []
    with kernel() as baseline, resolver() as gate:
        for src in csv_rows(NOTES / "ledger-query" / "datasets.csv"):
            scope = src["key"]
            before = frozen.pop(scope)
            data = root / "inputs" / (scope + ".json")
            observations = root / "parsed" / (scope + ".jsonl")
            assert sha(data) == src["input_sha"] and sha(observations) == src["hash"]
            msgs = dict(load(data))
            with observations.open() as f:
                records = [json.loads(line) for line in f]
            pairs = list(proposals(scope, msgs, records))
            decisions = baseline(pairs)["decisions"]
            assert before["policy_sha"] == digest([pairs, decisions])
            reasons_seen = reasons(msgs, records, pairs)
            # Hypothetically force an affirmative vote on every pair, even deferred
            # ones, to test whether it can manufacture a binding on its own.
            tests = [trial(raw_reference(p["a"]), raw_reference(p["b"])) for p in pairs]
            results = gate(trials=tests)["trials"]
            assert all(
                r["verdict"] == "candidate" and not r["history"] for r in results
            )
            assert sum(
                reasons_seen[k] for k in ("variants", "risk", "both")
            ) == decisions.count("review")
            cols = (
                "variants",
                "risk",
                "both",
                "no_detail",
                "one_detail",
                "same_detail",
                "different_detail",
            )
            reports.append(
                {
                    "key": scope,
                    "proposed": len(pairs),
                    "review": decisions.count("review"),
                    **{k: reasons_seen[k] for k in cols},
                    "verified": sum(r["verdict"] == "verified" for r in results),
                    "policy_sha": before["policy_sha"],
                }
            )
    assert len(reports) == 100 and not frozen
    save(out / "transfer.csv", reports)
    print(
        {
            k: sum(r[k] for r in reports)
            for k in reports[0]
            if k not in ("key", "policy_sha")
        }
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
