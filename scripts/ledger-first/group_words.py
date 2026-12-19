"""Optional literal choice encoding. Archive only enum indices for BEAM."""

import json

from hint_luna import infer, parse
from hint_panel import read_codes
from measure import save


def vocabulary(words, indices):
    return {
        "type": "string",
        "enum": list(dict.fromkeys([""] + [words[i - 1] for i in indices if i])),
    }


def locate(words, indices, value):
    hits = [i for i in indices if i and words[i - 1] == value]
    return hits[0] if len(hits) == 1 else 0


def encode_choice(req, code):
    if not code:
        return ""
    props = req["text"]["format"]["schema"]["properties"]
    values = [
        str(x["enum"].index(v)) if x["type"] == "string" else v
        for x, v in zip(props.values(), code.split("|"), strict=True)
    ]
    return "|".join(values)


def resolve(req, code):
    if not code:
        return {}
    props = req["text"]["format"]["schema"]["properties"]
    result = {}
    for (k, x), v in zip(props.items(), code.split("|"), strict=True):
        if x["type"] == "string":
            assert int(v) >= 0
        result[k] = x["enum"][int(v)] if x["type"] == "string" else int(v)
    assert parse(req, json.dumps(result)) == result
    return result


def request_words(lab, jobs, path):
    raw = lab / "words-private.csv"
    infer(lab.parent, jobs, raw)
    data = read_codes(raw)
    save(
        path,
        [
            {"request": h, "code": encode_choice(req, data[h])}
            for h, req in jobs.items()
        ],
    )
