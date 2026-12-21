"""One decision at a time. No hidden record or expected answer enters a chooser."""

from pathlib import Path
import sys, hashlib, json, urllib.request
from catalog import engine, load, read
from cases import cases

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / q) for q in ("claim-policy", "assistant-transfer")]
from replay import checked, expand
import qwen

FIXED = (5, 3, 3, 2, 1, 1)
FEATURES = "predecessor subject field time collection type".split()
ARMS = ("ask", "guided", "fixed", "learned", "qwen")


def relevant(req, r):
    return (
        r["scope"] == req["scope"]
        and r["predicate"] == req["predicate"]
        and r["recorded"] <= req["known"]
        and (req["rule"] == "strict_order" or r["subject"] == req["subject"])
    )


def options(req, rows, menu, opened):
    visible = [r for r in rows if relevant(req, r)]
    ids = {r["id"] for r in visible}
    need = any(r["replaces"] and r["replaces"] not in ids for r in visible)
    reached = {req["subject"]}
    if req["rule"] == "strict_order":
        for _ in range(len(visible)):
            reached |= {
                r["object"]
                for r in visible
                if r["subject"] in reached
                and r["mode"] == "assert"
                and r["since"] <= req["at"] < r["until"]
            }
    out = {}
    for rank, c in enumerate(menu):
        if rank in opened:
            continue
        flags = c["flags"].copy()
        flags[0] = int(need and flags[0])
        flags[1] = int(c["owner"] in reached)
        out[rank] = flags
    return out


def top(flags, weights):
    return max(
        flags,
        key=lambda i: (sum(x * y for x, y in zip(flags[i], weights, strict=True)), -i),
    )


def stock(question, need, flags):
    keys = list(flags)
    menu = "\n".join(
        f"{letter} (rank {k + 1}): "
        + ", ".join(x for x, v in zip(FEATURES, flags[k]) if v)
        for letter, k in zip("ABCD", keys)
    )
    text = "Choose the next report to open. The catalog lists noisy matching hints, never confirmed answers. A predecessor is a direct revision link. Subject includes the reachable chain. Prefer relevant field, time, collection and report type. Lower rank breaks ties. Choose Z to ask the operator if nothing looks useful."
    user = f"{question}\nMissing reports: {need}. Select one.\n{menu}"
    prompt = f"<|im_start|>system\n{text}<|im_end|>\n<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    letters = "ABCD"[: len(keys)] + "Z"
    body = dict(
        prompt=prompt,
        temperature=0,
        seed=11,
        n_predict=1,
        cache_prompt=False,
        grammar=f"root ::= [{letters}]",
    )
    req = urllib.request.Request(
        qwen.HOST + "/completion",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.load(resp)
    value = data["content"]
    assert value in list(letters) and not data.get("truncated")
    return None if value == "Z" else keys[letters.index(value)]


def run_arm(
    c, menu, arm, reverse, weights, head, fetch, ask=stock, budget=2, coverage=True
):
    req = c["req"]
    rows = c["initial"].copy()
    opened = []
    trace = []
    while True:
        left = c["total"] - sum(relevant(req, r) for r in rows) if coverage else None
        assert left is None or left >= 0
        d = checked(head, dict(req, complete=left == 0), rows, lambda: rows)
        state = {k: d[k] for k in ("status", "basis", "values", "overridden")}
        state["left"] = left
        trace.append(state)
        if left == 0 or len(opened) >= budget or arm == "ask":
            break
        assert not state["values"] and state["status"] == "unknown"
        flags = options(req, rows, menu, opened)
        if reverse:
            flags = dict(reversed(list(flags.items())))
        strategy = arm
        if arm == "learned_first":
            strategy = "fixed" if opened else "learned"
        if arm == "fixed_first":
            strategy = "learned" if opened else "fixed"
        if strategy == "guided":
            k = min(flags)
        elif strategy == "fixed":
            k = top(flags, FIXED)
        elif strategy == "learned":
            k = top(flags, weights)
        elif strategy == "qwen":
            k = ask(c["question"], left, flags)
        else:
            raise ValueError(arm)
        if k is None:
            break
        assert k in flags
        opened.append(k)
        rows.append(fetch(k))
    return dict(opened=opened, states=trace)


def get(path, sha):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(path.name)
    return raw


def models(root, prior, gguf):
    weights = list(
        memoryview(
            get(
                root / "rank.bin",
                "a6ee6ee36755dd604e902ce7bc4d24cf47bb384d6f6fe81208f7878ce74995e2",
            )
        ).cast("b")
    )
    head = expand(
        get(
            prior / "small.bin",
            "6e48c0b2b045d83505aa259a7d53b07fed74d05bc5c92229e98c2f454ea73f3b",
        )
    )
    get(gguf, "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a")
    return weights, head


def run(root, prior, gguf):
    weights, head = models(root, prior, gguf)
    assert cases() == list(
        map(json.loads, (HERE / "panel.jsonl").read_text().splitlines())
    )
    with (
        engine(root / "catalog") as send,
        qwen.server(str(gguf), root, "stock"),
        (root / "raw.jsonl").open("w") as out,
    ):
        for i, c in enumerate(cases()):
            menu = load(send, c)

            def fetch(k):
                return read(send, k, menu, c)

            runs = {
                arm: [
                    run_arm(c, menu, arm, rev, weights, head, fetch) for rev in (0, 1)
                ]
                for arm in ARMS
            }
            print(
                json.dumps(
                    dict(i=i, menu=[x["slot"] for x in menu], runs=runs),
                    separators=(",", ":"),
                ),
                file=out,
                flush=True,
            )
            send(-1)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
