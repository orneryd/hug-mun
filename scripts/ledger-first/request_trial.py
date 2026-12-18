"""Build the question-blind split overlay into the previous evidence pool."""

import sys
from itertools import groupby
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from epoch_trial import fit
from fields_trial import event, gap, headers, key, proposals, refs, select
from joint_diagnostic import candidates
from joint_refs import hide, tokens
from leads_luna import write
from measure import save, sha
from neighbor_trial import proof
from partial_trial import CORE, choices, graph, mix
from reader import digest, load

ARMS = ["pool", "fields", "split", "display", "third", "split_display", "both"]
FLAGS = [
    "nonempty",
    "separated",
    "tail",
    "whole",
    "terminal",
    "request",
    "declarative",
    "safe",
]


def view(scope, p, raw, index, roles):
    changes = {}
    for t in p["ids"]:
        changes[t] = roles.get(str(t), [])
    out = []
    for x in candidates(scope, p, raw, "split"):
        if any(x["lo"] < f[3] and f[0] < x["hi"] for f, _ in changes[x["turn"]]):
            continue
        out.append(x | {"row": event(index[key(x)]), "words": tokens(x["text"])})
    for t, blocks in changes.items():
        for f, rows in blocks:
            for r in rows:
                assert f[0] <= r["lo"] < r["hi"] <= f[1] <= f[2] < f[3] and all(f[4:])
                text = raw[t][r["lo"] : r["hi"]]
                if text in excerpt(p["evidence"], t):
                    x = {
                        "turn": t,
                        "scope": scope,
                        "lo": r["lo"],
                        "hi": r["hi"],
                        "text": hide(text),
                    }
                    out.append(
                        x
                        | {
                            "row": event(r | {"turn": t, "scope": scope}),
                            "words": tokens(x["text"]),
                            "mixed": True,
                        }
                    )
    order = {t: i for i, t in enumerate(p["ids"])}
    return sorted(out, key=lambda x: (order[x["turn"]], x["lo"]))


def visible(p, items, raw):
    return [
        x
        for x in items
        if raw[x["turn"]][x["lo"] : x["hi"]] in excerpt(p["evidence"], x["turn"])
    ]


def strict(p, parsed, items, raw):
    reports = [x["row"] for x in items]
    decisions = [select(q, reports) for _, q in parsed]
    matched = [r[1] for r in decisions]
    conflicts = [r[2] for r in decisions]
    days = None
    if len(matched) == 2 and all(len(r) == 1 for r in matched):
        days = gap(matched[0][0], matched[1][0], any(conflicts))
    note, protect, _ = headers(matched, conflicts, days)
    # Distinguish a report from the attached question without removing the quote.
    terms = set().union(*(tokens(hide(ref)) for ref, _ in parsed))
    related = [
        x
        for x in items
        if x.get("mixed")
        and len({w for w in x["words"] & terms if not w.startswith("@")}) >= 2
    ]
    chosen = list(dict.fromkeys(x["turn"] for x in related))[:2]
    if chosen:
        note += (
            "Report followed by a request in "
            + ", ".join(f"T{t}" for t in chosen)
            + ". Treat the request as unresolved.\n"
        )
        protect.update(chosen)
    data = p | {"evidence": fit(p["evidence"], note, protect)}
    shown = visible(data, items, raw)
    options = proposals(parsed, shown, matched)
    return (
        data,
        turns(options),
        shown,
        protect,
        len(related),
        int(bool(note) and p == data),
    )


def turns(options):
    return [(r["a"]["turn"], r["b"]["turn"]) for r in options]


def suggestions(parsed, items):
    if not parsed or not any(not q[k] for _, q in parsed for k in CORE):
        return []
    sides = [choices(part, q, items, []) for part, q in parsed]
    return turns(sorted(graph(*sides, []), key=lambda r: -r["partial"]))


def show(p, options, protect):
    if not options:
        return p
    ids = protect | {x for pair in options for x in pair}
    text = "Possible source turns for events 1 and 2, in order. Verify against the excerpts. "
    text += " | ".join(f"T{a} / T{b}" for a, b in options) + "\n"
    shown = fit(p["evidence"], text, ids)
    assert all(excerpt(shown, t) == excerpt(p["evidence"], t) for t in ids)
    return p | {"evidence": shown}


def listed(original, extra, checks):
    lookup = {x: i for i, x in enumerate(dict.fromkeys(original + extra))}
    result = mix(original, extra)
    assert len(result) <= 3 and result[: min(2, len(original))] == original[:2]
    checks.append([[lookup[z] for z in xs] for xs in (original, extra, result)])
    return result


def verify(lab, checks):
    patterns = load(lab / "patterns.json")
    flags = [dict(zip(FLAGS, row[:-1], strict=True)) for row, _ in patterns]
    cases = {"flags": flags, "options": [x[:2] for x in checks]}
    expected = [[row[-1] for row, _ in patterns], [x[2] for x in checks]]
    assert proof("Request", cases) == expected
    print(
        "sentences",
        sum(n for _, n in patterns),
        "patterns",
        len(flags),
        "lists",
        len(checks),
    )


def run(root, fields, prior, lab):
    baseline = {a: load(lab / a / "packets.json") for a in ARMS[:2]}
    old = {(r["name"], r["arm"]): r for r in csv_rows(prior / "selection.csv")}
    inv = {r["scope"]: r for r in csv_rows(lab / "inventory.csv")}
    dest = {a: {} for a in ARMS[2:]}
    trace, checks = [], []
    for scope, names in groupby(baseline["pool"], key=lambda n: n.rsplit("-", 1)[0]):
        file = scope + ".json"
        files = [root / "inputs" / file, fields / "store" / file, lab / "roles" / file]
        assert all(
            sha(path) == inv[scope][k + "_sha"]
            for path, k in zip(files, ["input", "store", "roles"], strict=True)
        )
        raw = dict(load(files[0]))
        index = {key(x): x for x in load(files[1])}
        assert all(x["scope"] == scope for x in index.values())
        overlay = load(files[2])
        for name in names:
            pool, base = baseline["pool"][name], baseline["fields"][name]
            parsed = refs(scope, pool["question"])
            items = view(scope, pool, raw, index, overlay)
            split, new, shown, protected, related, skipped = strict(
                pool, parsed, items, raw
            )
            old_items = [
                x | {"row": event(index[key(x)]), "words": tokens(x["text"])}
                for x in candidates(scope, base, raw, "split")
            ]

            def previous(arm, name=name):
                return [
                    tuple(map(int, z.split("/")))
                    for z in old[name, arm]["pairs"].split()
                ]

            orig = previous("fields")
            mixed = listed(orig, suggestions(parsed, old_items), checks)
            clean = listed(new, suggestions(parsed, shown), checks)
            active = mixed != orig or clean != new
            keep = {
                x["turn"]
                for x in old_items
                if any(x["row"] in select(q, [x["row"]])[1] for _, q in parsed)
            }
            for arm, data, options in [
                ("pool", pool, previous("pool")),
                ("fields", base, orig),
                ("split", split, new),
                ("display", base, orig),
                ("third", base, mixed),
                ("split_display", split, new),
                ("both", split, clean),
            ]:
                want = active and arm in ARMS[3:] and bool(options)
                packet = (
                    show(
                        data,
                        options,
                        protected if arm in ("split_display", "both") else keep,
                    )
                    if want
                    else data
                )
                text = packet["evidence"]
                assert len(text) <= 16000
                if arm in dest:
                    dest[arm][name] = packet
                trace.append(
                    {
                        "name": name,
                        "arm": arm,
                        "active": int(active),
                        "related": related,
                        "skipped_note": skipped,
                        "shown": int(packet != data),
                        "skipped_list": int(want and packet == data),
                        "changed": int(text != base["evidence"]),
                        "chars": len(text),
                        "packet": digest(text),
                        "pairs": " ".join(f"{u}/{v}" for u, v in options),
                    }
                )
    assert len(trace) == len(ARMS) * 200
    verify(lab, checks)
    for arm, data in dest.items():
        (lab / arm).mkdir(exist_ok=True)
        write(lab / arm / "packets.json", data)
    save(lab / "selection.csv", trace)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
