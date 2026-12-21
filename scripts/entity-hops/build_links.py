"""Index literal participants. No cross-history dictionary or resolved identities."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from glossary import EXCLUDE
from prepare_parents import STOP
from requests_follow import GENERIC

SKIP = (
    GENERIC
    | EXCLUDE
    | STOP
    | {
        "anyone",
        "everyone",
        "somebody",
        "someone",
        "something",
        "myself",
        "yourself",
        "ourselves",
        "himself",
        "herself",
        "itself",
        "themselves",
        "that",
        "these",
        "those",
        "this",
        "others",
        "nothing",
        "everything",
        "anything",
        "them",
        "his",
        "hers",
        "mine",
        "yours",
        "whom",
        "such",
        "stuff",
    }
)
LABELS = {"PERSON", "GPE", "FAC", "LOC", "ORG", "PRODUCT", "WORK_OF_ART", "EVENT"}


def groups(reports, actions, names):
    slots = defaultdict(lambda: defaultdict(list))
    for r in reports:
        uid = r["id"]
        text = r["text"]

        def insert(role, a, b, verb, span, text=text, uid=uid):
            form = " ".join(text[a:b].casefold().split())
            if len(form) < 3 or form in SKIP or not any(c.isalpha() for c in form):
                return
            slots[(role, form)][uid].append([a, b, verb, span])

        for left, right, lo, hi, act, who, what, flags in actions[uid]:
            assert text[lo:hi] and 0 <= left <= lo < hi <= right <= len(text)
            for role, pos in (("actor", who), ("object", what)):
                if pos:
                    insert(role, *pos, act, [lo, hi])
        for x in names[uid]:
            a, b = x["Lo"], x["Hi"]
            assert text[a:b] == x["Surface"]
            if x["Label"] not in LABELS:
                continue
            verbs = [
                (hi - lo, act, [p, q])
                for lo, hi, p, q, act, *_ in actions[uid]
                if lo <= a and b <= hi
            ]
            _, act, span = min(verbs, default=(0, "", []))
            insert(x["Label"], a, b, act, span)
    return [
        {
            "role": role,
            "form": form,
            "items": [{"id": k, "refs": v} for k, v in group.items()],
        }
        for (role, form), group in sorted(slots.items())
        if 2 <= len(group) <= 64
    ]


def run(s, out):
    dest = out / "groups"
    dest.mkdir()
    with (s / "action-rows-v1/main/actions.jsonl").open() as f:
        for row in map(json.loads, f):
            file = row["scope"] + ".json"
            raw = json.loads((out / "input" / file).read_text())
            names = json.loads(
                (s / "name-register-v1/full/projected" / file).read_text()
            )
            detected = defaultdict(list)
            for x in names["rows"]:
                detected[x["Source"]].append(x)
            assert set(row["spans"]) == {x["id"] for x in raw["reports"]}
            data = groups(raw["reports"], row["spans"], detected)
            (dest / file).write_text(json.dumps(data, separators=(",", ":")))
    assert len(list(dest.glob("*.json"))) == 100


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
