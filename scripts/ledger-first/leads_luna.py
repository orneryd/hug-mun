"""Metered Luna decisions and readers on frozen, label-free packets."""

import hashlib
import json
import os
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from joint_diagnostic import candidates
from joint_refs import PROMPT, pairs, rank, request
from reader import digest, load, original
from temporal_evaluate import pickup

LIMIT = 250_000
ARMS = ("strict", "broad", "calendar")
MAIN = ["assisted", *ARMS]


def body(prompt, data, limit):
    return {
        "model": "gpt-6-luna",
        "instructions": prompt,
        "input": json.dumps(data, ensure_ascii=False),
        "max_output_tokens": limit,
        "store": False,
        "service_tier": "default",
        "reasoning": {"effort": "none"},
    }


def identity(payload):
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()


def freeze(root, prior, lab):
    strict = load(prior / "index.json")
    packets = load(lab / "guarded/packets.json")
    broad = {}
    for name, row in strict.items():
        scope = name.rsplit("-", 1)[0]
        raw = dict(load(root / "inputs" / (scope + ".json")))
        items = list(candidates(scope, packets[name], raw, "split"))
        l, r = [rank(x, items) for x in row["refs"]] or [[], []]
        broad[name] = {
            "refs": row["refs"],
            "left": l,
            "right": r,
            "options": pairs(l, r),
        }
    assert len(strict) == len(broad) == 200
    write(lab / "index.json", {"strict": strict, "broad": broad})


def write(path, data):
    if path.exists():
        assert load(path) == data
    else:
        path.write_text(json.dumps(data))


def jobs(index):
    tasks = {}

    def collect(data, alphabet):
        payload = body(PROMPT, data, 32)
        key = identity(payload)
        tasks[key] = payload
        return {"key": key, "role": "U"}

    for rows in index.values():
        for row in rows.values():
            request(row["refs"], row["options"], collect)
    return tasks


def dispatch(lab, tasks, live):
    responses = {}
    if live:
        if os.getenv("ALLOW_LUNA") != "yes" or not __debug__:
            raise ValueError("hosted calls disabled")
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
        import api

        api.CAP = LIMIT
        c = api.Client(lab)

        def run(key):
            return c.complete(key, tasks[key])

        try:
            keys = list(tasks)
            if keys:
                run(keys[0])
            with ThreadPoolExecutor(max_workers=4) as pool:
                for i, _ in enumerate(pool.map(run, keys[1:]), 2):
                    if i % 20 == 0:
                        print("completed", i, flush=True)
        finally:
            c.http.close()
            c.conn.close()
    import sqlite3
    from contextlib import closing

    with closing(
        sqlite3.connect((lab / "meter.sqlite").as_uri() + "?mode=ro", uri=True)
    ) as db:
        for key, sha, status, data, meta in db.execute(
            "SELECT name,hash,status,response,info FROM calls"
        ):
            if key in tasks and status == "ok":
                assert key == sha == identity(tasks[key]) and key not in responses
                assert json.loads(meta)["model"] == "gpt-6-luna"
                responses[key] = data.strip()
    assert responses.keys() == tasks.keys()
    return responses


def select(lab, live):
    index = load(lab / "index.json")
    tasks = jobs(index)
    print("resolver requests", len(tasks), flush=True)
    outputs = dispatch(lab, tasks, live)

    def ask(data, alphabet):
        key = identity(body(PROMPT, data, 32))
        text = outputs[key]
        valid = text in set(alphabet)
        return {"key": key, "role": text if valid else "U"}

    for arm, rows in index.items():
        for r in rows.values():
            r.update(request(r["refs"], r["options"], ask))
        print(arm, Counter((bool(x["key"]), x["vote"]) for x in rows.values()))
    write(lab / "selected.json", index)


def readers(lab):
    data = {}
    for _, _, item in pickup(lab, MAIN):
        assert len(item["evidence"]) <= 16000 and set(item) == {"question", "evidence"}
        data[digest(item)] = body(original(), item, 1100)
    return data


def answer(lab, live):
    inputs = readers(lab)
    tasks = {identity(p): p for p in inputs.values()}
    print("answer requests", len(tasks), flush=True)
    outputs = dispatch(lab, tasks, live)
    for key, payload in inputs.items():
        response = outputs[identity(payload)]
        assert response
        write(
            lab / "answers" / (key + ".json"),
            {"text": response, "finish": "stop", "id": identity(payload)},
        )


if __name__ == "__main__":
    if sys.argv[1] == "freeze":
        freeze(*map(Path, sys.argv[2:]))
    else:
        {"select": select, "answer": answer}[sys.argv[1]](
            Path(sys.argv[2]), sys.argv[3:] == ["--live"]
        )
