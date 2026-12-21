"""Blind follow-up address requests on the same frozen graph projection."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measured_spans import local
from reply_score import tables


def refill(base, leads):
    seen = dict.fromkeys(base[:24])
    for source in leads:
        seen[source] = None
        if len(seen) == 32:
            break
    return list(dict.fromkeys([*seen, *base]))[:48]


def expand(s, out, cursor):
    prior = tables(s / "action-rows-v1/replay", "selected.jsonl")
    pages = tables(cursor, "pages.jsonl")
    with (
        (out / "fields.jsonl").open() as data,
        (cursor / "requests.jsonl").open("x") as dst,
    ):
        for graph in map(json.loads, data):
            k = graph["scope"]
            reports = json.loads((out / "input" / (k + ".json")).read_text())["reports"]
            texts = {x["id"]: x["text"] for x in reports}
            order = list(texts)
            idx = {src: i for i, src in enumerate(order)}
            assert order == sorted(order, key=lambda x: int(x[1:]))
            slots = defaultdict(lambda: defaultdict(set))
            for src, _, _, unit, value, cues, *_ in graph["values"]:
                slots[unit, value][src].update(cues)
            answers = []
            for p, old in zip(pages.pop(k), prior.pop(k), strict=True):
                base = [x[0] for x in old["window_vote"][:48]]
                assert len(set(base)) == 48 and base[:24] == [
                    x[0] for x in p["windows"]
                ]
                disputed = [
                    src
                    for links in p["disputes"].values()
                    for a, b, _ in links
                    for src in (a, b)
                ]
                adjacent = [
                    order[idx[src] + step]
                    for src in base[:24]
                    for step in (-1, 1)
                    if 0 <= idx[src] + step < len(order)
                ]
                windows = {src: (a, b) for src, a, b in p["windows"]}
                score = Counter()
                for page in p["pages"]:
                    for r in page:
                        src = r["source"]
                        a, b = windows[src]
                        x = graph["values"][r["index"]]
                        a, b = max(x[8], a), min(x[9], b)
                        cues = set(local(texts[src][a:b], x[1] - a, x[2] - a))
                        group = slots[r["unit"], r["value"]]
                        for other, terms in group.items():
                            common = len(cues & terms)
                            if common:
                                score[other] = max(score[other], common / len(group))
                similar = sorted(score, key=lambda x: (-score[x], idx[x]))
                leads = {
                    "continue": [],
                    "neighbors": adjacent,
                    "shared": similar,
                    "disputes": disputed,
                }
                arms = {arm: refill(base, items) for arm, items in leads.items()}
                assert all(
                    len(set(v)) == 48 and v[:24] == base[:24] for v in arms.values()
                )
                answers.append(arms)
            print(
                json.dumps({"scope": k, "answers": answers}, separators=(",", ":")),
                file=dst,
            )
    assert not prior and not pages


if __name__ == "__main__":
    expand(*map(Path, sys.argv[1:]))
