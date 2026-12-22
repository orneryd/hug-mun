"""Materialize requested action indexes from existing report predicates. No scoring data."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import en_core_web_sm

META = {
    "ask",
    "tell",
    "explain",
    "describe",
    "list",
    "give",
    "recall",
    "summarize",
    "discuss",
    "mention",
    "say",
    "remind",
    "know",
    "remember",
    "talk",
    "provide",
    "show",
    "think",
    "walk",
    "share",
    "consider",
    "want",
    "need",
    "help",
    "bring",
    "outline",
    "answer",
    "mean",
    "refer",
    "suggest",
    "include",
    "identify",
    "recommend",
    "compare",
    "look",
    "hear",
    "note",
    "report",
}
WILD = {"what", "which", "whom", "who", "when", "where", "how", "why"}


def parse(doc):
    plans = []
    for v in doc:
        if v.pos_ != "VERB" or v.lemma_.lower() in META:
            continue

        def head(deps, v=v):
            return next(
                (
                    t.text.casefold()
                    for t in v.children
                    if t.dep_ in deps and t.text.casefold() not in WILD
                ),
                "",
            )

        actor = head({"nsubj", "csubj"})
        obj = head({"dobj", "obj", "nsubjpass", "attr"})
        for agent in v.children:
            if agent.dep_ == "agent":
                actor = next(
                    (x.text.casefold() for x in agent.children if x.dep_ == "pobj"),
                    actor,
                )
        plans.append([v.lemma_.casefold(), actor, obj])
    return plans


def run(s, x, w, out):
    nlp = en_core_web_sm.load(disable=["ner"])
    dest = out / "admitted"
    dest.mkdir()
    plans = {}
    slots = {
        (r["stage"], r["id"]): r
        for r in json.loads(
            (s / "evidence-stop-v1/native/control/fiction/slots.json").read_text()
        )
    }
    for path in sorted((x / "queries").glob("*.json")):
        name = path.stem
        index = defaultdict(list)
        if name.startswith("fiction-"):
            _, stage, _src = name.split("-")
            for k in json.loads((w / "native" / path.name).read_text()):
                for j, c in enumerate(slots[stage, k]["pattern"]):
                    if c != "?":
                        index["plate", str(j) + c].append(k)
            # With no second report there is no comparable sighting.
            if not any(len(ids) > 1 for ids in index.values()):
                index.clear()
        else:
            qs = json.loads(path.read_text())["reads"]
            plans[name] = [
                parse(d) for d in nlp.pipe(q["text"].split("?")[0] + "?" for q in qs)
            ]
            requested = {a for question in plans[name] for a, _, _ in question}
            frames = json.loads(
                (s / "action-rows-v1/replay/spans" / path.name).read_text()
            )["spans"]
            for k in sorted(frames, key=lambda k: int(k[1:])):
                for a in sorted({r[4].casefold() for r in frames[k]} & requested):
                    index["action", a].append(k)
        rows = [
            {"role": r, "form": k, "ids": ids}
            for (r, k), ids in sorted(index.items(), key=lambda p: (-len(p[1]), p[0]))
        ]
        # The inherited first-stream fault injection needs two distinct members.
        if rows and len(rows[0]["ids"]) < 2:
            order = json.loads((w / "native" / path.name).read_text())
            rows.insert(0, {"role": "check", "form": "probe", "ids": order[:2]})
        (dest / path.name).write_text(json.dumps(rows))
    assert len(plans) == 100 and sum(map(len, plans.values())) == 2000
    (out / "plans.json").write_text(json.dumps(plans))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
