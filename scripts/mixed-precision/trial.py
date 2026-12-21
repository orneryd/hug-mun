"""One model per process. Use only generated, non-sensitive fixture questions."""

import os, sys, json, subprocess, resource, time
from pathlib import Path
from model import HERE, OPS, open_model, samples, mx
from train import classify
from mlx_lm.models.cache import make_prompt_cache

prev = HERE.parent / "statement-generation"


def generate(model, tok, question):
    # Standard single-turn Gemma 3 format. No grammar or post-generation repair.
    ids = [2] + tok.encode(
        "<start_of_turn>user\n"
        + question.strip()
        + "<end_of_turn>\n<start_of_turn>model\n"
    )
    cache = make_prompt_cache(model)
    tokens = []
    for _ in range(32):
        h = model.model(mx.array([ids]), cache=cache)[:, -1, :]
        token = model.model.embed_tokens.as_linear(h).argmax().item()
        if token in (1, 106):
            break
        tokens.append(token)
        ids = [token]
    return tok.decode(tokens), len(tokens)


def execute(root, arm, choose, panel, *, check_preflight=None):
    native = arm in ("2", "8")
    folder = root / arm if native else root / "pipe"
    env = dict(os.environ, NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED="true")
    memos = {}
    records = []
    calls = 0
    # Selection is repeatable within one question. Never cache data or authorization.
    with (
        (root / (arm + ".log")).open("w") as log,
        subprocess.Popen(
            ["/usr/bin/time", "-l", root / "driver", arm, folder, panel],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            env=env,
            text=True,
            bufsize=1,
        ) as proc,
    ):
        try:
            for line in proc.stdout:
                if line.startswith("ROUTE "):
                    assert not native
                    text = json.loads(line[6:])
                    if text not in memos:
                        memos[text] = choose(text)
                    calls += 1
                    print(memos[text], file=proc.stdin, flush=True)
                elif line.startswith("OBS "):
                    r = json.loads(line[4:])
                    if not native:
                        if calls == 0 and check_preflight is not None:
                            assert not memos
                            check_preflight(r)
                        else:
                            assert calls and memos
                        r.update(route_calls=calls, selections=memos)
                    records.append(r)
                    memos = {}
                    calls = 0
                else:
                    log.write(line)
        finally:
            proc.stdin.close()
        assert proc.wait() == 0, (arm, len(records))
    return records


def run(root, routers, arm):
    mx.set_cache_limit(256 << 20)
    data = {"arm": arm}
    native = arm in ("2", "8")
    if native:
        raw = json.loads((routers / f"router-{arm}.json").read_text())

        def choose(q):
            return classify(raw, q)
    else:
        model, tok, choose = open_model(root / arm)
        mx.clear_cache()
        data["active_bytes"] = mx.get_active_memory()
        mx.reset_peak_memory()
    choose("Can I check [term]?")
    train = {q.lower().rstrip("?.!") for q, _ in samples()}
    intents = json.loads((HERE / "intents.json").read_text())
    assert set(intents) == set(OPS)
    data["ops"] = []
    for op, items in intents.items():
        assert len(items) == 2
        for text in items:
            assert text.lower().rstrip("?.!") not in train, text
            start = time.perf_counter_ns()
            pred = choose(text)
            data["ops"].append([op, pred, time.perf_counter_ns() - start])
    if not native:
        data["route_peak"] = mx.get_peak_memory()
        mx.reset_peak_memory()
        copies = []
        for q, expected in json.loads((HERE / "copy.json").read_text()):
            start = time.perf_counter_ns()
            answer, n = generate(model, tok, q)
            copies.append([expected, answer, n, time.perf_counter_ns() - start])
        data.update(copy=copies, copy_peak=mx.get_peak_memory())
    data["graph"] = execute(root, arm, choose, prev / "panel.jsonl")
    assert len(data["graph"]) == 48
    data["maxrss"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    (root / (arm + ".json")).write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
