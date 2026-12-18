"""Preserve associative search and vary the status of an otherwise identical hint."""

import sys
from itertools import groupby
from pathlib import Path

from axes_trial import excerpt
from clauses import csv_rows
from epoch_trial import fit
from joint_refs import hide, tokens
from leads_luna import write
from measure import save, sha
from reader import digest, load
from temporal_packets import INTRO

ARMS = ["pool", "fields", "split", "roles", "one", "two"]
LEVEL = {"roles": 3, "one": 1, "two": 2}


def quote(x, raw):
    return raw[x["turn"]][x["lo"] : x["hi"]]


def select(base, rows, raw):
    wanted = tokens(hide(base["question"]))
    found = []
    for p in rows:
        if p["kind"] != "premise" or p["turn"] not in base["ids"]:
            continue
        text = quote(p, raw)
        if text not in excerpt(base["evidence"], p["turn"]):
            continue
        anchors = [w for w in tokens(hide(text)) & wanted if not w.startswith("@")]
        if len(anchors) < 2:
            continue
        score = sum(2 if len(w) >= 6 else 1 for w in anchors)
        found.append((score, p))
    # Use identical relevance order for each arm. No reference to status or labels.
    return [
        x for _, x in sorted(found, key=lambda r: (-r[0], r[1]["turn"], r[1]["lo"]))
    ]


def marker(row, level):
    if row["conflict"]:
        return "conflicted"
    return "supported " if row["level"] >= level else "unverified"


def packet(base, chosen, rows, raw, pairs):
    original = base["evidence"]
    protect = {int(t) for pair in pairs.split() for t in pair.split("/")}
    by_arm = {k: [] for k in LEVEL}
    off = 0
    for p in chosen:
        protect.add(p["turn"])
        links = []
        if not p["conflict"]:
            for i in p["links"]:
                x = rows[i]
                text = quote(x, raw)
                if text in excerpt(original, x["turn"]):
                    protect.add(x["turn"])
                    links.append(f"T{x['turn']}")
                else:
                    if len(text) > 180 or "[Turn " in text:
                        return None
                    off += 1
                    links.append(f"T{x['turn']} «{text}»")
        evidence = "; ".join(links) if links else "none shown"
        for k, level in LEVEL.items():
            by_arm[k].append(
                f"T{p['turn']} implied event ({p['actor']} / {p['action']} / {p['object'] or '?'}): {marker(p, level)}. Other reports: {evidence}."
            )
    if not chosen:
        return {a: original for a in LEVEL}, 0
    result = {}
    for arm, lines in by_arm.items():
        header = (
            "Check implied events against reports. Support covers occurrence only, never a date or duration.\n"
            + "\n".join(lines)
            + "\n"
        )
        rendered = fit(original, header, protect)
        if rendered == original:
            return None
        assert all(excerpt(rendered, t) == excerpt(original, t) for t in protect)
        assert rendered.startswith(INTRO + header)
        result[arm] = rendered
    assert len({x.split("[Turn ", 1)[1] for x in result.values()}) == 1
    assert len(set(map(len, result.values()))) == 1
    return result, off


def run(root, prior, lab):
    controls = {a: load(lab / a / "packets.json") for a in ARMS[:3]}
    old = {(r["name"], r["arm"]): r for r in csv_rows(prior / "selection.csv")}
    inv = {r["scope"]: r for r in csv_rows(lab / "inventory.csv")}
    outputs = {a: {} for a in LEVEL}
    trace = []
    chosen_rows = []
    for scope, names in groupby(controls["fields"], key=lambda n: n.rsplit("-", 1)[0]):
        file = scope + ".json"
        path = root / "inputs" / file
        store = lab / "claims" / file
        assert (
            sha(path) == inv[scope]["input_sha"]
            and sha(store) == inv[scope]["claims_sha"]
        )
        raw = dict(load(path))
        rows = load(store)
        for n in names:
            base = controls["split"][n]
            pairs = old[n, "fields"]["pairs"]
            matches = select(base, rows, raw)
            chosen = matches[:2]
            while (result := packet(base, chosen, rows, raw, pairs)) is None:
                chosen.pop()
            packets, off = result
            for p in chosen:
                chosen_rows.append(
                    {
                        "name": n,
                        "id": p["id"],
                        "turn": p["turn"],
                        "lo": p["lo"],
                        "hi": p["hi"],
                        "eligible": int(p["safe"]),
                        "level": p["level"],
                        "conflict": int(p["conflict"]),
                    }
                )
            for arm in ARMS:
                if arm in controls:
                    data = controls[arm][n]
                    assert digest(data["evidence"]) == old[n, arm]["packet"]
                else:
                    data = base | {"evidence": packets[arm]}
                    outputs[arm][n] = data
                text = data["evidence"]
                assert (
                    len(text) <= 16000 and data["ids"] == controls["fields"][n]["ids"]
                )
                trace.append(
                    {
                        "name": n,
                        "arm": arm,
                        "leads": len(matches),
                        "hints": len(chosen),
                        "skipped": min(2, len(matches)) - len(chosen),
                        "external": off,
                        "one": sum(p["level"] >= 1 for p in chosen),
                        "two": sum(p["level"] == 2 for p in chosen),
                        "packet": digest(text),
                        "chars": len(text),
                        "pairs": old[n, arm]["pairs"] if arm in controls else pairs,
                    }
                )
    assert len(trace) == 200 * len(ARMS)
    for arm, data in outputs.items():
        (lab / arm).mkdir(exist_ok=True)
        write(lab / arm / "packets.json", data)
    save(lab / "selection.csv", trace)
    save(lab / "exposure.csv", chosen_rows)
    print(
        {
            k: sum(bool(r[k]) for r in trace if r["arm"] == "one")
            for k in ["leads", "hints", "skipped", "external", "one", "two"]
        }
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
