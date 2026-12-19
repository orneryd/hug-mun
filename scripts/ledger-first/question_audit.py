"""Decode grounded proposals. Review labels never enter retrieval."""

from whole_question import literal
import sys
from collections import Counter
from pathlib import Path
from clauses import csv_rows
from measure import save
from reader import digest, load
from whole_question import decode, identity, question, refs, tokens, PRONOUNS


def proposals(packets, predictions):
    inputs = load(packets)
    rows = csv_rows(predictions)
    assert len(inputs) == len(rows) == 200 and sorted(inputs) == [
        r["name"] for r in rows
    ]
    for r in rows:
        name = r["name"]
        text = inputs[name]["question"]
        words = tokens(text)
        assert (
            digest(words) == r["tokens"]
            and identity(
                (literal if predictions.name == "literal.csv" else question)(text)
            )
            == r["request"]
        )
        yield name, text, words, decode(words, r["prediction"])


def valid(x):
    return bool(
        x["lo"]
        and x["lo"] <= x["action"] <= x["hi"]
        and (not x["ordinal"] or x["lo"] <= x["ordinal"] <= x["hi"])
    )


def anchors(words, data):
    return {
        i: j
        for i in refs(words)
        if (j := data[f"p{i}"]) and words[j - 1].casefold() not in PRONOUNS
    }


def run(packets, study, lab, filename="questions.csv"):
    key = {
        (r["name"], int(r["position"])): r for r in csv_rows(study / "review-key.csv")
    }
    checks = []
    readable = []
    sample = []
    for idx, (name, text, words, x) in enumerate(proposals(packets, study / filename)):
        links = anchors(words, x)

        def word(i):
            return words[i - 1] if i else ""

        detail = {
            "name": name,
            "question": text,
            "reading": " ".join(
                w + (" [" + word(links[i]) + "]" if i in links else "")
                for i, w in enumerate(words, 1)
            ),
        }
        for i in refs(words):
            r = key.pop((name, i))
            j = x[f"p{i}"]
            checks.append(r | {"proposed": j, "exact": int(j == int(r["target"]))})
        for side in "ab":
            v = x[side]
            detail[side] = " / ".join(
                [v["role"], word(v["action"]), word(v["actor"]), word(v["ordinal"])]
            )
            detail[side + "_span"] = " ".join(words[v["lo"] - 1 : v["hi"]])
            detail[side + "_valid"] = int(valid(v))
        readable.append(detail)
        if idx % 10 == 0:
            sample.append(detail)
    assert not key
    save(lab / "referents.csv", checks)
    save(lab / "readings.csv", readable)
    save(lab / "sample.csv", sample)
    print(Counter((r["kind"], r["exact"]) for r in checks))
    print(Counter(r["a_valid"] + r["b_valid"] for r in readable))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), *sys.argv[4:])
