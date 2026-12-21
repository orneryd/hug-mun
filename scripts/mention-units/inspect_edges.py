"""Exploratory audit of warning scope. No changes to the original graph."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from measure import save
from page import Reader

from segments import REVIEW


def less_broad(text, link, sentence):
    a, b = sentence
    x, y, u, v, _, flags = link
    assert a <= u < v <= b
    result = set(flags)
    if a <= x < b and a <= y < b and not REVIEW.search(text[a:b]):
        result.discard("review")
    return result


def run(s, graph, out):
    boundaries = json.loads((graph / "sentences.json").read_text())
    agg = defaultdict(Counter)
    for k, by in boundaries.items():
        reader = Reader(s / "chain-reader-v1/final/chains", k)
        pages = json.loads((out / "pages" / (k + ".json")).read_text())
        units = json.loads((graph / "projected" / (k + ".json")).read_text())["rows"]
        texts = {
            r["id"]: r["text"]
            for r in json.loads((graph / "input" / (k + ".json")).read_text())[
                "reports"
            ]
        }
        for scope in ("report", "sentence"):
            active = set()
            for src, bounds in by.items():
                for rel, sent in zip(units[src]["edges"], bounds, strict=True):
                    flags = (
                        set(rel[-1])
                        if scope == "report"
                        else less_broad(texts[src], rel, sent)
                    )
                    if reader.challenges[src]:
                        flags.add("dispute")
                    if not flags:
                        active.add(src)
                    agg[scope].update(
                        candidates=1,
                        eligible=int(not flags),
                        backward=int(not flags and rel[0] > rel[1]),
                        review=int("review" in flags),
                        tense=int("tense" in flags),
                        modal=int("modal_cue" in flags),
                        negative=int("negative_cue" in flags),
                        question=int("question" in flags),
                    )
            agg[scope].update(
                sources=len(active),
                visible=sum(bool(active.intersection(p["sources"])) for p in pages),
            )
    save(out / "scope.csv", [dict(scope=k, **v) for k, v in agg.items()])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
