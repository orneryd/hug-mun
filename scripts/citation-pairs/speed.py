"""Interleave the same teacher-forced token traces and synchronous read checks."""

import os, subprocess, statistics, json, sys
from pathlib import Path
from time import perf_counter_ns as now


def summary(root):
    rows = json.loads((root / "speed.json").read_text())
    assert len(rows) == 108
    for period in [0, 4, 1]:
        for arm in ["hard", "kernel", "packed"]:
            r = [x for x in rows if x["period"] == period and x["arm"] == arm]
            assert len(r) == 12 and all(
                len(x["checks"]) == (16 // period if period else 0) for x in r
            )
            d = [x["decode"] / 1e6 for x in r]
            print(
                period,
                arm,
                "steps/s",
                round(16e3 / statistics.median(d), 2),
                "range",
                round(16e3 / max(d), 1),
                round(16e3 / min(d), 1),
                "median prefill ms",
                round(statistics.median(x["prefill"] for x in r) / 1e6, 2),
                "diff predictions/204",
                sum(x["diff"] for x in r),
            )
    print(
        "check median ms round trip,action,db",
        *[
            round(statistics.median(x) / 1e6, 3)
            for x in zip(*(c for r in rows for c in r["checks"]))
        ],
    )


def bench(root):
    from run import generate, open_arm, mx

    mx.set_cache_limit(256 << 20)
    arms = ["hard", "kernel", "packed"]
    models = {a: open_arm(root, a) for a in arms}
    with (
        (root / "speed.log").open("w") as log,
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
            q = (
                "pearl crane: "
                + initial["value"]
                + " ["
                + initial["source"]
                + "]\nWhat is the current status of pearl crane? Include the source."
            )

            def sample(arm, period, forced):
                checks = []

                def monitor(i, token):
                    if i and period and i % period == 0:
                        begin = now()
                        x = read()
                        assert (x["value"], x["source"]) == (
                            initial["value"],
                            initial["source"],
                        )
                        checks.append((now() - begin, x["action"], sum(x["db"])))

                d = generate(*models[arm], q, monitor, forced)
                d.update(
                    arm=arm,
                    period=period,
                    checks=checks,
                    diff=sum(i != j for i, j in zip(d["tokens"], forced, strict=True)),
                )
                return d

            # Build a greedy 17-token baseline, deliberately continuing through stops.
            from run import make_prompt_cache, prompt

            m, t = models["hard"]
            ids = prompt(t, q)
            cache = make_prompt_cache(m)
            trace = []
            for _ in range(17):
                h = m.model(mx.array([ids]), cache=cache)[:, -1, :]
                token = m.model.embed_tokens.as_linear(h).argmax().item()
                trace.append(token)
                ids = [token]
            for a in arms:
                sample(a, 1, trace)
            rows = []
            import itertools

            schedules = list(itertools.permutations(arms))
            for block in range(12):
                for period in list(itertools.permutations([0, 4, 1]))[block % 6]:
                    for a in schedules[(block + period) % 6]:
                        rows.append(sample(a, period, trace))
            assert all(x["diff"] == 0 for x in rows if x["arm"] == "hard")
            (root / "speed.json").write_text(
                json.dumps(rows, separators=(",", ":")) + "\n"
            )
        finally:
            if proc.poll() is None:
                print("exit", file=proc.stdin, flush=True)
                proc.wait(timeout=10)
            assert proc.returncode == 0


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if "--run" in sys.argv:
        bench(root)
    summary(root)
