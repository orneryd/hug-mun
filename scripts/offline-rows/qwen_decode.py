"""Separate greedy continuation diagnostic with a fresh KV cache per cycle."""

import csv
import sys
from pathlib import Path
from time import perf_counter_ns

import mlx.core as mx
from decode import read_model
from mlx_lm.models.cache import make_prompt_cache


def run(folder, out):
    assert mx.metal.is_available()
    mx.set_default_device(mx.gpu)
    model, tok = read_model(folder)
    ids = tok.encode("The day after Monday is").ids
    with (out / "qwen-decode.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["cycle", "tokens", "microseconds"])
        for cycle in range(-1, 3):
            cache = make_prompt_cache(model)
            mx.eval(model(mx.array([ids[:-1]]), cache=cache))
            token = ids[-1]
            generated = []
            start = perf_counter_ns()
            for _ in range(32):
                token = model(mx.array([[token]]), cache=cache)[0, -1].argmax().item()
                generated.append(token)
            writer.writerow(
                [cycle, len(generated), (perf_counter_ns() - start) // 1000]
            )
            if cycle == -1:
                first = generated
                print(repr(tok.decode(first, skip_special_tokens=False)))
            assert generated == first


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
