"""Use the same paid reader cache. Clarifications are produced locally."""

import sys
from pathlib import Path

from competing_panel import DEMO
from fields_trial import ARMS
from leads_luna import write
from neighbor_panel import answer
from reader import digest, load
from temporal_evaluate import evaluate, grade, pickup


def names(lab):
    all_names = list(load(lab / "pool/packets.json"))
    assert len(all_names) == 200
    return all_names


def read(lab, live):
    selected = names(lab)
    answer(lab, live, ARMS[:2], selected)
    guards = load(lab / "guards.json")
    for name, _, item in pickup(lab, ["clarify"], selected):
        dest = lab / "answers" / (digest(item) + ".json")
        if name in guards:
            write(
                dest,
                {"text": guards[name], "finish": "stop", "id": "local-clarification"},
            )
        else:
            assert dest.exists()


if __name__ == "__main__":
    lab, base, hybrid, overlay = map(Path, sys.argv[2:6])
    if sys.argv[1] == "answer":
        read(lab, sys.argv[6:] == ["--live"])
    elif sys.argv[1] == "coverage":
        evaluate(lab, base, hybrid, overlay, ARMS)
    else:
        assert sys.argv[1] == "grade"
        grade(lab, base, overlay, ARMS)
        grade(lab, base, overlay, ARMS, DEMO, "example.csv")
        grade(lab, base, overlay, ARMS, names(lab), "temporal.csv")
