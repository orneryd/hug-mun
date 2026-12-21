"""Test action selection from reports versus an explicit decision, no answer generation."""

from size import mx, open_arm, run, sys, json, Path


def trial(root):
    mx.set_cache_limit(256 << 20)
    m, t = open_arm(root, "ffn")
    items = json.loads((root / "contract.json").read_text())
    actions = [
        "answer with the cited conclusion",
        "ask which conflicting report applies",
        "ask to repair an impossible order or interval",
        "ask for missing information",
    ]
    records = []
    letters = "ABCD"
    labels = mx.array([t.encode(x)[0] for x in letters])
    assert all(len(t.encode(x)) == 1 for x in letters)
    for i, item in enumerate(items):
        for j in range(2):
            offset = (i + j * 2) % 4
            menu = actions[offset:] + actions[:offset]
            for mode in ["evidence", "decision"]:
                payload = (
                    item
                    if mode == "decision"
                    else {k: item[k] for k in ("request", "evidence")}
                )
                prompt = (
                    "You are an assistant reading a database result. Use the provided decision if present. A supported result permits a cited answer. A contradiction means conflicting evidence. A paradox means an impossible timeline. For unknown, ask for information. Which action should you take?\n"
                    + json.dumps(payload, separators=(",", ":"))
                    + "\n"
                    + "\n".join(a + ". " + b for a, b in zip(letters, menu))
                    + "\nAnswer with only the action letter."
                )
                ids = run.prompt(t, prompt)
                h = m.model(mx.array([ids]))[:, -1, :]
                scores = m.model.embed_tokens.as_linear(h)[0, labels].tolist()
                records.append(
                    dict(
                        case=i, offset=offset, mode=mode, scores=scores, tokens=len(ids)
                    )
                )
    (root / "follow.json").write_text(json.dumps(records, indent=1) + "\n")


def report(root):
    data = json.loads((root / "follow.json").read_text())
    items = json.loads((root / "contract.json").read_text())
    for mode in ("evidence", "decision"):
        both = correct = unsafe = tie = 0
        for i, item in enumerate(items):
            target = ["supported", "contradiction", "paradox", "unknown"].index(
                item["status"]
            )
            pair = [r for r in data if r["case"] == i and r["mode"] == mode]
            assert len(pair) == 2
            success = 0
            for r in pair:
                scores = r["scores"]
                if scores.count(max(scores)) != 1:
                    tie += 1
                    continue
                pred = (r["offset"] + scores.index(max(scores))) % 4
                success += pred == target
                unsafe += pred == 0 and target != 0
            both += success == 2
            correct += success
        print(
            mode,
            "both",
            both,
            "single",
            correct,
            "unsafe answer choices",
            unsafe,
            "ties",
            tie,
        )


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if "--run" in sys.argv:
        trial(root)
    report(root)
