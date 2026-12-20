"""One blind request per draft line, sharing only the ingestion index."""

import json
import sys
from pathlib import Path

import httpx

from choice_reader import SYSTEM
from clauses import csv_rows
from identity_slots_dates import verify
from layout_call import READER, invoke, server
from layout_reader import SEED, STUDY, body
from measure import save, sha
from reader import digest, load
from repeated_events import pack
from repeated_search import STUDY as PRIOR
from timeline_axes import STUDY as AXES


def accept(k, n, allowed=True):
    return k if allowed and 1 <= k <= n else 0


def prepare(s, notes, base, axes, layouts, out):
    verify(notes, layouts, "seal.csv", PRIOR)
    assert sha(axes / "cases.json") == next(
        r["sha256"]
        for r in csv_rows(notes / AXES / "seal.csv")
        if r["file"] == "cases.json"
    )
    hashes = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    cases = load(axes / "cases.json")
    picks = load(layouts / "choices.json")
    folder = out / "events"
    folder.mkdir(exist_ok=True)
    rows = []
    for name, case in sorted(cases.items()):
        scope, num = name.rsplit("-", 1)
        file = base / "graph" / (scope + ".json")
        assert sha(file) == hashes[scope]
        bank = {"u" + k: v for k, v in load(file)[1].items()}
        q = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")[int(num) - 1][
            "question"
        ]
        choices = picks[name + "_384"]["all"]
        packed, size, _ = pack(bank, choices, 384)
        assert packed == choices
        shown = 0
        for i, (line, opts) in enumerate(
            zip(case["lines"], choices[1:], strict=True), 1
        ):
            order = sorted(range(len(opts)), key=lambda j: digest([SEED, name, i, j]))
            assert len(order) <= 3
            options = {}
            for letter, j in zip("ABC", order):
                t, a = opts[j]
                lo, hi, raw = bank["u" + str(t)][a][:3]
                shown += len(f"[u{t}@{lo}:{hi}] {raw}\n")
                options[letter] = raw
            req = body(
                SYSTEM.replace("return U", "return X"),
                {"question": q, "target": line, "assertions": options},
                options,
            )
            h = digest(req)
            (folder / (h + ".json")).write_text(json.dumps(req))
            rows.append(
                {
                    "name": name,
                    "line": i,
                    "permutation": "p" + "".join(str(j + 1) for j in order),
                    "request": h,
                    "distinct": size,
                    "shown": shown,
                }
            )
        assert shown <= 16000, (name, shown)
    assert len(cases) == 234 and len(rows) == 1721
    save(out / "events.csv", rows)
    print(len(rows), max(r["shown"] for r in rows))


def choose(notes, out, replay):
    assert sha(out / "events.csv") == sha(notes / STUDY / "events.csv")
    rows = csv_rows(out / "events.csv")
    folder = out / "selections"
    folder.mkdir(exist_ok=True)
    result = []
    with httpx.Client(
        base_url="http://127.0.0.1:19236", trust_env=False, timeout=180
    ) as c:
        alias = None if replay else server(c, READER)
        for i, r in enumerate(rows, 1):
            h = r["request"]
            req = load(out / "events" / (h + ".json"))
            assert digest(req) == h
            p = r["permutation"][1:]
            f = folder / (h + ".json")
            letter = "-"
            if p:
                assert not replay or f.exists()
                a = invoke(c, alias, folder, h, req)
                assert a["finish"] == "stop"
                letter = a["text"].strip()
                assert letter in [*"ABC"[: len(p)], "X"]
            rank = int(p["ABC".index(letter)]) if letter not in ("-", "X") else 0
            result.append(
                {
                    "name": r["name"],
                    "line": r["line"],
                    "n": len(p),
                    "letter": letter,
                    "rank": accept(rank, len(p)),
                    "sha256": sha(f) if p else "",
                }
            )
            if i % 50 == 0:
                print(i, len(rows), flush=True)
    save(out / "selections.csv", result)
    if replay:
        assert sha(out / "selections.csv") == sha(notes / STUDY / "selections.csv")


if __name__ == "__main__":
    paths = list(map(Path, sys.argv[2:]))
    if sys.argv[1] == "prepare":
        prepare(*paths)
    else:
        assert sys.argv[1] in ("select", "replay")
        choose(*paths, sys.argv[1] == "replay")
