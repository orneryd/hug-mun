"""Question-side read. No scoring labels. Store the source positions for every read."""

import json
import sys
from itertools import zip_longest
from pathlib import Path

from reply_score import tables
from select_rows import Bank


def arms(ids, fields, roles):
    def match(j):
        return fields[j][3] in roles

    eligible = [j for j in ids if fields[j][4] == "statement"]
    ranked = sorted(ids, key=lambda j: not match(j))
    reserved = ids[:5]
    if not any(map(match, reserved)):
        later = next((j for j in ids[5:25] if match(j)), None)
        if later is not None:
            reserved = ids[:4] + [later]
    return {
        "keep": ids[:5],
        "statement": eligible[:5],
        "role_first": ranked[:5],
        "reserve": reserved,
        "exhaustive": ids,
    }


def extra(core, wide, leads):
    known = set(core)
    added = list(dict.fromkeys(x for x in leads if x not in known))[:5]
    lexical = [x for x in wide if x not in known]
    n = min(len(added), len(lexical))
    return {"typed": added[:n], "lexical": lexical[:n]}


def run(prior, prev, out):
    plans = json.loads((out / "plans.json").read_text())
    archive = tables(prev, "exchanges.jsonl")
    with (
        (out / "native.jsonl").open() as live,
        (prior / "native.jsonl").open() as frozen,
        (prior / "choices.jsonl").open() as choices,
        (out / "reads.jsonl").open("x") as dest,
    ):
        for a, b, c in zip(live, frozen, choices, strict=True):
            g, old, picks = map(json.loads, [a, b, c])
            k = g["scope"]
            assert (
                k == old["scope"] == picks["scope"] and g["answers"] == old["answers"]
            )
            fields = g["fields"]
            for x, y in zip(fields, old["fields"], strict=True):
                assert x[:3] == y[:3] and x[5:] == y[5:]
            bank = Bank(old["fields"])
            answers = []
            for plan, h, ctl, external in zip(
                plans.pop(k),
                g["answers"],
                picks["choices"],
                archive.pop(k),
                strict=True,
            ):
                groups = []
                if plan["field"] != "report":
                    for req, first in zip(plan["requests"], ctl, strict=True):
                        ids = bank.query(
                            req, plan["field"], h["base"], h["guided"], limit=None
                        )["all"]["picks"]
                        assert ids[:5] == first["all"]["picks"]
                        groups.append(arms(ids, fields, req["roles"]))
                leads = [
                    fields[j][0]
                    for chunk in zip_longest(*(q["reserve"] for q in groups))
                    for j in chunk
                    if j is not None
                ]
                answers.append(
                    {
                        "groups": groups,
                        "guided": extra(h["guided"], h["wide"], leads),
                        "archive": extra(external["back"], h["wide"], leads),
                    }
                )
            print(json.dumps({"scope": k, "answers": answers}), file=dest)
    assert not plans and not archive


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
