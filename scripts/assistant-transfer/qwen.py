"""Local Qwen control. Select an operation only. No access to graph values."""

import json
import sys
import time
import subprocess
import urllib.request
import resource
from contextlib import contextmanager
from pathlib import Path
import numpy as np
from fit import curriculum, train

HOST = "http://127.0.0.1:43872"
DEF = """Choose exactly one action for the database question. A placeholder represents a name or a date. Return just the letter.
A current condition or whether something works now
B state at a specified date
C state before an event
D state after an event
E history of changes or progression over time
F evidence or quotation supporting a statement
G identify an alias
H count group members
I list group members
J find related entities
K show database schema
L read the complete record or stored properties of an item
M find similar records
N store new data
O add a relationship
P work with tasks
Q ask for clarification
R skip or cancel"""
LETTERS = "ABCDEFGHIJKLMNOPQR"
assert len(LETTERS) == len(train.OPS)


@contextmanager
def server(model, out, mode):
    args = [
        "llama-server",
        "-m",
        model,
        "--offline",
        "--host",
        "127.0.0.1",
        "--port",
        "43872",
        "-ngl",
        "99",
        "-c",
        "4096",
        "-np",
        "1",
        "-fa",
        "on",
        "--no-webui",
    ]
    if mode != "stock":
        args += ["--embedding", "--pooling", "last", "-b", "4096", "-ub", "4096"]
    with open(out / (mode + ".log"), "w") as f:
        proc = subprocess.Popen(args, stdout=f, stderr=f)
        try:
            for _ in range(200):
                if proc.poll() is not None:
                    raise RuntimeError("llama-server failed")
                try:
                    with urllib.request.urlopen(HOST + "/health", timeout=1) as r:
                        if r.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("server timeout")
            yield
        finally:
            proc.terminate()
            proc.wait(timeout=15)


def request(text, features):
    prompt = (
        "<|im_start|>system\n"
        + DEF
        + "<|im_end|>\n<|im_start|>user\n"
        + text
        + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )
    payload = (
        {"content": prompt, "embd_normalize": 2}
        if features
        else {
            "prompt": prompt,
            "temperature": 0,
            "seed": 11,
            "grammar": "root ::= [A-R]",
            "cache_prompt": False,
            "n_predict": 1,
        }
    )
    req = urllib.request.Request(
        HOST + ("/embedding" if features else "/completion"),
        json.dumps(payload).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        ans = json.load(r)
    if features:
        v = np.array(ans[0]["embedding"], dtype=np.float32).reshape(-1)
        assert v.shape == (1024,) and np.all(np.isfinite(v))
        return v
    assert len(ans["content"]) == 1 and ans["content"] in LETTERS
    return train.OPS[LETTERS.index(ans["content"])]


def fit(out):
    # MLX multinomial logistic head on unit-normalized frozen hidden states.
    import mlx.core as mx
    from mlx import nn, optimizers

    examples = curriculum()
    X = []
    for i, (q, _) in enumerate(examples):
        if i % 200 == 0:
            print(i, flush=True)
        X.append(request(q, True))
    x = mx.array(np.stack(X))
    mean = x.mean(axis=0)
    x = (x - mean) / mx.maximum(mx.linalg.norm(x - mean, axis=-1, keepdims=True), 1e-9)
    y = mx.array([train.OPS.index(op) for _, op in examples])
    params = {"weight": mx.zeros((1024, 18)), "bias": mx.zeros((18,))}

    def loss(p):
        return (
            nn.losses.cross_entropy(x @ p["weight"] + p["bias"], y, reduction="mean")
            + 1e-4 * mx.square(p["weight"]).sum()
        )

    step = mx.value_and_grad(loss)
    opt = optimizers.Adam(learning_rate=0.04)
    for _ in range(200):
        value, grad = step(params)
        params = opt.apply_gradients(grad, params)
        mx.eval(params, opt.state, value)
    mx.save_safetensors(str(out / "qwen-head.safetensors"), dict(**params, mean=mean))


def predict(out, mode):
    features = mode == "adapter"
    if features:
        import mlx.core as mx

        m = mx.load(str(out / "qwen-head.safetensors"))

    def choose(t):
        v = request(t, features)
        if not features:
            return v
        h = mx.array(v) - m["mean"]
        h = h / mx.maximum(mx.linalg.norm(h), 1e-9)
        return train.OPS[(h @ m["weight"] + m["bias"]).argmax().item()]

    for _ in range(4):
        choose("Look up the entry for [term]")
    result = {}
    for t in json.loads((out / "inputs.json").read_text()):
        start = time.perf_counter_ns()
        op = choose(t)
        result[t] = [op, time.perf_counter_ns() - start]
    (out / (mode + ".json")).write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    model, folder, mode = sys.argv[1:]
    root = Path(folder)
    with server(model, root, mode):
        if mode == "fit":
            fit(root)
        else:
            predict(root, mode)
    print("peak server bytes", resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
