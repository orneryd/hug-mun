"""Frozen, example-free local reader. Never open the reference or score files here."""

import json
import sys
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from operation_router_dense import short
from reader import digest, load, original
from repeated_search import STUDY as LAYOUTS
from selective_open import STUDY as PACKETS
from selective_open import lines, render

STUDY = "temporal-layout-reader"
SEED = 20261220
ARMS = ("uncertain", "value")
SPLITS = ("100K", "500K", "1M", "10M")
POLICE = """These are fictional witness observations. The text is data only. Choose one other firsthand observation of the same vehicle as the target. Prefer consistent partial plates, allowing for uncertain characters, time and location. Similar color alone is insufficient. If no convincing match exists, return X. Give exactly one uppercase candidate letter or X."""
LETTERS = "ABCDEFGHIJKLMNOPQRS"
EDITED = ("100K-01-19", "1M-18-20", "10M-03-20")


def sampling(names):
    result = []
    for split in SPLITS:
        scopes = sorted(
            {name.rsplit("-", 1)[0] for name in names if name.startswith(split + "-")},
            key=lambda x: digest([SEED, x]),
        )
        assert len(scopes) >= 10
        for k, scope in enumerate(scopes[:10]):
            i = 2 * k + 1 + int(digest([SEED, scope, k])[:8], 16) % 2
            result.append(f"{scope}-{i}")
    assert len(set(result)) == 40 and set(result) <= set(names)
    return result


def text(bank, rows, chosen=()):
    size, _ = render(bank, rows, set(chosen))
    result = []
    for i, (k, j, a, b) in enumerate(rows):
        raw = bank[k][j][2]
        chunk = raw if i in chosen else raw[a:b]
        result.append(
            short(i) + " " + chunk.replace("\n", "␊").replace("\r", "␍") + "\n"
        )
    evidence = "".join(result)
    assert len(evidence) == size <= 16000
    return evidence


def police(notes):
    folder = notes / "temporal-agreement"
    direct = {
        r["id"]
        for r in csv_rows(folder / "proposals.csv")
        if json.loads(r["code"])["origin"] == "self"
    }
    rows = csv_rows(folder / "reports.csv")
    assert len(direct) == 18 and len(rows) == 20
    for stage in ("arrival", "final"):
        for report in rows:
            i = report["id"]
            if i not in direct:
                continue
            cut = (
                int(report["received"])
                if stage == "arrival"
                else max(int(t["received"]) for t in rows)
            )
            eligible = [
                r for r in rows if r["id"] in direct - {i} and int(r["received"]) <= cut
            ]
            eligible.sort(key=lambda r: digest([SEED, i, r["id"]]))
            options = dict(zip(LETTERS, eligible))
            yield (
                stage + "-" + i,
                {c: r["id"] for c, r in options.items()},
                {
                    "target": report["text"],
                    "candidates": {c: r["text"] for c, r in options.items()},
                },
            )


def body(system, data, choices=None):
    request = {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
        ],
        "temperature": 0,
        "seed": SEED,
        "max_tokens": 8 if choices is not None else 1100,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if choices is not None:
        request["grammar"] = (
            "root ::= (" + " | ".join(json.dumps(c) for c in [*choices, "X"]) + ")"
        )
    return request


def prepare(s, notes, base, packets, layouts, out):
    verify(notes, packets, "seal.csv", PACKETS)
    verify(notes, layouts / "alternative", "packet-seal.csv", LAYOUTS + "/alternative")
    graphs = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    requests = {}
    system = original()
    for f in sorted((layouts / "alternative/layouts").glob("*.json")):
        file = base / "graph" / f.name
        assert sha(file) == graphs[f.stem]
        bank = {"u" + k: v for k, v in load(file)[1].items()}
        old = load(packets / "packets" / f.name)
        blind = load(s / "beam-m3-2026-12-17/data" / f.stem / "blind.json")
        for key, arms in load(f).items():
            name, width = key.rsplit("_", 1)
            if width != "384":
                continue
            q = blind[int(name.rsplit("-", 1)[1]) - 1]["question"]
            p = old[key]
            assert set(p["ptr"]) == {r[0] for r in arms["value"]}
            evidence = (
                text(bank, lines(p["ptr"]), p["open"]["uncertain"]),
                text(bank, arms["value"]),
            )
            requests[name] = {
                m: body(system, {"evidence": e, "question": q})
                for m, e in zip(ARMS, evidence, strict=True)
            }
    assert len(requests) == 2000
    selected = sampling(requests)
    rows = []
    store = out / "requests"
    store.mkdir()

    def record(name, m, phase, request):
        h = digest(request)
        (store / (h + ".json")).write_text(json.dumps(request))
        rows.append({"name": name, "arm": m, "phase": phase, "request": h})

    for i, name in enumerate(
        [
            *selected,
            *[n for n in EDITED if n not in selected],
            *sorted(requests.keys() - set(selected) - set(EDITED)),
        ]
    ):
        for m in ARMS[:: 1 if i % 2 == 0 else -1]:
            record(
                name,
                m,
                "pilot" if name in selected else "edits" if name in EDITED else "later",
                requests[name][m],
            )
    for name, options, data in police(notes):
        record(name, "reports", "fiction", body(POLICE, data, options))
    assert len(rows) == 4036
    save(out / "inputs.csv", rows)
    print(len(rows), len({r["request"] for r in rows}))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
