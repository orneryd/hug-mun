"""Build live panels and pack evidence with and without promotion. No labels."""

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from clauses import LIMIT, csv_rows, tokens
from measure import save, sha
from reader import digest, load
from temporal_classify import ROLES, STOP

CHANNELS = ("porter-keyword-24", "vector-24", "porter-hybrid-24")
POSITIONS = (18, 19)
INTRO = "User reports in turn order. Date roles and quantities are tentative. Check them against the quoted reports.\n"


def groups(hybrid, key):
    folder = hybrid / "data" / key
    blind = load(folder / "blind.json")
    ranks = load(folder / "rankings.json")
    for i in POSITIONS:
        assert ranks[i][CHANNELS[-1]] == blind[i]["ranks"]
        yield (
            blind[i]["question"],
            [[int(s[1:]) for s in ranks[i][name]] for name in CHANNELS],
        )


def prepare(lab, hybrid, arm):
    root = lab / arm
    panels = []
    for row in csv_rows(lab / "stores.csv"):
        key = row["scope"]
        path = lab / "stores" / (key + ".json.gz")
        assert sha(path) == row["index_sha"]
        slots = {}
        for entries in json.loads(gzip.decompress(path.read_bytes())).values():
            for f, _, ok in entries:
                if ok:
                    slots.setdefault((f["report"], f["metric"], f["unit"]), f["value"])
        for item in load(root / (key + ".json")):
            slots[item["turn"], "date/" + ROLES[item["role"]], "day"] = item["literal"]
        nodes = []
        byturn = defaultdict(list)
        for (turn, metric, unit), value in sorted(slots.items()):
            k = str(len(nodes))
            byturn[turn].append(k)
            nodes.append(
                {
                    "scope": key,
                    "source": k,
                    "report": turn,
                    "metric": metric,
                    "unit": unit,
                    "value": value,
                }
            )
        prompts = [
            [k for turn in channel for k in byturn[turn]]
            for _, channels in groups(hybrid, key)
            for channel in channels
        ]
        panels.append({"Scope": key, "Nodes": nodes, "Questions": prompts})
    assert len(panels) == 100
    (root / "panel.json").write_text(json.dumps(panels))


def check(panel, results):
    nodes = panel["Nodes"]
    links = {}
    last = {}
    reads = Counter()
    for i, n in enumerate(nodes):
        assert n["source"] == str(i)
        slot = n["metric"], n["unit"]
        if slot in last:
            assert nodes[int(last[slot])]["report"] < n["report"]
            links[last[slot]] = str(i)
        last[slot] = str(i)
    for seeds, row in zip(panel["Questions"], results, strict=True):
        targets = {links[k] for k in seeds if k in links}
        reads.update(targets)
        assert sorted((k, reads[k], reads[k] >= 3) for k in targets) == sorted(
            (r["Source"], r["Reads"], r["Promoted"]) for r in row
        )
    return len(links)


def pack(
    question,
    hybrid,
    nodes,
    hits,
    messages,
    promotion=True,
    expand=True,
    extras=(),
    reserved=(),
):
    byturn = defaultdict(list)
    for n in nodes:
        byturn[n["report"]].append(n)
    linked = {nodes[int(r["Source"])]["report"] for r in hits} if expand else set()
    promoted = (
        {nodes[int(r["Source"])]["report"] for r in hits if r["Promoted"]}
        if promotion and expand
        else set()
    )
    words = tokens(question) - STOP
    rank = {turn: i for i, turn in enumerate(hybrid)}

    def priority(t):
        match = len(words & (tokens(messages[t]) - STOP))
        base = 24 - rank[t] if t in rank else 0
        useful = any(
            n["metric"] in ("date/planned", "date/occurred") for n in byturn[t]
        )
        return (
            t not in reserved,
            -(base + 3 * match + 3 * useful + 3 * (t in linked) + 4 * (t in promoted)),
            t,
        )

    pieces = {}
    remaining = LIMIT - len(INTRO)
    for turn in sorted(set(hybrid) | linked | set(extras), key=priority):
        hints = []
        for n in byturn[turn]:
            metric = n["metric"]
            if metric.startswith("date/"):
                hints.insert(0, metric[5:] + "? " + n["value"])
            else:
                hints.append(metric + "? " + n["value"] + " " + n["unit"])
        header = f"[Turn {turn}] " + (" | ".join(hints[:3]) + " " if hints else "")
        text = re.sub(r"\s*->->\s*[\d,]+\s*$", "", messages[turn]).strip()
        if not text or remaining < len(header) + min(150, len(text)) + 1:
            continue
        quote = text[: min(1000, remaining - len(header) - 1)]
        # A hint for text outside the excerpt must not be used as an independent source.
        if len(quote) != len(text):
            header = f"[Turn {turn}] "
        line = header + quote + "\n"
        pieces[turn] = line
        remaining -= len(line)
    evidence = INTRO + "".join(pieces[k] for k in sorted(pieces))
    assert len(evidence) <= LIMIT and pieces
    return evidence, sorted(pieces)


def render(lab, hybrid, arm, base):
    root = lab / arm
    results = load(root / "live-hits.json")
    packets = {}
    trace = []
    for panel in load(root / "panel.json"):
        key = panel["Scope"]
        messages = dict(load(base / "inputs" / (key + ".json")))
        rows = results.pop(key)
        links = check(panel, rows)
        nodes = panel["Nodes"]
        for j, (question, channels) in enumerate(groups(hybrid, key)):
            actual = [r for group in rows[j * 3 : j * 3 + 3] for r in group]
            args = (question, channels[-1], nodes, actual, messages)
            text, ids = pack(*args)
            off, baseids = pack(*args, promotion=False)
            direct, directids = pack(*args, expand=False)
            union, unionids = pack(*args, extras=channels[0] + channels[1])
            name = f"{key}-{j + 1}"
            packets[name] = {
                "question": question,
                "evidence": text,
                "ids": ids,
                "unpromoted": baseids,
                "direct": directids,
                "union": unionids,
                "union_sha": digest(union),
                "union_chars": len(union),
            }
            trace.append(
                {
                    "arm": arm,
                    "name": name,
                    "nodes": len(nodes),
                    "links": links,
                    "returns": len(actual),
                    "promotions": sum(r["Promoted"] for r in actual),
                    "promotion_diff": int(text != off),
                    "traversal_diff": int(off != direct),
                    "chars": len(text),
                    "packet": digest(text),
                }
            )
    assert not results and len(packets) == 200
    (root / "packets.json").write_text(json.dumps(packets))
    save(root / "trace.csv", trace)


if __name__ == "__main__":
    work, hybrid, base = map(Path, sys.argv[2:5])
    if sys.argv[1] == "prepare":
        prepare(work, hybrid, sys.argv[5])
    else:
        assert sys.argv[1] == "render"
        render(work, hybrid, sys.argv[5], base)
