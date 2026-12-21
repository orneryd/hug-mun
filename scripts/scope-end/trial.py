"""Evidence acquisition on a scoped cursor. Neither its length nor the key is available."""

from pathlib import Path
import sys, json, urllib.request
from fresh import panel

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / "evidence-choice"))
from choose import qwen, options, FIXED, top, FEATURES, checked, models, relevant
from catalog import engine

ARMS = ("cursor", "fixed", "fixed_next", "learned", "stock")


def stock(question, opts, cursor):
    letters = "ABCDE"[: len(opts)]
    menu = []
    for letter, k in zip(letters, opts, strict=True):
        hints = ", ".join(name for name, x in zip(FEATURES, opts[k], strict=True) if x)
        menu.append(
            f"{letter}. {'NEXT' if k == cursor else 'lead'} (rank {k + 1}) {hints}"
        )
    task = "Choose one report to open. NEXT is the earliest unread entry in the requested evidence chain. Prefer NEXT to establish complete coverage. Other leads only have approximate matches. Z asks the operator instead. Return one letter."
    prompt = (
        "<|im_start|>system\n"
        + task
        + "<|im_end|>\n<|im_start|>user\n"
        + question
        + "\n"
        + "\n".join(menu)
        + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    )
    body = dict(
        prompt=prompt,
        temperature=0,
        seed=11,
        n_predict=1,
        cache_prompt=False,
        grammar=f"root ::= [{letters}Z]",
    )
    req = urllib.request.Request(
        qwen.HOST + "/completion",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as f:
        out = json.load(f)
    answer = out["content"]
    assert not out.get("truncated") and answer in list(letters + "Z")
    return None if answer == "Z" else list(opts)[letters.index(answer)]


def walk(send, question, req, menu, arm, reverse, weights, head, ask=stock):
    send({"op": "start"})
    cache = {}
    trace = []
    counter = 0

    def advance():
        nonlocal counter
        while True:
            counter += 1
            h = send({"op": "advance"})
            if isinstance(h, str):
                return h
            if h["ID"] not in cache:
                return h
            rec = cache[h["ID"]]
            if not relevant(req, rec) or rec["recorded"] != h["Tick"]:
                return "gap"

    cur = advance()
    while True:
        closed = isinstance(cur, str) and cur in ("seal", "cutoff")
        rows = list(cache.values())
        d = checked(head, dict(req, complete=closed), rows, lambda: rows)
        assert closed or (d["status"] == "unknown" and d["values"] == [])
        if isinstance(cur, str) or len(cache) >= 4:
            break
        cards = menu.copy()
        if not any(h["ID"] == cur["ID"] for h in cards):
            cards.append(cur)
        idx = next(i for i, h in enumerate(cards) if h["ID"] == cur["ID"])
        flags = options(
            req,
            rows,
            [dict(owner=h["Owner"], flags=h["Flags"]) for h in cards],
            {i for i, h in enumerate(cards) if h["ID"] in cache},
        )
        if reverse:
            flags = dict(reversed(list(flags.items())))
        if arm == "cursor":
            choice = idx
        elif arm == "fixed":
            choice = top(flags, FIXED)
        elif arm == "learned":
            choice = top(flags, weights)
        elif arm == "fixed_next":
            choice = top(
                {k: [*v, int(k == idx)] for k, v in flags.items()},
                (*FIXED, sum(FIXED) + 1),
            )
        elif arm == "stock":
            choice = ask(question, flags, idx)
        else:
            raise ValueError(arm)
        if choice is None:
            break
        assert choice in flags
        key = cards[choice]["ID"]
        row = send(dict(op="read", id=key))
        assert key not in cache and row["recorded"] <= req["known"]
        cache[key] = row
        trace.append([key, cur["ID"]])
        if key == cur["ID"]:
            if not relevant(req, row) or row["recorded"] != cur["Tick"]:
                cur = "gap"
            else:
                cur = advance()
    return dict(
        path=trace,
        headers=counter,
        end=cur if isinstance(cur, str) else "open",
        decision=[d["status"], d["basis"], d["values"]],
        override=d["overridden"],
        seen=sorted(r["id"] for r in rows if relevant(req, r)),
    )


def start(send, c, fault=""):
    menu = send(
        dict(query=c["question"], req=c["req"], archive=c["archive"], fault=fault)
    )
    assert len(menu) == 4
    return menu


def run(root, prior, rank, gguf):
    weights, head = models(rank, prior, gguf)
    frozen = list(map(json.loads, (HERE / "panel.jsonl").read_text().splitlines()))
    assert frozen == list(panel())
    with (
        engine(root / "catalog") as send,
        qwen.server(str(gguf), root, "stock"),
        (root / "raw.jsonl").open("w") as f,
    ):
        for i, c in enumerate(frozen):
            menu = start(send, c)
            runs = {
                arm: [
                    walk(
                        send, c["question"], c["req"], menu, arm, reverse, weights, head
                    )
                    for reverse in (False, True)
                ]
                for arm in ARMS
            }
            print(
                json.dumps(
                    dict(i=i, menu=[h["ID"] for h in menu], runs=runs),
                    separators=(",", ":"),
                ),
                file=f,
                flush=True,
            )
            send(dict(op="done"))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
