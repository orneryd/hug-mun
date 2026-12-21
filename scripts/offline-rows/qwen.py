"""Match the native choice vocabulary and scores on the same short inputs."""

import json
import sys
from pathlib import Path

import mlx.core as mx
import numpy as np
from decode import chat, read_model


def run(folder, root):
    model, tok = read_model(folder)
    rows = json.loads((root / "jobs.json").read_text())
    for name in ["qwen", "chat"]:
        out = root / name
        out.mkdir()
        items = []
        for row in rows:
            prompt = row["prompt"]
            if name == "chat":
                prompt = chat(
                    "Pick the best matching option. Reply only with its letter or X for none.\n"
                    + prompt
                )
            ids = tok.encode(prompt).ids
            candidates = []
            for c in "ABCDEX":
                nxt = tok.encode(prompt + (" " if name == "qwen" else "") + c).ids
                assert nxt[:-1] == ids
                candidates.append(nxt[-1])
            items.append((ids, candidates, row))
        items.sort(key=lambda x: len(x[0]))
        result = []
        for start in range(0, len(items), 8):
            batch = items[start : start + 8]
            width = len(batch[-1][0])
            inp = mx.array([x + [151643] * (width - len(x)) for x, _, _ in batch])
            h = model.model(inp)[
                mx.arange(len(batch)), mx.array([len(x) - 1 for x, _, _ in batch])
            ]
            for z, (_, labels, r) in zip(h, batch, strict=True):
                w = np.array(r["scores"])[:, 2]
                n = len(w)
                bias = 2 * (w - w.min()) / (np.ptp(w) or 1)
                head = model.model.embed_tokens.weight[
                    mx.array(labels[:n] + labels[-1:])
                ]
                logits = np.asarray(head.astype(mx.float32) @ z.astype(mx.float32))
                selected = int(np.argmax(logits + np.append(bias, 0)))
                result.append(
                    {
                        "Key": r["key"],
                        "Logits": logits.tolist(),
                        "Picked": selected if selected < n else -1,
                    }
                )
        assert len(result) == 363
        (out / "answers.json").write_text(json.dumps(result))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
