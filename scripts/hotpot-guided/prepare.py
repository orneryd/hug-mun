import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from corpus import model


def lines(name):
    with open(name) as stream:
        yield from stream


def records(score=False):
    cols = ["id", "question", "context"] + (
        ["answer", "supporting_facts"] if score else []
    )
    table = pq.read_table(
        "hotpot.parquet", columns=cols, filters=[("type", "=", "bridge")]
    )
    ids = table.column("id").to_pylist()
    ix = sorted(range(len(ids)), key=lambda i: hashlib.sha256(ids[i].encode()).digest())
    old = set(Path(__file__).with_name("excluded.txt").read_text().splitlines())
    assert {ids[i] for i in ix[:400]} == old
    fresh = {ids[i] for i in ix[400:800]}
    assert len(fresh) == 400 and not fresh & old
    return table.take(ix[400:800]).to_pylist()


def norm(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def fold(s):
    return " ".join(
        re.findall(
            r"[^\W_]+",
            "".join(
                c
                for c in unicodedata.normalize("NFKD", s.casefold())
                if not unicodedata.combining(c)
            ),
        )
    )


def has(t, b):
    return bool(t and re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", b))


def edges(names, ss):
    ownership = defaultdict(set)
    for j, t in enumerate(names):
        for key in [fold(t), fold(re.sub(r"\s*\([^()]*\)$", "", t))]:
            if len(key) >= 4:
                ownership[key].add(j)
    aliases = [
        [a for a, owners in ownership.items() if owners == {j}]
        for j in range(len(names))
    ]
    raw = []
    ext = []
    witness = {}
    for i, lines in enumerate(ss):
        full = norm("".join(lines))
        for j, t in enumerate(names):
            if i == j:
                continue
            exact = has(norm(t), full)
            if exact:
                raw.append([i, j])
            evidence = [
                k
                for k, s in enumerate(lines)
                if has(norm(t), norm(s)) or any(has(a, fold(s)) for a in aliases[j])
            ]
            if exact or evidence:
                ext.append([i, j])
                witness[f"{i}/{j}"] = evidence
    return {"Literal": raw, "Expanded": ext, "Witness": witness}


if __name__ == "__main__":
    texts = []
    with open("hot.jsonl", "w") as f:
        for q in records():
            names = q["context"]["title"]
            ss = q["context"]["sentences"]
            assert 2 <= len(names) == len(set(names)) == len(ss) <= 32
            bodies = ["".join(a).strip() for a in ss]
            full = [(a + " " + b).strip() for a, b in zip(names, bodies)]
            texts.extend(full + names + bodies + [q["question"]])
            print(
                json.dumps(
                    dict(ID=q["id"], Text=q["question"], Pages=full, **edges(names, ss))
                ),
                file=f,
            )
    encode = model("sentence-transformers")
    mat = np.empty((len(texts), 384), np.float32)
    order = sorted(range(len(texts)), key=lambda i: min(len(texts[i]), 1500))
    for n in range(0, len(order), 32):
        group = order[n : n + 32]
        mat[group] = encode([texts[i] for i in group])
        if n % 1024 == 0:
            print(n, len(texts), flush=True)
    assert np.isfinite(mat).all()
    mat.astype("<f4").tofile("hot.bin")
