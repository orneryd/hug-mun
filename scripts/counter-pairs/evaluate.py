"""Only the question is sent to the live action. The old selector protocol remains unchanged."""

import sys, json, time
from pathlib import Path
from pairs import HERE, model, mx, load
from model import np, OPS
from trial import generate, execute
from train import classify


def evaluate(root, routers, arm):
    native = arm in ("2", "8")
    result = dict(arm=arm)
    mx.set_cache_limit(256 << 20)
    if native:
        router = json.loads((routers / f"router-{arm}.json").read_text())
        choose = lambda text: classify(router, text)
    else:
        net, t = load(root / arm)
        w = mx.array(np.load(root / arm / "head.npy"))

        def choose(text):
            ids = [2] + t.encode(text)
            h = model.features(net, mx.array([ids]), mx.array([len(ids)]))
            return OPS[(h @ w).argmax().item()]

        mx.clear_cache()
        result["active"] = mx.get_active_memory()
        mx.reset_peak_memory()
    choose("Check this.")
    known = {q.lower().rstrip("?.!") for q, _ in model.samples()}
    result["ops"] = []
    for op, examples in json.loads((HERE / "operations.json").read_text()).items():
        assert len(examples) == 2 and op in OPS
        for q in examples:
            assert q.lower().rstrip("?.!") not in known
            result["ops"].append([op, choose(q)])
    calls = []

    def timed(text):
        start = time.perf_counter_ns()
        answer = choose(text)
        calls.append(time.perf_counter_ns() - start)
        return answer

    graph = execute(root, arm, timed, HERE / "questions.jsonl")
    pos = 0
    for row in graph:
        count = len(row.get("selections", {}))
        row["inference"] = sum(calls[pos : pos + count])
        pos += count
        assert row["reads"] == sum(row["db_counts"])
    assert pos == len(calls) and len(graph) == 48
    result["graph"] = graph
    if not native:
        ids = [t.encode(x) for x in "AB"]
        assert list(map(len, ids)) == [1, 1]
        labels = mx.array([x[0] for x in ids])
        result["cases"] = []
        for item in json.loads((HERE / "binding.json").read_text()):
            answers = []
            for flip in (False, True):
                lines = item["lines"][::-1] if flip else item["lines"]
                ask = item["which"]
                q = f"Pick the matching record. Reply A or B only.\nA. {lines[0]}\nB. {lines[1]}\n{ask}"
                tokens = [2] + t.encode(
                    "<start_of_turn>user\n"
                    + q
                    + "<end_of_turn>\n<start_of_turn>model\n"
                )
                h = net.model(mx.array([tokens]))[:, -1, :]
                scores = net.model.embed_tokens.as_linear(h)[0, labels].tolist()
                text, n = generate(net, t, "\n".join(lines) + "\n" + item["copy"])
                answers.append([scores, text, n])
            result["cases"].append(answers)
        result["peak"] = mx.get_peak_memory()
    (root / f"result-{arm}.json").write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
