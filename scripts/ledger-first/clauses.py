"""Reconstruct exact support from frozen positions. No task labels in the packer."""

import csv
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import httpx
from reader import GRADE, HEADER, call, cases, digest, load, original, pack
from run_store import observed

NOTES = Path(__file__).resolve().parents[2] / "notes" / "ai-generated"
LIMIT = 16000
LEGEND = HEADER.rstrip() + " Optional final field quotes the exact user clause.\n"
CHANGE = re.compile(
    r"\b(?:instead|now|previously|originally|actually|formerly|rather|still|no longer|since|but|however|updated?|changed?|correct(?:ion|ed)?|revised?|replaced?|switched?|currently|until|from|to)\b",
    re.IGNORECASE,
)
WORD = re.compile(r"[^\W_]{3,}")


def encode(row):
    return json.dumps(row, ensure_ascii=False, separators=(",", ":"))


def tokens(text):
    return set(WORD.findall(text.casefold()))


def attach(rows, quotes, question, limit=LIMIT):
    assert len(rows) == len(quotes)
    assert [tuple(r[:2]) for r in rows] == sorted({tuple(r[:2]) for r in rows})
    words = tokens(question)

    def priority(i):
        row = rows[i]
        signals = (
            int(bool(row[6]))
            + int(row[2] in ("negative", "modal") or bool(CHANGE.search(quotes[i])))
            + int(not all(row[3:6]))
        )
        return -signals, -len(words & tokens(quotes[i])), row[0], row[1]

    lines = [encode(r) for r in rows]
    room = limit - len(LEGEND) - len("\n".join(lines))
    assert room >= 0
    chosen = []
    for i in sorted(range(len(rows)), key=priority):
        assert quotes[i].strip()
        marked = encode(rows[i] + [quotes[i]])
        cost = len(marked) - len(lines[i])
        if cost <= room:
            lines[i] = marked
            room -= cost
            chosen.append(i)
    result = LEGEND + "\n".join(lines)
    assert len(result) == limit - room
    return result, sorted(chosen)


def csv_rows(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def source(root, key, meta):
    paths = [
        root / "inputs" / (key + ".json"),
        root / "parsed" / (key + ".jsonl"),
        root / "runs" / key / "result.json",
    ]
    for p, col in zip(paths, ("input_sha", "hash", "reads_sha"), strict=True):
        assert hashlib.sha256(p.read_bytes()).hexdigest() == meta[col]
    msgs = dict(load(paths[0]))
    raw = [json.loads(line) for line in paths[1].read_bytes().splitlines()]
    index = {(r["src"], r["start"]): r for r in raw}
    assert len(index) == len(raw) == int(meta["rows"])
    return msgs, index, load(paths[2])


def prepare(root, base, hybrid, dest):
    meta = {r["key"]: r for r in csv_rows(NOTES / "ledger-query" / "datasets.csv")}
    previous = {r["name"]: r for r in csv_rows(NOTES / "ledger-first" / "mock.csv")}
    last = None
    saved = []
    for name, _, arm, q, evidence in cases(root, base, hybrid):
        assert digest(evidence) == previous.pop(name)["evidence_sha"]
        stem = name.rsplit("-", 1)[0]
        key, num = stem.rsplit("-", 1)
        if key != last:
            msgs, index, results = source(root, key, meta[key])
            last = key
        item = {"name": name, "question": q["question"], "evidence": evidence}
        if arm == "events":
            rows = results[int(num)]["96"]
            assert pack(rows) == evidence and len(rows) == evidence.count("\n")
            quotes = []
            for row in rows:
                turn, offset = row[:2]
                raw = index[turn, offset]
                text = msgs[turn]
                rec = observed(key, raw, text)
                assert [
                    rec[k] for k in ("mode", "actor", "action", "target", "numbers")
                ] == row[2:]
                assert 0 <= offset < raw["stop"] <= len(text)
                quotes.append(text[offset : raw["stop"]])
            body, selected = attach(rows, quotes, q["question"])
            item.update(
                name=stem + "-clauses",
                evidence=body,
                rows=len(rows),
                selected=selected,
                clauses_sha=digest(quotes),
            )
        assert len(item["evidence"]) <= LIMIT
        saved.append(item)
    assert not previous and len(saved) == len({r["name"] for r in saved}) == 64
    path = dest / "blind.json"
    if path.exists():
        assert load(path) == saved
    else:
        path.write_text(json.dumps(saved, ensure_ascii=False))
    print(
        len(saved),
        sum(len(x.get("selected", [])) for x in saved),
        sum(x.get("rows", 0) for x in saved),
    )


def inference(role, dest, base, expected_count=64):
    assert role in ("reader", "judge")
    folder = dest / role
    folder.mkdir(exist_ok=True)
    headers = {}
    if role == "reader":
        headers["Authorization"] = (
            "Bearer " + Path(os.environ["LEDGER_READER_KEY_FILE"]).read_text().strip()
        )
    port = int(os.environ["LEDGER_" + role.upper() + "_PORT"])
    assert 1 <= port <= 65535
    items = load(dest / "blind.json")
    assert len(items) == len({x["name"] for x in items}) == expected_count
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}",
        trust_env=False,
        headers=headers,
        timeout=300,
    ) as client:
        for item in items:
            name = item["name"]
            out = folder / (name + ".json")
            assert len(item["evidence"]) <= LIMIT
            if role == "reader":
                call(
                    client,
                    role,
                    out,
                    original(),
                    {"evidence": item["evidence"], "question": item["question"]},
                )
            else:
                src = dest / "reader" / out.name
                while not src.exists():
                    if (dest / "reader.status").exists():
                        raise RuntimeError("Missing answer")
                    time.sleep(2)
                key, num, _ = name.rsplit("-", 2)
                groups = load(base / "data" / key / "rubrics.json")
                q = [r for group in groups.values() for r in group][int(num)]
                assert item["question"] == q["question"]
                call(
                    client,
                    role,
                    out,
                    GRADE,
                    {
                        "question": q["question"],
                        "reference": q["answer"],
                        "rubric": q["rubric"],
                        "response": load(src)["text"],
                    },
                )


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(*map(Path, sys.argv[2:]))
    else:
        inference(sys.argv[1], *map(Path, sys.argv[2:]))
