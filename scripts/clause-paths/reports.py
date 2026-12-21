"""Compare the same identifier reader on different text from each source."""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from fragment import read
from independent_search import terms
from measure import save

from clips import pack
from paths import build, leaders, quote


def mask(text, items, intervals):
    visible = [False] * len(text)
    for a, b in intervals:
        assert 0 <= a <= b <= len(text)
        visible[a:b] = [True] * (b - a)
    # Keep the positions stable without providing context from omitted words.
    trimmed = "".join(c if keep else " " for c, keep in zip(text, visible, strict=True))
    kept = [x for x in items if all(visible[x[1] : x[2]])]
    return trimmed, kept, sum(visible)


def run(s, notes, out):
    with (notes / "temporal-agreement/reports.csv").open() as f:
        raw = list(csv.DictReader(f))
    frames = json.loads((out / "fiction.json").read_text())
    observations = json.loads(
        (s / "field-observations-v1/parsed/fiction.json").read_text()
    )
    sealed = []
    query = set(terms("What did the witness report about the vehicle and its plate?"))
    for i, r in enumerate(raw, 1):
        key, text = r["id"], r["text"]
        claims = frames[key]
        items = [x for x in observations if x[0] == "u" + str(i)]
        act, _, start, _, _ = leaders(
            1, build([key], {key: text}, frames, [query]), query
        )
        spans = {
            "reserve": pack(
                text, [x for x in items if x[3] == "identifier"], reserve=True
            ),
            "fields": pack(text, [x for x in items if x[3] == "identifier"]),
            "all_predicates": [x[:2] for x in claims],
            "report": [[0, len(text)]],
        }
        for kind in ["bare", "context"]:
            spans[kind] = [quote(text, claims, int(act[0]), int(start[0]), kind)[:2]]
        for arm, intervals in spans.items():
            excerpt, values, cost = mask(text, items, intervals)
            for stage, cut in [
                ("receipt", int(r["received"])),
                ("final", max(int(t["received"]) for t in raw)),
                ("later", 31),
            ]:
                seen = {
                    x["id"] for x in raw if int(x["received"]) <= cut and x["id"] != key
                }
                pred = read(excerpt, values, seen, 5)
                assert pred["decision"] is None
                sealed.append(
                    dict(
                        id=key,
                        stage=stage,
                        arm=arm,
                        chars=cost,
                        matched_action=int(act[0] >= 0),
                        **pred,
                    )
                )
    assert len(sealed) == 360
    (out / "report-pages.json").write_text(json.dumps(sealed))
    with (notes / "temporal-agreement/routes-key.csv").open() as f:
        keys = {x["id"]: x for x in csv.DictReader(f)}
    groups = defaultdict(Counter)
    for p in sealed:
        gold = keys[p["id"]]
        actual, expected = p["pattern"], gold["pattern"]
        pairs = list(zip(actual, expected, strict=True))
        groups[p["stage"], p["arm"]].update(
            n=1,
            relay=int(gold["origin"] != p["id"]),
            matched_action=p["matched_action"],
            characters=p["chars"],
            needed=sum(b != "?" for a, b in pairs),
            matched=sum(a == b != "?" for a, b in pairs),
            wrong=sum(a != "?" and a != b for a, b in pairs),
            exact=int(actual == expected),
            open=int("?" in actual),
            conflict=int(p["conflict"]),
            empty=int(not p["chars"]),
        )
    save(
        out / "reports.csv", [dict(stage=k, arm=a, **v) for (k, a), v in groups.items()]
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
