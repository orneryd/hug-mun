"""Check and export question text only. Scoring IDs never enter the search input."""
import json
import sys
from pathlib import Path


def normalize(q):
    return " ".join(q.casefold().split()).rstrip(" ?.! ")


def prepare(writer, replay, data, histories=("05", "14")):
    prior = {normalize(q) for path in replay.glob("*.json")
             for _, q, _ in json.loads(path.read_text())["questions"]}
    assert len(list(replay.glob("*.json"))) == 100
    for suffix in histories:
        name = "100K-" + suffix
        questions = json.loads((writer / (suffix+".questions")).read_text())
        gold = json.loads((writer / (suffix+".gold")).read_text())
        original = json.loads((replay / (name+".json")).read_text())
        keys = {row[1] for row in original["turns"]}
        assert len(questions) == len(gold) == 8 and len(original["questions"]) == 20
        for i, (q, row) in enumerate(zip(questions, gold, strict=True)):
            assert normalize(q) and normalize(q) not in prior
            prior.add(normalize(q))
            ids = row["ids"]
            assert row["why"] and ids and set(ids) <= keys and len(ids) == len(set(ids))
            assert (len({(int(k[1:])+1)//2 for k in ids}) == 1) == (i < 4)
        texts = questions + [q for _, q, _ in original["questions"]]
        (data / (name + ".questions")).write_text(json.dumps(texts) + "\n")


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
