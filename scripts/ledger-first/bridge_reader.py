"""Predeclare additional conversations and seal each paired question before inference."""

import json
import sys
from pathlib import Path

from action_dials import STUDY as PRIOR
from clauses import csv_rows
from identity_slots_dates import verify
from inventory_reader import answer
from layout_reader import SEED, SPLITS, body, text
from measure import save, sha
from reader import digest, load, original

STUDY = "temporal-source-bridges"


def sample(notes):
    pilot = {r["name"] for r in csv_rows(notes / PRIOR / "reader.csv")}
    used = {k.rsplit("-", 1)[0] for k in pilot}
    assert len(used) == len(pilot) == 8
    names = {k: "pilot" for k in pilot}
    for split in SPLITS:
        pool = [
            r["scope"] + "-" + str(pos)
            for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
            if r["scope"].startswith(split + "-")
            for pos in (5, 6)
        ]
        count = 0
        for name in sorted(pool, key=lambda k: digest([SEED, k, "replicate"])):
            scope = name.rsplit("-", 1)[0]
            if scope in used:
                continue
            used.add(scope)
            names[name] = "additional"
            count += 1
            if count == 4:
                break
        assert count == 4
    return names


def prepare(s, notes, base, prev, out, phase):
    assert phase in ("pair", "source")
    first = phase == "pair"
    verify(notes, prev, "seal.csv", PRIOR if first else STUDY)
    arms = ("expanded", "linked") if first else ("source",)
    lab = out / phase
    folder = lab / "pack"
    folder.mkdir(parents=True)
    previous = {
        (r["name"], r["arm"]): r["request"]
        for r in csv_rows(notes / PRIOR / "reader.csv")
    }
    graphs = {
        r["scope"]: r["sha"]
        for r in csv_rows(notes / "temporal-event-spans/graphs.csv")
    }
    rows = []
    for name, group in sorted(sample(notes).items()):
        scope, num = name.rsplit("-", 1)
        f = base / "graph" / (scope + ".json")
        assert sha(f) == graphs[scope]
        bank = {"u" + k: v for k, v in load(f)[1].items()}
        q = load(s / "beam-m3-2026-12-17/data" / scope / "blind.json")[int(num) - 1][
            "question"
        ]
        plans = load(prev / "pack" / (scope + ".json"))[name]
        for arm in arms:
            req = body(original(), {"evidence": text(bank, plans[arm]), "question": q})
            h = digest(req)
            if first and group == "pilot":
                assert previous.pop((name, arm)) == h
            (folder / (h + ".json")).write_text(json.dumps(req))
            rows.append({"name": name, "group": group, "arm": arm, "request": h})
    assert not first or not previous
    save(lab / "reader.csv", sorted(rows, key=lambda r: digest([r["name"], r["arm"]])))
    files = [lab / "reader.csv", *sorted(folder.glob("*.json"))]
    save(
        lab / "seal.csv",
        [{"file": str(f.relative_to(lab)), "sha256": sha(f)} for f in files],
    )


def read(notes, out, phase, replay):
    assert phase in ("pair", "source")
    answer(
        notes, out / phase, replay, STUDY + "/" + phase, 48 if phase == "pair" else 24
    )


if __name__ == "__main__":
    cmd, phase = sys.argv[1:3]
    args = list(map(Path, sys.argv[3:]))
    if cmd == "prepare":
        prepare(*args, phase)
    else:
        assert cmd in ("answer", "offline")
        read(*args, phase, cmd == "offline")
