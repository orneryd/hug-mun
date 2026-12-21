"""Additional phrasings sealed after the two heads. No tuning or retries."""

import csv
import sys
from pathlib import Path

from exercise import TODAY, snapshot

CASES = {
    "resolve": [
        'What record is named "night sail"?',
        'Could you identify "night sail" for me?',
        'What is the actual name behind "night sail"?',
        'Find the single item denoted by "night sail".',
        'Which entry goes by "night sail"?',
        'To what does the label "night sail" point?',
    ],
    "related": [
        'What records connect directly to "night sail"?',
        'Which items are linked to "night sail"?',
        'Follow the outgoing connections of "night sail".',
        'Name the neighbors of "night sail".',
        'What else relates to "night sail"?',
        'List the records adjacent to "night sail".',
    ],
    "count": [
        'How many items are of type "parcel"?',
        'Give me the number of "parcel" records.',
        'What is the total count for "parcel"?',
        'How large is the "parcel" category?',
        'Count every instance of "parcel".',
        'What number of entries have the kind "parcel"?',
    ],
    "list": [
        'Show every entry of type "parcel".',
        'List the records classified as "parcel".',
        'Which entries belong to "parcel"?',
        'Enumerate the items in "parcel".',
        'Return all keys of kind "parcel".',
        'Give me the complete list for "parcel".',
    ],
}
EXPECTED = {
    "count": {"result": "count", "values": [4]},
    "list": {"result": "list", "values": ["e1", "e2", "e3", "e4"]},
    "related": {"result": "related", "keys": ["e3"]},
    "resolve": {"result": "resolve", "key": "e1", "title": "Mauve parcel"},
}


def run(out):
    sys.path.insert(0, str(Path.cwd()))
    import mlx.core as mx
    from access_host import execute, fixture, slots
    from access_train import features, predict

    data = snapshot(TODAY)
    data["Edges"].append({"From": "e1", "To": "e3", "Kind": "RELATED", "Props": {}})
    rows = []
    with fixture(data) as db, features("qat1kd") as encode:
        heads = {
            n: mx.load("results/access/" + n + "qat1kd.safetensors")
            for n in ("", "contrast-")
        }
        for op, questions in CASES.items():
            for i, q in enumerate(questions, 1):
                assert execute(db, op, q, TODAY) == EXPECTED[op]
                vec = encode(slots(q)[0])
                for n, head in heads.items():
                    predicted = predict(head, vec)
                    row = execute(db, predicted, q, TODAY)
                    rows.append(
                        {
                            "goal": op,
                            "case": i,
                            "model": "contrast" if n else "baseline",
                            "op": predicted,
                            "exact": int(row == EXPECTED[op]),
                        }
                    )
    with (out / "transfer.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
