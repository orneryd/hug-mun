"""Retain dated alternatives before choosing any event. No labels or scoring inputs."""

import re
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from axes_trial import excerpt
from clock_dates import D, M
from endpoint_refs import features, fragments
from epoch_trial import fit
from joint_diagnostic import candidates, spans
from joint_refs import hide, pairs, rank
from leads_luna import write
from measure import save
from reader import digest, load
from temporal_packets import check, groups, pack

ARMS = ["milestone", "pool", "reserve", "warn"]
LITERAL = re.compile(
    rf"\b(?:{M}\s+{D}(?:,?\s+\d{{4}})?|\d{{4}}-\d{{2}}-\d{{2}}|\d+(?:\.\d+)?)\b",
    re.IGNORECASE,
)


def extract(raw, turns):
    for t in sorted(turns):
        text = re.sub(r"\s*->->\s*[\d,]+\s*$", "", raw[t]).strip()[:1000]
        for lo, hi, value in spans(text, "split"):
            numbers = tuple(m[0].casefold() for m in LITERAL.finditer(value))
            if numbers:
                yield {
                    "turn": t,
                    "lo": lo,
                    "hi": hi,
                    "text": hide(value),
                    "values": numbers,
                    "quote": value,
                }


def rivals(ref, items):
    # Rank each individually so the initial top-four limit cannot hide a rival.
    ranked = [r for item in items for r in rank(ref, [item]) if r["hits"] >= 2]
    if not ranked:
        return []
    ranked.sort(key=lambda x: (-x["score"], x["turn"], x["lo"]))
    shared = features(ref)
    for a, b in combinations(ranked, 2):
        if (
            a["turn"] != b["turn"]
            and b["score"] * 5 >= 3 * ranked[0]["score"]
            and a["values"] != b["values"]
            and len(features(a["text"]) & features(b["text"]) & shared) >= 2
        ):
            return [a, b]
    return []


def warning(choices):
    notes = [
        s + " " + "/".join(f"T{x['turn']}" for x in pair)
        for s, pair in zip(["first", "second"], choices)
        if pair
    ]
    if not notes:
        return ""
    return (
        "Possible alternatives by event: "
        + ", ".join(notes)
        + ". Check which count, date and action fit. If several fit, distinguish the alternatives and say what is unclear.\n"
    )


def visible(text, pair):
    return all(x["quote"] in excerpt(text, x["turn"]) for x in pair)


def prepare(root, milestone, hybrid, lab):
    source = load(milestone / "packets.json")
    hits = load(milestone / "live-hits.json")
    panels = {a: {} for a in ARMS}
    trace = []
    records = []
    for panel in load(milestone / "panel.json"):
        scope = panel["Scope"]
        raw = dict(load(root / "inputs" / (scope + ".json")))
        rows = hits.pop(scope)
        check(panel, rows)
        nodes = panel["Nodes"]
        for j, (q, channels) in enumerate(groups(hybrid, scope)):
            name = f"{scope}-{j + 1}"
            p = source[name]
            assert p["question"] == q
            linked = [x for group in rows[3 * j : 3 * j + 3] for x in group]
            args = q, channels[-1], nodes, linked, raw
            assert pack(*args) == (p["evidence"], p["ids"])
            extras = channels[0] + channels[1]
            text, ids = pack(*args, extras=extras)
            assert (
                digest(text) == p["union_sha"]
                and ids == p["union"]
                and len(text) == p["union_chars"]
            )
            refs = [hide(x) for x in (fragments(q) or [])]
            pool = set(extras + channels[-1]) | {
                nodes[int(x["Source"])]["report"] for x in linked
            }
            items = list(extract(raw, pool))
            choices = [rivals(ref, items) for ref in refs]
            for side, pair in zip("AB", choices):
                for x in pair:
                    t = x["turn"]
                    records.append(
                        {
                            "name": name,
                            "side": side,
                            "turn": t,
                            "offset": x["lo"],
                            "score": x["score"],
                            "keyword": int(t in channels[0]),
                            "dense": int(t in channels[1]),
                            "hybrid": int(t in channels[2]),
                            "linked": int(
                                any(
                                    nodes[int(z["Source"])]["report"] == t
                                    for z in linked
                                )
                            ),
                            "source_hash": digest(x["quote"]),
                        }
                    )
            reserved = {x["turn"] for pair in choices for x in pair}
            base = (text, ids)
            if not all(visible(text, pair) for pair in choices):
                text, ids = pack(*args, extras=extras, reserved=reserved)
            hinted = fit(text, warning(choices), reserved)
            for arm, (evidence, turns) in zip(
                ARMS,
                [(p["evidence"], p["ids"]), base, (text, ids), (hinted, ids)],
                strict=True,
            ):
                present = sum(1 for pair in choices if pair and visible(evidence, pair))
                assert len(evidence) <= 16000
                if arm in ("reserve", "warn"):
                    assert present == sum(bool(pair) for pair in choices)
                packet = p | {"evidence": evidence, "ids": turns}
                panels[arm][name] = packet
                shown = list(candidates(scope, packet, raw, "split"))
                a, b = [rank(r, shown) for r in refs] or [[], []]
                options = pairs(a, b)
                trace.append(
                    {
                        "name": name,
                        "arm": arm,
                        "sides": sum(bool(pair) for pair in choices),
                        "preserved": present,
                        "changed": int(evidence != p["evidence"]),
                        "warned": int(arm == "warn" and hinted != text),
                        "chars": len(evidence),
                        "packet": digest(evidence),
                        "pairs": " ".join(
                            f"{z['a']['turn']}/{z['b']['turn']}" for z in options
                        ),
                    }
                )
    assert not hits and len(trace) == 800
    for arm, data in panels.items():
        (lab / arm).mkdir(exist_ok=True)
        write(lab / arm / "packets.json", data)
    save(lab / "selection.csv", trace)
    save(lab / "rivals.csv", records)
    print(Counter((r["arm"], r["sides"], r["preserved"]) for r in trace))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
