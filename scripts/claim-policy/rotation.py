"""Exploratory position sensitivity after observing stock letter bias."""

from trial import readback, qwen, urllib, Path, sys, json, panel


def run(root, gguf):
    samples = panel()
    data = readback(root, samples)
    labels = [
        "answer from a valid assertion or chain",
        "clarify incomplete, unverified or missing support",
        "clarify conflicting exclusive values or a denied fact or path",
        "repair a cycle or invalid interval",
    ]
    with qwen.server(str(gguf), root, "stock"), (root / "rotate.jsonl").open("w") as f:
        for i, case in enumerate(samples):
            for rev in range(2):
                records = data[i][::-1] if rev else data[i]
                content = (
                    case["question"]
                    + "\n"
                    + json.dumps(case["request"])
                    + "\n"
                    + json.dumps(records)
                )
                for offset in range(4):
                    menu = "\n".join(
                        f"{letter}. {labels[(j + offset) % 4]}"
                        for j, letter in enumerate("ABCD")
                    )
                    prompt = (
                        "<|im_start|>system\nClassify this database request. Use only the reports shown. Incomplete scope takes priority over everything. Otherwise check impossible timelines, then conflicts, then missing evidence. Validity is since <= at < until. A replacement corrects the earlier report. An intention is unconfirmed. Under many, distinct values can coexist. A strict order is transitive.<|im_end|>\n<|im_start|>user\n"
                        + content
                        + "\nWhich step is appropriate?\n"
                        + menu
                        + "\nReply with one letter.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
                    )
                    body = dict(
                        prompt=prompt,
                        temperature=0,
                        seed=11,
                        grammar="root ::= [A-D]",
                        cache_prompt=False,
                        n_predict=1,
                    )
                    req = urllib.request.Request(
                        qwen.HOST + "/completion",
                        json.dumps(body).encode(),
                        {"Content-Type": "application/json"},
                    )
                    with urllib.request.urlopen(req, timeout=60) as r:
                        out = json.load(r)
                    assert not out.get("truncated") and out["content"] in list("ABCD")
                    print(
                        json.dumps([i, rev, offset, out["content"]]), file=f, flush=True
                    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
