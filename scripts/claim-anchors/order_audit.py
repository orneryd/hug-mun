"""Post-hoc wording diagnostic on already frozen retrieval. No answer generation."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from measure import group_sources, save
from reader import load
from sequence_score import chronology


def audit(s, out):
    runs = {
        r["scope"]: r["answers"]
        for r in map(json.loads, (out / "refill.jsonl").read_text().splitlines())
    }
    totals = defaultdict(Counter)
    for scope, turns, labels in chats(s, True):
        source = {
            r["id"]: [(0, len(r["text"]), r["text"])]
            for r in load(out / "input" / (scope + ".json"))["reports"]
        }
        tasks = [
            (cat, t) for cat, items in ast.literal_eval(labels).items() for t in items
        ]
        overlay = load(s / "event-spans-v1/corrected" / scope / "rubrics.json")
        assert [q for k, q in tasks if k == "event_ordering"] == overlay[
            "event_ordering"
        ]
        for (cat, q), arm in zip(tasks, runs.pop(scope), strict=True):
            if cat != "event_ordering":
                continue
            groups = group_sources(q, turns)
            refs = q["rubric"]
            for name in [
                "Wide",
                "Deep",
                "Dense",
                "Alternate",
                "Adjacent",
                "Union",
                "Archive",
                "Local",
                "Broad",
                "GuidedLocal",
                "Single2",
                "Local2",
                "Broad2",
                "GuidedLocal2",
            ]:
                if name == "Union":
                    chosen = set(arm["Dense"]) | set(arm["Adjacent"])
                elif name == "Archive":
                    chosen = source
                else:
                    chosen = arm[name]
                ordered, possible = chronology(
                    groups, refs, {k: source[k] for k in chosen}
                )
                for split in [scope.split("-")[0], "all"]:
                    c = totals[split, name]
                    c.update(
                        questions=1,
                        read=len(chosen),
                        targets=len(refs),
                        matches=possible,
                        ordered=ordered,
                        full=int(ordered == len(refs)),
                    )
    assert not runs and totals["all", "Archive"]["questions"] == 200
    save(
        out / "order.csv",
        [{"split": s, "method": m, **c} for (s, m), c in sorted(totals.items())],
    )


if __name__ == "__main__":
    audit(*map(Path, sys.argv[1:]))
