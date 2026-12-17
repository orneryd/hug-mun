"""Run stock Hug-Mun recall, preserve all three ranked lists and pack only hybrid hits."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from embed_m3 import check, fingerprint, inputs, texts
from prepare import pack, terms


def rank(folder, docs, qs, strings, vectors, exe):
    with TemporaryDirectory() as temp:
        d = Path(temp)
        with (d / "corpus").open("w+") as f:
            f.write('{"Items":[')
            for i, k in enumerate(docs):
                if i:
                    f.write(",")
                json.dump(
                    {
                        "ID": k,
                        "Scope": "Conversation",
                        "Text": "user",
                        "Stem": terms(strings[i]) or "empty",
                        "Vec": vectors[i].tolist(),
                    },
                    f,
                )
            f.write('],"Queries":')
            json.dump(
                [
                    {
                        "Scope": "Conversation",
                        "Stem": terms(q) or "empty",
                        "Depth": 24,
                        "Vec": v.tolist(),
                    }
                    for q, v in zip(qs, vectors[len(docs) :], strict=True)
                ],
                f,
            )
            f.write("}")
            f.seek(0)
            with (folder / "db.log").open("wb") as log:
                subprocess.run(
                    [str(exe.resolve())],
                    cwd=d,
                    stdin=f,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                    env={**os.environ, "GOMAXPROCS": "2"},
                )
        for name in ("rankings.json", "recall.cpu"):
            shutil.copyfile(d / name, folder / name)
    return json.loads((folder / "rankings.json").read_text())


def pack_cases(docs, qs, results):
    cases = []
    for q, row in zip(qs, results, strict=True):
        for mode in ("porter-keyword-24", "vector-24", "porter-hybrid-24"):
            ids = row[mode]
            assert len(ids) == len(set(ids)) <= 24 and set(ids) <= docs.keys()
            if mode != "porter-keyword-24":
                assert ids
        hits = row["porter-hybrid-24"]
        cases.append({"question": q, "evidence": pack(docs, hits), "ranks": hits})
    return cases


def main(base, root, exe):
    for key, docs, qs in inputs(base):
        folder = root / "data" / key
        folder.mkdir(exist_ok=True)
        if (folder / "ready").exists():
            continue
        dest = root / "cache" / (key + ".npz")
        while not dest.exists():
            if (root / "encode.status").exists():
                raise RuntimeError(key)
            time.sleep(2)
        strings = texts(docs, qs)
        with np.load(dest) as saved:
            assert saved["digest"].item() == fingerprint(docs, strings)
            a = saved["a"]
            check(a, len(strings))
        start = time.monotonic()
        results = rank(folder, docs, qs, strings, a, exe)
        cases = pack_cases(docs, qs, results)
        assert len(cases) == 20
        guide = json.loads((base / "data" / key / "blind.json").read_text())
        assert [c["question"] for c in guide] == qs
        changed = sum(
            c["evidence"] != g["evidence"] for c, g in zip(cases, guide, strict=True)
        )
        (folder / "blind.json").write_text(json.dumps(cases))
        shutil.copyfile(base / "data" / key / "rubrics.json", folder / "rubrics.json")
        (folder / "ready").write_text(str(len(docs)))
        print(
            key,
            len(docs),
            changed,
            round(time.monotonic() - start, 2),
            hashlib.sha256(dest.read_bytes()).hexdigest(),
            flush=True,
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
