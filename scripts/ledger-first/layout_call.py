"""Local inference with prompt hashes and restartable per-request files."""

import json
import sys
from pathlib import Path

import httpx

from clauses import csv_rows
from layout_reader import STUDY
from measure import save, sha
from reader import digest, load

READER = "Qwen_Qwen3.5-9B-Q4_K_M.gguf"
JUDGE = "gemma-ledger.gguf"
BUILD = "b11669-620d2225c"


def server(c, filename):
    props = c.get("/props").raise_for_status().json()
    assert Path(props["model_path"]).name == filename and props["build_info"] == BUILD
    slots = c.get("/slots").raise_for_status().json()
    assert slots and all(not v["is_processing"] for v in slots)
    return props["model_alias"]


def invoke(c, alias, folder, h, request):
    assert digest(request) == h
    dst = folder / (h + ".json")
    if not dst.exists():
        reply = (
            c.post("/v1/chat/completions", json={**request, "model": alias})
            .raise_for_status()
            .json()
        )
        choice = reply["choices"][0]
        record = {
            "request": h,
            "text": choice["message"]["content"],
            "finish": choice["finish_reason"],
            "input": reply["usage"]["prompt_tokens"],
            "output": reply["usage"]["completion_tokens"],
        }
        assert record["finish"] in ("stop", "length")
        tmp = dst.with_suffix(".tmp")
        tmp.write_text(json.dumps(record, ensure_ascii=False))
        tmp.replace(dst)
    result = load(dst)
    assert result["request"] == h
    return result


def selected(notes, out):
    assert sha(notes / STUDY / "inputs.csv") == sha(out / "inputs.csv")
    return [r for r in csv_rows(out / "inputs.csv") if r["phase"] != "later"]


def generate(notes, out):
    folder = out / "answers"
    folder.mkdir(exist_ok=True)
    rows = selected(notes, out)
    with httpx.Client(
        base_url="http://127.0.0.1:19236", trust_env=False, timeout=300
    ) as c:
        model = server(c, READER)
        for i, r in enumerate(rows, 1):
            h = r["request"]
            a = invoke(c, model, folder, h, load(out / "requests" / (h + ".json")))
            print(
                i,
                len(rows),
                r["name"],
                r["arm"],
                a["input"],
                a["output"],
                a["finish"],
                flush=True,
            )
    lock(out, rows)


def lock(out, rows):
    result = []
    for r in rows:
        h = r["request"]
        assert digest(load(out / "requests" / (h + ".json"))) == h
        f = out / "answers" / (h + ".json")
        a = load(f)
        assert a["request"] == h
        result.append(
            {**r, "sha256": sha(f), **{k: a[k] for k in ("finish", "input", "output")}}
        )
    save(out / "answers.csv", result)


if __name__ == "__main__":
    generate(*map(Path, sys.argv[1:]))
