"""Prepare one conversation at a time. Only question text crosses the generation boundary."""

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq
import snowballstemmer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "update-choice"))
from run import SPLITS, STOP
from ten import shards, unpack

HASHES = {
    "100K": "c0519be25907005ba873c927c50877471d550873039d96c041554d0075a78ace",
    **SPLITS,
}
STEM = snowballstemmer.stemmer("english")


def terms(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return " ".join(STEM.stemWords([w for w in words if len(w) > 1 and w not in STOP]))


def files(small, normal, large):
    for name, digest in HASHES.items():
        p = small if name == "100K" else normal / name / "data.parquet"
        if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            raise ValueError(name)
        yield name, p
    for path in shards(large):
        yield "10M", path


def documents(turns):
    docs = {}
    for i, t in enumerate(turns):
        if t["role"] != "user":
            continue
        text = t["content"].strip()
        reply = (
            turns[i + 1]["content"].strip()
            if i + 1 < len(turns) and turns[i + 1]["role"] == "assistant"
            else ""
        )
        docs[f"u{i + 1}"] = (i + 1, str(t.get("time_anchor") or ""), text, reply)
    return docs


def rank(docs, questions, exe):
    data = {
        "Items": [
            {
                "ID": k,
                "Scope": "Conversation",
                "Text": "user",
                "Stem": terms(s[:2200] + " " + a[:240]) or "empty",
            }
            for k, (_, _, s, a) in docs.items()
        ],
        "Queries": [
            {"Scope": "Conversation", "Stem": terms(q) or "empty", "Depth": 24}
            for q in questions
        ],
    }
    with TemporaryDirectory() as d:
        p = subprocess.run(
            [str(exe.resolve())],
            cwd=d,
            input=json.dumps(data),
            text=True,
            capture_output=True,
            check=False,
            env={**os.environ, "GOMAXPROCS": "2"},
        )
        if p.returncode:
            raise RuntimeError(p.stderr[-600:])
        return [
            r["porter-keyword-24"]
            for r in json.loads((Path(d) / "rankings.json").read_text())
        ]


def pack(docs, ids):
    taken = []
    remaining = 16000
    for k in ids:
        i, date, s, a = docs[k]
        line = f"[Turn {i} {date}] User: {s[:800]}" + (
            f"\nAssistant: {a[:270]}" if a else ""
        )
        if remaining < 100:
            break
        line = line[: remaining - 1]
        taken.append((i, line))
        remaining -= len(line) + 1
    return "\n".join(line for _, line in sorted(taken))


def run(small, normal, large, exe, root):
    for name, p in files(small, normal, large):
        for b in pq.ParquetFile(p).iter_batches(
            batch_size=1, columns=["conversation_id", "chat", "probing_questions"]
        ):
            row = b.to_pylist()[0]
            key = f"{name}-{int(row['conversation_id']):02}"
            loc = root / key
            loc.mkdir(exist_ok=True)
            if (loc / "ready").exists():
                continue
            tasks = ast.literal_eval(row["probing_questions"])
            assert len(tasks) == 10 and all(len(items) == 2 for items in tasks.values())
            qs = [q["question"] for items in tasks.values() for q in items]
            turns = list(unpack(row["chat"]))
            docs = documents(turns)
            assert docs
            (loc / "rubrics.json").write_text(json.dumps(tasks))
            results = rank(docs, qs, exe)
            assert len(results) == 20
            cases = [
                {"question": q, "evidence": pack(docs, ids), "ranks": ids}
                for q, ids in zip(qs, results)
            ]
            (loc / "blind.json").write_text(json.dumps(cases))
            (loc / "ready").write_text(str(len(docs)))
            print(key, len(docs), sum(len(c["evidence"]) for c in cases), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
