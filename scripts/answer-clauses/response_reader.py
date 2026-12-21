"""Loopback only. One request at a time, preserve all completions, no gold input."""

import json
import sys
from pathlib import Path

from identity_slots_dates import verify
from local_reader import digest, local
from measure import save, sha
from reader import load


def run(notes, out, model):
    verify(notes, out, "seal.csv", "answer-clauses")
    prompts = load(out / "prompts.json")
    path = out / "generation.jsonl"
    history = path.read_text().splitlines() if path.exists() else []
    with local(model, out) as api:
        for j, (uid, item) in enumerate(prompts.items()):
            prompt = item["prompt"]
            if j < len(history):
                earlier = json.loads(history[j])
                assert earlier["uid"] == uid and earlier["prompt"] == digest(prompt)
                continue
            params = {
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0,
                "seed": 20261220,
                "max_tokens": 96,
                "chat_template_kwargs": {"enable_thinking": False},
            }
            ans = api.post("/v1/chat/completions", json=params)
            ans.raise_for_status()
            result = ans.json()
            choice = result["choices"][0]
            reason = choice["finish_reason"]
            assert (
                reason in ("length", "stop") and result["usage"]["total_tokens"] <= 4096
            )
            row = {
                "uid": uid,
                "prompt": digest(prompt),
                "text": choice["message"]["content"],
                "stop": reason,
                "tokens": result["usage"]["prompt_tokens"],
            }
            with path.open("a") as f:
                print(json.dumps(row, separators=(",", ":")), file=f)
            if j % 20 == 0:
                print(j, flush=True)
    assert len(path.read_text().splitlines()) == len(prompts)
    save(out / "reader-seal.csv", [{"file": path.name, "sha256": sha(path)}])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
