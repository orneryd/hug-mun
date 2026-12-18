"""Apply the executable gate on evidence candidates, then score after selection."""

import gzip
import json
import re
import sys
from pathlib import Path

from binding_ingest import UNITS, req
from chain_read import render
from clauses import LIMIT, NOTES, csv_rows, tokens
from dual_graph import gate
from measure import save, sha
from property_replay import ARMS, BUDGETS, score
from property_select import select
from reader import digest, load
from semantic_time import clauses, window


def bonuses(q, values, keys, known, apply):
    words = set(re.findall(r"[%$€£]|[\w/]+", q.casefold()))
    units = {UNITS[w][0] for w in words if w in UNITS}
    span = window(q)
    day = span[0] if span and span[0] == span[1] else 0
    proposals = []
    for k in sorted(keys):
        for f, accepted, _ in values.get(k, []):
            if not accepted:
                continue
            metric = f["metric"].removeprefix("count/")
            points = 3 * int(metric in words) + 2 * int(f["unit"] in units)
            if points:
                proposals.append((f, points))
    raw = {}
    timed = {}
    if proposals:
        decisions = apply([req(f, day, known) for f, _ in proposals])
        for (f, points), (eligible, (visible, _)) in zip(
            proposals, decisions, strict=True
        ):
            assert eligible
            k = f["source"]
            raw[k] = max(raw.get(k, 0), points)
            if visible:
                timed[k] = max(timed.get(k, 0), points)
    return raw, timed, bool(day)


def choose(pr, root, lab, out, *, live=False):
    ranks = load(lab / "ranks.json") if live else {}
    original = load((lab if live else pr) / "packets.json")
    variants = "LWZ" if live else "UTX"
    qhash = {
        r["scope"]: r["questions"]
        for r in csv_rows(NOTES / "implicit-time" / "inputs.csv")
    }
    sources = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    seals = {
        r["scope"]: r["index_sha"]
        for r in csv_rows(NOTES / "event-properties" / "stores.csv")
    }
    changes = []
    with gate("binding") as apply:
        for r in csv_rows(out / "stores.csv"):
            scope = r["scope"]
            path = lab / "stores" / (scope + ".json.gz")
            old = pr / "stores" / path.name
            assert sha(old) == seals.pop(scope) and sha(path) == r["index_sha"]
            records = json.loads(gzip.decompress(old.read_bytes()))
            values = json.loads(gzip.decompress(path.read_bytes()))
            h = sources.pop(scope)
            assert (
                sha(root / "parsed" / (scope + ".jsonl")) == h["hash"]
                and sha(root / "inputs" / (scope + ".json")) == h["input_sha"]
            )
            paths, index = clauses(scope, root)
            qs = load(root / "questions" / (scope + ".json"))
            assert digest(qs) == qhash.pop(scope)
            for i, packets in original[scope].items():
                q = qs[int(i)]
                words = tokens(q)
                for budget in BUDGETS:
                    picks = packets[budget]
                    cap = (
                        LIMIT if budget == "ceiling" else len(render(paths, picks["A"]))
                    )
                    for arm in variants:
                        base = picks["G"] if arm in "XZ" else picks["A"]
                        turns = {paths[k]["Turn"] for k in base}
                        keys = {k for t in turns for k in index[t]} - set(base)
                        links = (
                            {k: v for k, v in ranks[scope][i].items() if k not in base}
                            if live
                            else {}
                        )
                        keys.update(links)
                        raw, timed, dated = bonuses(q, values, keys, max(index), apply)
                        boost = raw if arm == "U" else timed

                        if live:
                            for key, promoted in links.items():
                                boost[key] = (
                                    boost.get(key, 0)
                                    + 1
                                    + (promoted if arm in "WZ" else 0)
                                )

                        def priority(k, _, words=words, boost=boost, paths=paths):
                            p = paths[k]
                            match = len(words & tokens(p["Quote"]))
                            return (
                                -match - boost.get(k, 0),
                                -match,
                                p["Turn"],
                                p["Offset"],
                            )

                        picks[arm], stats = select(
                            paths,
                            index,
                            records,
                            base,
                            q,
                            cap,
                            "D",
                            priority=priority,
                            extra=links,
                        )
                        changes.append(
                            {
                                "scope": scope,
                                "index": i,
                                "budget": budget,
                                "arm": arm,
                                "single_day": int(dated),
                                "related": len(raw),
                                "visible": len(timed),
                                "selected": len(set(picks[arm]) & set(boost)),
                                **(
                                    {
                                        "linked": len(set(picks[arm]) & set(links)),
                                        "promoted": sum(
                                            links.get(k, 0) for k in picks[arm]
                                        ),
                                    }
                                    if live
                                    else {}
                                ),
                                **stats,
                            }
                        )
            print(scope, flush=True)
    assert (
        not seals and not qhash and not sources and len(changes) == 800 * len(variants)
    )
    if live:
        lab = lab / "access"
        out = out / "access"
        lab.mkdir(exist_ok=True)
        out.mkdir(exist_ok=True)
    (lab / "packets.json").write_text(json.dumps(original, separators=(",", ":")))
    save(out / "changes.csv", changes)


if __name__ == "__main__":
    pr, root, beam, lab, out = map(Path, sys.argv[1:6])
    if sys.argv[6:] == ["--live"]:
        choose(pr, root, lab, out, live=True)
        score(
            root,
            beam,
            lab / "access",
            out / "access",
            baseline="measure-bindings",
            controls=ARMS + "UTX",
            arms=ARMS + "UTXLWZ",
            comparisons=[
                ("L", "T"),
                ("W", "L"),
                ("W", "T"),
                ("W", "X"),
                ("Z", "X"),
                ("Z", "W"),
            ],
        )
        sys.exit(0)
    choose(pr, root, lab, out)
    score(
        root,
        beam,
        lab,
        out,
        baseline="event-properties",
        controls=ARMS,
        arms=ARMS + "UTX",
        comparisons=[("T", a) for a in "DUPRA"]
        + [("U", "D"), ("X", "H"), ("X", "G"), ("X", "T")],
    )
