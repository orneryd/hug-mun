"""Offline alternative ranking. Search leads have no path to typed observations."""

import sys
from collections import Counter
from pathlib import Path

from clauses import csv_rows
from competing_audit import summarize
from fields_trial import event, key, refs
from joint_diagnostic import candidates
from joint_refs import tokens
from measure import save
from reader import load
from request_ingest import HEAD
from request_trial import listed, suggestions, verify, view
from resolve_audit import labels


def inventory(fields, lab, notes):
    counts = []
    for r in csv_rows(lab / "inventory.csv"):
        f = r["scope"] + ".json"
        prior = {key(x) for x in load(fields / "store" / f) if x["safe"]}
        patch = load(lab / "roles" / f)
        changes = {
            (int(turn), x["lo"], x["hi"])
            for turn, blocks in patch.items()
            for _, rows in blocks
            for x in rows
        }
        assert len(changes) == int(r["assertions"])
        counts.append(
            {
                "scope": r["scope"],
                "overlap": len(changes & prior),
                "additional": len(changes - prior),
            }
        )
    save(notes / "overlap.csv", counts)
    print(
        "old and new spans",
        sum(x["overlap"] for x in counts),
        sum(x["additional"] for x in counts),
    )


def run(root, fields, lab, base, notes):
    inventory(fields, lab, notes)
    rows = {(x["name"], x["arm"]): x for x in csv_rows(notes / "selection.csv")}
    packets = load(lab / "fields/packets.json")
    prev = None
    ranks = []
    losses = []
    checks = []
    arms = ["fields", "split_extra", "union_extra", "third"]
    for n, _, _, g in labels(base):
        if not g:
            continue
        scope = n.rsplit("-", 1)[0]
        if scope != prev:
            f = scope + ".json"
            raw = dict(load(root / "inputs" / f))
            index = {key(x): x for x in load(fields / "store" / f)}
            changes = load(lab / "roles" / f)
            prev = scope
        p = packets[n]
        parsed = refs(scope, p["question"])
        old = [
            x | {"row": event(index[key(x)]), "words": tokens(x["text"])}
            for x in candidates(scope, p, raw, "split")
        ]
        clean = view(scope, p, raw, index, changes)
        old_choices = suggestions(parsed, old)
        new_choices = suggestions(parsed, clean)
        first = rows[n, "fields"]
        orig = [tuple(map(int, z.split("/"))) for z in first["pairs"].split()]
        baseline = listed(orig, old_choices, checks)
        assert " ".join(f"{a}/{b}" for a, b in baseline) == rows[n, "third"]["pairs"]
        for arm, pairs in zip(
            arms,
            [
                orig,
                listed(orig, new_choices, checks),
                listed(orig, new_choices + old_choices, checks),
                baseline,
            ],
            strict=True,
        ):
            hits = [u in g[0] and v in g[1] for u, v in pairs]
            ranks.append(
                {
                    "name": n,
                    "arm": arm,
                    "first": int(any(hits[:1])),
                    "hit": int(any(hits)),
                    "pairs": " ".join(f"{u}/{v}" for u, v in pairs),
                }
            )
        if first["top_one"] == "1" and rows[n, "split"]["top_one"] == "0":

            def status(t, clean=clean, raw=raw, changes=changes):
                if any(x["turn"] == t for x in clean):
                    return "retained"
                blocks = changes.get(str(t), [])
                if any(HEAD.match(raw[t][f[0] : f[3]]) for f, _ in blocks):
                    return "opening"
                if any(f[2] < f[3] for f, _ in blocks):
                    return "trailing"
                return "other"

            a, b = orig[0]
            losses.append(
                {
                    "name": n,
                    "first": status(a),
                    "second": status(b),
                    "missing": int(status(a) != "retained" or status(b) != "retained"),
                }
            )
    verify(lab, checks)
    save(notes / "losses.csv", losses)
    save(notes / "alternatives.csv", ranks)
    summarize(ranks, ["first", "hit"], notes / "association.csv", arms)
    print(
        "losses",
        len(losses),
        sum(x["missing"] for x in losses),
        Counter(x[k] for x in losses for k in ["first", "second"]),
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
