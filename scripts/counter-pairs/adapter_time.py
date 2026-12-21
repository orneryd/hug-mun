"""Cost of applying LoRA at inference. Removing it changes outputs, so force the same inputs."""

import json, statistics, sys
from pathlib import Path
from time import perf_counter_ns as now
from pairs import mx, load, PROJ
from mlx_lm.models.cache import make_prompt_cache


def probe(root):
    mx.set_cache_limit(256 << 20)
    model, _ = load(root / "restored")
    trace = json.loads((root / "timing.json").read_text())
    reference = trace["rows"][0]["tokens"]
    assert len(reference) == 17
    wrappers = [
        (l.self_attn, k, getattr(l.self_attn, k)) for l in model.layers for k in PROJ
    ]

    def run(on):
        for b, k, w in wrappers:
            setattr(b, k, w if on else w.linear)
        cache = make_prompt_cache(model)

        def step(ids):
            h = model.model(mx.array([ids]), cache=cache)[:, -1, :]
            return model.model.embed_tokens.as_linear(h).argmax().item()

        out = [step(trace["prompt"])]
        start = now()
        out.extend(step([x]) for x in reference[:-1])
        elapsed = now() - start
        if on:
            assert out == reference
        return dict(on=on, ns=elapsed, tokens=out)

    run(True)
    run(False)
    rows = [run(bool(i ^ j % 2)) for j in range(8) for i in (0, 1)]
    (root / "adapter-time.json").write_text(json.dumps(rows) + "\n")
    for on in [True, False]:
        d = [r["ns"] / 1e6 / 16 for r in rows if r["on"] == on]
        print("adapter", on, statistics.median(d), min(d), max(d))


if __name__ == "__main__":
    probe(Path(sys.argv[1]))
