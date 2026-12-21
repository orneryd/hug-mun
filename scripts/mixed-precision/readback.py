"""Evaluate the final adapter in a new process, always with all vocabulary logits."""

import sys, json, time, random, statistics, urllib.request
from pathlib import Path
from trial import generate
from model import HERE, mx, open_model
from adapt import attach, examples


def fresh():
    r = random.Random(4701)
    names = "cedar ruby atlas linen flint olive basin prism iris amber fern oak violet alpine vapor spruce".split()
    states = "being painted|wrapped|in the lobby|shipped|on deck|set aside|inspected|in the shop|removed|in the post|on display|held|in a box|retired|replaced|in the queue".split(
        "|"
    )
    rows = []
    for i in range(32):
        k = r.sample(names, 2)
        answers = [
            f"{s} [{r.choice('WXYZ')}{n}]"
            for s, n in zip(r.sample(states, 2), r.sample(range(100, 1000), 2))
        ]
        j = i % 2
        task = [
            "For {}, provide only its status and bracketed source.",
            "Copy the condition and citation of {}. No label or other text.",
        ][i // 4 % 2].format(k[j])
        table = "\n".join(n + ": " + v for n, v in zip(k, answers))
        q = task + "\n" + table if i // 2 % 2 else table + "\n" + task
        rows.append((q, answers[j], answers[1 - j]))
    assert not set(a for _, a in examples()) & set(a for _, a, _ in rows)
    return rows


def test(root, arm):
    records = []

    def score(call):
        for q, target, other in fresh():
            start = time.perf_counter_ns()
            text, n = call(q)
            records.append([target, other, text, n, time.perf_counter_ns() - start])

    data = {}
    if arm == "shipped":
        sys.path.insert(0, str(HERE.parent / "assistant-transfer"))
        import qwen

        def call(q):
            prompt = (
                "<|im_start|>user\n"
                + q
                + " /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
            )
            req = urllib.request.Request(
                qwen.HOST + "/completion",
                json.dumps(
                    dict(
                        prompt=prompt,
                        temperature=0,
                        seed=11,
                        cache_prompt=False,
                        n_predict=32,
                        stop=["<|im_end|>"],
                    )
                ).encode(),
                {"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                reply = json.load(resp)
            return reply["content"], reply["tokens_predicted"]

        with qwen.server(sys.argv[3], root, "stock"):
            score(call)
    else:
        mx.set_cache_limit(256 << 20)
        m, t, _ = open_model(root / ("mixed" if arm == "adapted" else arm))
        if arm == "adapted":
            attach(m)
            saved = mx.load(str(root / "copy.safetensors"))
            assert len(saved) == 208
            m.load_weights(list(saved.items()), strict=False)
            m.eval()
            from mlx.utils import tree_flatten

            assert all(
                mx.array_equal(saved[k], v).item()
                for k, v in tree_flatten(m.trainable_parameters())
            )
        mx.clear_cache()
        mx.reset_peak_memory()
        data["active"] = mx.get_active_memory()
        score(lambda q: generate(m, t, q))
        data["peak"] = mx.get_peak_memory()
        if arm == "adapted":
            data["replay"] = [
                [a, generate(m, t, q)[0]]
                for q, a in json.loads((HERE / "copy.json").read_text())
            ]
    data["rows"] = records
    (root / ("new-" + arm + ".json")).write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    )


def summarize(path):
    for arm in ("base", "mixed", "adapted", "shipped"):
        data = json.loads((path / ("new-" + arm + ".json")).read_text())
        rows = data["rows"]
        assert len(rows) == 32 and [(r[0], r[1]) for r in rows] == [
            (a, b) for _, a, b in fresh()
        ]
        print(
            arm,
            "exact",
            sum(a == s.strip() for a, b, s, *_ in rows),
            "present",
            sum(a.lower() in s.lower() for a, b, s, *_ in rows),
            "other",
            sum(b.lower() in s.lower() for a, b, s, *_ in rows),
            "other only",
            sum(
                b.lower() in s.lower() and a.lower() not in s.lower()
                for a, b, s, *_ in rows
            ),
            "ms",
            round(statistics.median(r[-1] for r in rows) / 1e6, 2),
        )
        if "replay" in data:
            print("replay exact", sum(a == b.strip() for a, b in data["replay"]))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if sys.argv[2] == "report":
        summarize(root)
    else:
        test(root, sys.argv[2])
