"""Issue label-free global searches and regenerate focused keywords per encoder."""

import json
import subprocess
import sys
from itertools import chain
from pathlib import Path

import numpy as np
from encode import check, lab, load, root, rows

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "query"))

from questions import generate


def extract(split):
    source = load(lab / "scoped" / split / "request.json")
    docs = {v["id"]: v for v in source["items"]}
    qs = [q for q in source["queries"] if not q.get("section")]
    assert len(qs) == 70
    table = []
    for key, scope, text in rows(split):
        v = qs[int(key[1:]) - 1] if key.startswith("q") else docs.pop(key)
        assert v["text"] == text and v["scope"] == scope
        table.append(v["vec"])
    assert not docs
    arr = np.asarray(table, dtype="f")
    check(arr, len(table), 384)
    np.save(root / split / "mini.npy", arr)


def run(directory, items, queries):
    directory.mkdir()
    with (
        (directory / "search.log").open("wb") as log,
        subprocess.Popen(
            [root / "recall"], stdin=subprocess.PIPE, stdout=log, stderr=log, cwd=directory
        ) as p,
    ):
        p.stdin.write(b'{"items":[')
        for i, row in enumerate(items):
            if i:
                p.stdin.write(b",")
            p.stdin.write(json.dumps(row, allow_nan=False).encode())
        p.stdin.write(b'],"queries":' + json.dumps(queries, allow_nan=False).encode() + b"}")
        p.stdin.close()
        if p.wait():
            raise RuntimeError(directory)
    records = load(directory / "rankings.json")
    assert len(records) == len(queries) == 70
    return records


def search(split, model):
    folder = root / split
    if model == "mini" and not (folder / "mini.npy").exists():
        extract(split)
    arr = np.load(folder / (model + ".npy"))
    raw = load(lab / "ordering" / split / "input.json")
    norm = load(lab / "ordering" / split / "stem.json")
    sections = load(lab / "ordering" / split / "sections.json")
    section = {
        k: f"{c}Section{j}"
        for c, parts in sections.items()
        for j, part in enumerate(parts)
        for k in part
    }
    table = list(rows(split))
    check(arr, len(table), 384 if model in ("mini", "small") else 1024)
    assert len(section) + 70 == len(table)
    items = [
        {"id": k, "scope": c, "text": s, "stem": norm["turns"][k]["text"], "section": section[k]}
        for k, c, s in table[:-70]
    ]
    qs = [
        {"scope": q["conv"], "kw": q["kw"], "stem": t["kw"], "depth": 40, "vec": v.tolist()}
        for q, t, v in zip(raw["queries"], norm["queries"], arr[-70:], strict=True)
    ]
    base = run(
        folder / model,
        (dict(item, vec=vec.tolist()) for item, vec in zip(items, arr[:-70], strict=True)),
        qs,
    )
    idx = {c: {k: i for i, k in enumerate(chain.from_iterable(parts))} for c, parts in sections.items()}
    docs = {c: [set(norm["turns"][k]["text"].split()) for k in pos] for c, pos in idx.items()}
    vectors = [[idx[q["scope"]][k] for k in hit["vector-40"]] for hit, q in zip(base, qs)]
    variants = generate(raw["queries"], set(load(lab / "ordering/stop.json")), docs, vectors)
    focused = []
    for (_, arms, _), q in zip(variants, qs, strict=True):
        assert " ".join(arms[0]) == q["stem"] and arms[-1]
        kw = " ".join(arms[-1])
        focused.append({"scope": q["scope"], "kw": kw, "stem": kw, "depth": 40})
    (folder / model / "feedback.json").write_text(json.dumps(focused))
    words = run(folder / model / "feedback", items, focused)
    hits = []
    for q, b, f in zip(qs, base, words, strict=True):
        hit = [
            [idx[q["scope"]][k] for k in channel]
            for channel in (
                b["porter-hybrid-40"],
                b["porter-keyword-40"],
                b["vector-40"],
                f["porter-keyword-40"],
            )
        ]
        assert all(0 < len(channel) <= 40 and len(channel) == len(set(channel)) for channel in hit)
        hits.append(hit)
    (folder / model / "hits.json").write_text(json.dumps(hits))
    print("searched", split, model, flush=True)


if __name__ == "__main__":
    search(*sys.argv[1:])
