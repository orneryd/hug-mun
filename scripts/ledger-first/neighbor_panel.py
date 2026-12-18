"""Read only changed packets with Luna. Grade against both sets of rubrics locally."""

import sys
from pathlib import Path

from leads_luna import body, dispatch, identity, write
from neighbor_trial import MAIN
from reader import digest, load, original
from temporal_evaluate import evaluate, grade, pickup


def inputs(lab, arms=MAIN, names=None):
    tasks = {}
    for _, _, item in pickup(lab, arms, names):
        assert len(item["evidence"]) <= 16000
        tasks[digest(item)] = body(original(), item, 1100)
    return tasks


def answer(lab, live, arms=MAIN, names=None):
    items = inputs(lab, arms, names)
    missing = {}
    for key, p in items.items():
        path = lab / "answers" / (key + ".json")
        if path.exists():
            assert load(path)["id"] == identity(p)
        else:
            missing[identity(p)] = p
    print(len(items), "unique answers,", len(missing), "new requests", flush=True)
    results = dispatch(lab, missing, live) if missing else {}
    for key, p in items.items():
        h = identity(p)
        if h in results:
            assert results[h]
            write(
                lab / "answers" / (key + ".json"),
                {"text": results[h], "id": h, "finish": "stop"},
            )


if __name__ == "__main__":
    lab, base, hybrid, overlay = map(Path, sys.argv[2:6])
    if sys.argv[1] == "answer":
        answer(lab, sys.argv[6:] == ["--live"])
    elif sys.argv[1] == "coverage":
        evaluate(lab, base, hybrid, overlay, MAIN)
    else:
        assert sys.argv[1] == "grade"
        grade(lab, base, overlay, MAIN)
