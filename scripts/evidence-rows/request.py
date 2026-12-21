"""Small controlled grammar. Accept only exact subject aliases visible at the cutoff."""

import json
import sys
from pathlib import Path

FIELDS = {
    "where was ": "place",
    "when was ": "minute",
    "which vehicle was in ": "actor",
    "which vehicle and minute were in ": "joint",
}


def compile_request(question, known, visible):
    if type(known) is not int or known < 0:
        raise ValueError("invalid cutoff")
    text = " ".join(question.casefold().removesuffix("?").split())
    for prefix, field in FIELDS.items():
        if text.startswith(prefix):
            alias = text[len(prefix) :]
            ids = sorted(set(visible.get(alias, ())))
            if len(ids) != 1:
                return {
                    "status": "resolve_identity",
                    "field": field,
                    "alternatives": ids,
                }
            return {
                "status": "read",
                "params": {"slot": ids[0], "field": field, "known": known},
            }
    return {"status": "clarify_operation"}


def examples(out):
    visible = {
        "the repair": "bike-7/repair/place",
        "report r06": "r06",
        "report r20": "r20",
    }
    questions = [("Where was the repair?", t) for t in (2, 3, 4, 6, 9, 20)]
    questions.extend(
        (q, 31)
        for q in (
            "When was report r06?",
            "Which vehicle was in report r06?",
            "Which vehicle and minute were in report r20?",
        )
    )
    cases = []
    for q, t in questions:
        read = compile_request(q, t, {k: [v] for k, v in visible.items()})
        cases.append(dict(question=q, **read["params"]))
    (out / "examples-in.json").write_text(json.dumps(cases))


if __name__ == "__main__":
    examples(Path(sys.argv[1]))
