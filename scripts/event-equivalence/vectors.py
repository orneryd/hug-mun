"""Encode the submitted text once, locally. Do not include judge decisions."""

import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import numpy as np
from identity_slots_dates import verify
from measure import sha
from reader import load


def encode(client, folder):
    pairs = load(folder / "text.json")
    texts = list(dict.fromkeys(t for p in pairs for t in p))
    result = {}
    valid = sorted((x for x in texts if x), key=len)
    for i in range(0, len(valid), 16):
        batch = valid[i : i + 16]
        raw = client.post(
            "/v1/embeddings",
            json={"input": batch, "model": "local", "encoding_format": "float"},
        )
        raw.raise_for_status()
        data = sorted(raw.json()["data"], key=lambda r: r["index"])
        assert [r["index"] for r in data] == list(range(len(batch)))
        for t, row in zip(batch, data, strict=True):
            v = np.array(row["embedding"], dtype=np.float64)
            assert v.shape == (1024,) and np.isfinite(v).all() and np.linalg.norm(v) > 0
            result[t] = v / np.linalg.norm(v)
        if i % 512 == 0:
            print(i, len(valid), flush=True)
    if folder.name == "lines":
        np.save(folder / "vectors.npy", np.array([result[t] for t in texts]))
        return
    scores = [
        round(float(result[x] @ result[y]), 6) if x and y else None for x, y in pairs
    ]
    (folder / "cosine.json").write_text(json.dumps(scores))


def run(model, notes, out, kinds):
    assert (
        sha(model) == "6d39681b26c61279ac1f82db35a04a05009e94c415b51c858ff571489a82fc06"
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with (out / ("-".join(kinds) + ".log")).open("w") as log:
        proc = subprocess.Popen(
            [
                "llama-server",
                "-m",
                str(model),
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--embedding",
                "--pooling",
                "cls",
                "--no-webui",
                "-c",
                "8192",
                "-b",
                "8192",
                "-ub",
                "8192",
                "-np",
                "1",
                "-t",
                "2",
            ],
            stdout=log,
            stderr=log,
        )
        try:
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", timeout=120, trust_env=False
            ) as client:
                for _ in range(300):
                    if proc.poll() is not None:
                        raise RuntimeError("model server exited")
                    try:
                        if client.get("/health").is_success:
                            break
                    except httpx.HTTPError:
                        pass
                    time.sleep(0.2)
                else:
                    raise RuntimeError("model unavailable")
                for kind in kinds:
                    verify(notes, out / kind, "inputs.csv", "event-equivalence/" + kind)
                    encode(client, out / kind)
        finally:
            proc.terminate()
            proc.wait(timeout=30)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), sys.argv[4:] or ["police", "history"])
