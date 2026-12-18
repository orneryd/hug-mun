"""Build a support inventory before scoring. Do not invent independent BEAM authors."""

import json
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from assertion_trial import read_index
from axes_trial import excerpt
from clauses import LIMIT, csv_rows
from history_audit import audit
from leads_luna import write
from measure import save, sha
from reader import digest, load
from request_audit import compare
from support_paths import case, check, decide, leaf, outcome, path, summarize


def signature(x):
    # Search for exact same assertions with the same date and accompanying evidence.
    return digest(
        [
            x["scope"],
            x["actor"],
            x["action"],
            x["object"],
            x["year"],
            x["month"],
            x["day"],
            x["pos"],
            x["method"],
            [
                " ".join(q.casefold().split())
                for _, q in x["sources"] + x.get("support", [])
            ],
        ]
    )


def evidence(x):
    return {
        **{k: (x["turn"], q) for k, q in x["sources"]},
        **{
            digest([x["scope"], turn, q]): (turn, q) for turn, q in x.get("support", [])
        },
    }


def visible(text, sources):
    return all(q in excerpt(text, t) for t, q in sources.values())


def challenge(value, versions, witnesses, root):
    """Withdraw one version per trial. Artificial sources carry stipulated labels."""
    base = [path(value, *(leaf(k, root) for k in keys)) for keys in witnesses]
    receipt = path(value, leaf("external", "separate record"))
    other = path("different:" + value, leaf("replacement", root))
    same = path(value, leaf("retelling", root))
    for k in versions:
        for mode, extra, want in [
            ("withdraw", [], "review"),
            ("copy", [base[0]], "review"),
            ("retelling", [same], "review"),
            ("independent", [receipt], "keep"),
            ("replace", [other], "recompute"),
            ("disagree", [other, receipt], "conflict"),
        ]:
            if mode == "replace" and any(k not in keys for keys in witnesses):
                # A live retelling must also be reconciled with the replacement.
                want = "conflict"
            yield k, mode, case(value, [leaf(k, root)], base + extra), want


def exercise(name, kind, value, groups, origin, results, tests):
    versions = list(groups[0])
    for k, mode, t, want in challenge(value, versions, groups, origin):
        # Charge quotes and the full synthetic record, including the changed version.
        packet = json.dumps(
            [name, kind, {i: v for g in groups for i, v in g.items()}, t],
            ensure_ascii=False,
        )
        if len(packet) > LIMIT:
            raise ValueError("Support packet overflow")
        results.append(
            {
                "name": name,
                "kind": kind,
                "withdrawn": k,
                "group": mode,
                "chars": len(packet),
                "digest": digest(packet),
                **outcome(t, want),
            }
        )
        tests.append(t)


def trial(prior, prev, lab, notes):
    from history_records import Timeline
    from history_trial import attach
    from referent_trial import bind

    invs = {r["scope"]: r for r in csv_rows(lab / "inventory.csv")}
    rows = {
        r["name"]: r for r in csv_rows(lab / "decisions.csv") if r["arm"] == "history"
    }
    packets = load(prev / "split/packets.json")
    native, interventions, observed, tests, scopes = [], [], [], [], []
    for inv in csv_rows(prior / "inventory.csv"):
        scope = inv["scope"]
        registry = lab / "store" / (scope + ".json")
        assert sha(registry) == invs[scope]["sha"]
        state = load(registry)
        index = read_index(prior, inv)
        timeline = Timeline(scope)
        timeline.ledger = state["states"]
        timeline.events = state["events"]
        timeline.previous = state["last"]
        view = attach(bind(index, state["registries"]["abstract"], True), timeline)
        nodes = {x["key"]: x for g in view.values() for x in g}
        peers = defaultdict(list)
        for x in nodes.values():
            peers[signature(x)].append(x)
        # Include explicit source revisions from both accepted edit logs.
        edits = [
            e
            for e in [*state["events"], *state["registries"]["abstract"]["events"]]
            if e["SUPERSEDES"]
        ]
        # Map original ledger IDs to assertion versions by exact source and turn.
        changed = set()
        for e in edits:
            k = e["CORRECTS"]
            if k in nodes:
                changed.add(k)
            elif k in timeline.ledger:
                r = timeline.ledger[k]
                matched = {
                    x["key"]
                    for x in nodes.values()
                    if x["turn"] == r["case"]["tick"]
                    and x["quote"].strip().rstrip(".!") == r["source"]
                }
                if len(matched) != 1:
                    raise ValueError("Ambiguous or missing revision target")
                changed.update(matched)
            else:
                raise ValueError("Unmapped changed version")
        scopes.append(
            {
                "scope": scope,
                "dated": sum(map(len, index.values())),
                "retained": len(nodes),
                "edits": len(edits),
                "duplicate_groups": sum(len(g) > 1 for g in peers.values()),
            }
        )
        origin = digest([scope, "user"])
        for j in (1, 2):
            name = f"{scope}-{j}"
            r = rows[name]
            text = packets[name]["evidence"]
            assert digest(text) == r["packet"] and len(text) <= LIMIT
            ends = {}
            info = {
                "name": name,
                "packet": r["packet"],
                "chars": len(text),
                "parsed": int(r["parsed"]),
                "accepted": 0,
                "visible": 0,
                "direct": int(r["direct"]),
                "affected": 0,
                "challenged": 0,
                "preserved": 0,
                "unresolved": 0,
            }
            for side in "ab":
                if not r[side]:
                    continue
                info["accepted"] += 1
                x = nodes[r[side]]
                if not visible(text, evidence(x)):
                    continue
                info["visible"] += 1
                siblings = [
                    v
                    for v in peers[signature(x)]
                    if v["key"] != x["key"] and visible(text, evidence(v))
                ]
                groups = [evidence(v) for v in [x, *siblings]]
                ends[side] = groups
                val = digest([x["year"], x["month"], x["day"], x["pos"]])
                inspect(
                    name,
                    side,
                    val,
                    groups,
                    origin,
                    changed,
                    observed,
                    interventions,
                    tests,
                    info,
                )
            if info["direct"]:
                assert len(ends) == 2 and r["days"]
                groups = [a | b for a, b in product(ends["a"], ends["b"])]
                inspect(
                    name,
                    "elapsed",
                    r["days"],
                    groups,
                    origin,
                    changed,
                    observed,
                    interventions,
                    tests,
                    info,
                )
            native.append(info)
    assert len(native) == 200 and len(scopes) == 100
    check([*observed, *tests])
    write(lab / "support-cases.json", {"observed": observed, "counterfactual": tests})
    save(notes / "scope.csv", scopes)
    save(notes / "native.csv", native)
    save(notes / "interventions.csv", interventions)
    save(notes / "intervention-scores.csv", list(summarize(interventions, "group")))
    print(
        "native",
        len(observed),
        "interventions",
        len(tests),
        Counter(r["kind"] for r in interventions),
    )
    for group in (scopes, native):
        print(
            {
                k: sum(r[k] for r in group)
                for k, v in group[0].items()
                if isinstance(v, int)
            }
        )


def inspect(
    name, kind, value, groups, origin, changed, observed, interventions, tests, info
):
    affected = sorted(set(groups[0]) & changed)
    t = case(
        value,
        [leaf(k, origin) for k in affected],
        [path(value, *(leaf(k, origin) for k in g)) for g in groups],
    )
    observed.append(t)
    info["challenged"] += len(groups[0])
    if affected:
        info["affected"] += 1
        info["preserved" if decide(t) == "keep" else "unresolved"] += 1
    elif decide(t) != "keep":
        raise ValueError("Invalid original support")
    exercise(name, kind, value, groups, origin, interventions, tests)


def grade(lab, prev, last, base, overlay, notes):
    # Reuse the former audit on a private directory so no prior artifact changes.
    dest = lab / "panel" / "reference"
    dest.mkdir(parents=True, exist_ok=True)
    existing = dest.parent / "temporal-referents"
    if not existing.exists():
        existing.symlink_to(
            notes.parent / "temporal-referents", target_is_directory=True
        )
    audit(lab, prev, last, base, overlay, dest)
    native = {r["name"]: r for r in csv_rows(notes / "native.csv")}
    results = []
    for r in csv_rows(dest / "credit.csv"):
        if r["arm"] != "history":
            continue
        x = native[r["name"]]
        assert x["packet"] == r["packet"] and x["direct"] == r["direct"]
        if int(x["unresolved"]):
            raise ValueError("Changed evidence requires fresh evaluation")
        results.extend([r, r | {"arm": "independent"}])
    assert len(results) == 400
    compare(
        results,
        ["original", "corrected", "original_pair", "corrected_pair"],
        notes,
        "scores.csv",
        ["history", "independent"],
        [("history", "independent")],
    )
    save(notes / "credit.csv", results)


if __name__ == "__main__":
    {"trial": trial, "grade": grade}[sys.argv[1]](*map(Path, sys.argv[2:]))
