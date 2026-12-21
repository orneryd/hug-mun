"""Fixed work, fresh KV cache per sample, one authorized read action per check."""

import json, os, subprocess, sys
from pathlib import Path
from time import perf_counter_ns as now
from pairs import load, mx
from mlx_lm.models.cache import make_prompt_cache


def run(root, natural=False):
    mx.set_cache_limit(256 << 20)
    m, t = load(root / "restored")
    with (
        (root / "checks.log").open("w") as log,
        subprocess.Popen(
            [root / "driver", "2", root / "2", "probe"],
            env=dict(os.environ, NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED="true"),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            text=True,
            bufsize=1,
        ) as proc,
    ):
        try:
            next(line for line in proc.stdout if line.startswith("READY"))

            def read():
                print("read", file=proc.stdin, flush=True)
                return json.loads(
                    next(l for l in proc.stdout if l.startswith("CHECK "))[6:]
                )

            initial = read()
            prompt = [2] + t.encode(
                "<start_of_turn>user\ncopper lift: "
                + initial["value"]
                + " ["
                + initial["source"]
                + "]\nWhat is the current status of copper lift? Include the source.<end_of_turn>\n<start_of_turn>model\n"
            )

            def trial(period, split=False):
                cache = make_prompt_cache(m)
                checks = []
                stages = []
                tokens = []
                start = now()
                h = m.model(mx.array([prompt]), cache=cache)[:, -1, :]
                token = m.model.embed_tokens.as_linear(h).argmax().item()
                tokens.append(token)
                decode = now()
                for i in range(1, steps + 1):
                    if split:
                        a = now()
                    h = m.model(mx.array([[token]]), cache=cache)[:, -1, :]
                    if split:
                        mx.eval(h)
                        b = now()
                    token = m.model.embed_tokens.as_linear(h).argmax().item()
                    if split:
                        stages.append([b - a, now() - b])
                    tokens.append(token)
                    if period and i % period == 0:
                        s = now()
                        obs = read()
                        if any(obs[k] != initial[k] for k in ("source", "value")):
                            raise ValueError("changed observation, discard this trace")
                        checks.append([now() - s, obs["action"], obs["db"]])
                return dict(
                    period=period,
                    prefill=decode - start,
                    ns=now() - decode,
                    checks=checks,
                    stages=stages,
                    tokens=tokens,
                )

            steps = 16
            filename = "timing.json"
            if natural:
                trace = json.loads((root / filename).read_text())
                assert prompt == trace["prompt"]
                seq = trace["rows"][0]["tokens"]
                steps = next(i for i, k in enumerate(seq) if k in (106, 1))
                assert (
                    t.decode(seq[:steps])
                    == initial["value"] + " [" + initial["source"] + "]"
                )
                assert steps == 8
                filename = "natural.json"
            order = [0, steps, 4, 1]
            warm = trial(1)
            if natural:
                assert warm["tokens"] == seq[: steps + 1]
            trial(0, True)
            rows = []
            for i in range(8):
                series = order[i % 4 :] + order[: i % 4]
                for p in series if i < 4 else series[::-1]:
                    rows.append(trial(p))
            stages = [trial(0, True) for _ in range(6)]
            assert all(
                r["tokens"] == warm["tokens"]
                and len(r["checks"]) == (steps // r["period"] if r["period"] else 0)
                for r in rows + stages
            )
            (root / filename).write_text(
                json.dumps(dict(prompt=prompt, rows=rows, split=stages)) + "\n"
            )
        finally:
            if proc.poll() is None:
                print("exit", file=proc.stdin, flush=True)
                proc.wait(timeout=10)
            assert proc.returncode == 0


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), "--natural" in sys.argv[2:])
