"""Original neural text, forced binding comparisons and an independent Heimdall run."""

from study import HERE, option, model, mx, Path, json, sys, time
from fusion import open_arm
from trial import execute, make_prompt_cache
from train import classify
import numpy as np


def prompt(t, q):
    return [2] + t.encode(
        "<start_of_turn>user\n" + q + "<end_of_turn>\n<start_of_turn>model\n"
    )


def generate(m, t, q, step_hook=None, forced=None):
    ids = prompt(t, q)
    cache = make_prompt_cache(m)
    tokens = []
    start = time.perf_counter_ns()
    for i in range(32 if forced is None else len(forced)):
        h = m.model(mx.array([ids]), cache=cache)[:, -1, :]
        token = m.model.embed_tokens.as_linear(h).argmax().item()
        tokens.append(token)
        if not i:
            first = time.perf_counter_ns()
        if step_hook:
            step_hook(i, token)
        if forced is None and token in (1, 106):
            break
        ids = [token if forced is None else forced[i]]
    end = time.perf_counter_ns()
    visible = tokens[:-1] if tokens[-1] in (1, 106) else tokens
    return dict(
        text=t.decode(visible), tokens=tokens, prefill=first - start, decode=end - first
    )


def bindings(net, t):
    labels = mx.array([t.encode(x)[0] for x in "AB"])
    assert all(len(t.encode(x)) == 1 for x in "AB")
    for case in json.loads((HERE / "binding.json").read_text()):
        lines = case["lines"]
        name, target = lines[0].split(": ")
        other = lines[1].split(": ")[1]
        v, c = target.split(" [")
        dv, dc = other.split(" [")
        assert v != dv and c != dc
        group = []
        for flip in range(2):
            records = lines[:: 1 - 2 * flip]
            copy = generate(net, t, "\n".join([*records, case["copy"]]))
            scores = []
            for wrong in [v + " [" + dc, dv + " [" + c]:
                for pos in [0, 1]:
                    q, _ = option(records, name, target, wrong, pos)
                    h = net.model(mx.array([prompt(t, q)]))[:, -1, :]
                    scores.append(
                        net.model.embed_tokens.as_linear(h)[0, labels].tolist()
                    )
            group.append(dict(copy=copy, scores=scores))
        yield group


def run(root, routers, arm, replay=False):
    mx.set_cache_limit(256 << 20)
    native = arm in ("2", "8")
    result = {"arm": arm}
    if native:
        router = json.loads((routers / f"router-{arm}.json").read_text())

        def choose(q):
            return classify(router, q)
    else:
        m, t = open_arm(root, arm)
        w = mx.array(np.load(root / ("hard" if arm == "kernel" else arm) / "head.npy"))

        def choose(q):
            ids = [2] + t.encode(q)
            x = model.features(m, mx.array([ids]), mx.array([len(ids)]))
            return model.OPS[(x @ w).argmax().item()]

        choose("Describe the record.")
        mx.clear_cache()
        result["active"] = mx.get_active_memory()
        mx.reset_peak_memory()
    questions = json.loads((HERE / "operations.json").read_text())
    assert set(questions) == set(model.OPS)
    ops = [(q, op) for op, qs in questions.items() for q in qs]
    known = {q.lower().rstrip("?.!") for q, _ in model.samples()}
    assert len(set(q for q, _ in ops)) == 36 and not known.intersection(
        q.lower().rstrip("?.!") for q, _ in ops
    )
    result["ops"] = [[op, choose(q)] for q, op in ops]
    times = []

    def timed(text):
        start = time.perf_counter_ns()
        op = choose(text)
        times.append(time.perf_counter_ns() - start)
        return op

    result["graph"] = execute(root, arm, timed, HERE / "questions.jsonl")
    pos = 0
    for row in result["graph"]:
        n = len(row.get("selections", {}))
        row["inference"] = sum(times[pos : pos + n])
        pos += n
        assert row["reads"] == sum(row["db_counts"])
    assert pos == len(times) and len(result["graph"]) == 48
    if replay:
        first = json.loads((root / f"result-{arm}.json").read_text())
        assert result["ops"] == first["ops"]
        for x, y in zip(first["graph"], result["graph"], strict=True):
            assert all(
                x.get(k) == y.get(k)
                for k in (
                    "id",
                    "live",
                    "text",
                    "data",
                    "steps",
                    "writes",
                    "selections",
                    "reads",
                )
            ), x["id"]
        (root / f"replay-{arm}.json").write_text(
            json.dumps(
                [
                    [r["id"], r["live"], r["ns"], sum(r["db_ns"]), r["inference"]]
                    for r in result["graph"]
                ]
            )
            + "\n"
        )
        return
    if not native:
        generate(m, t, "Test.")
        result["cases"] = list(bindings(m, t))
        result["peak"] = mx.get_peak_memory()
    (root / f"result-{arm}.json").write_text(
        json.dumps(result, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], "--replay" in sys.argv)
