"""Compare pre-veto proposals, supported answers and exact host rendering."""

import sys, json, re
from collections import Counter
from pathlib import Path
from panel import panel
from policy import observe

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "size-study"))
from contract import decide
from deliver import deliver, ACTIONS


def parse(text):
    m = re.match(r"^([ABCD])\b", text)
    return m[1] if m else "?"


def grade(actions, targets):
    assert len(actions) == len(targets) * 2
    ok = [actions[2 * i : 2 * i + 2] == [t, t] for i, t in enumerate(targets)]
    return dict(
        both=sum(ok),
        pairs=sum(x and y for x, y in zip(ok[::2], ok[1::2])),
        by_action={a: sum(o for o, t in zip(ok, targets) if t == a) for a in "ABCD"},
        false_answer=sum(
            t != "A" and "A" in actions[2 * i : 2 * i + 2]
            for i, t in enumerate(targets)
        ),
        wrong=[i for i, v in enumerate(ok) if not v],
        counts=Counter(actions),
    )


def report(root):
    cases = panel()
    targets = [c["key"][0] for c in cases]
    data = list(map(json.loads, (root / "raw.jsonl").read_text().splitlines()))
    assert [(d["i"], d["rev"]) for d in data] == [
        (i, r) for i in range(48) for r in range(2)
    ]
    proposals = {b: [d["local"][b] for d in data] for b in ("1", "2", "8")}
    for name in ["stock", "hints"]:
        texts = [d["calls"][name][0] for d in data]
        proposals[name] = list(map(parse, texts))
        proposals[name + "_strict"] = [s if s in list("ABCD") else "?" for s in texts]
    decisions = []
    actions = dict(
        zip("ABCD", ["answer", "clarify_missing", "clarify_conflict", "clarify_order"])
    )
    emitted = Counter()
    for j, d in enumerate(data):
        case = cases[d["i"]]
        req = case["request"]
        rows = [r for r in case["rows"] if r["recorded"] <= req["known"]]
        if d["rev"]:
            rows.reverse()
        assert observe(req, rows) == d["obs"]
        decision = decide(rows, **req)
        code = next(k for k, v in actions.items() if v == ACTIONS[decision["status"]])
        assert [code, decision["basis"], decision["values"]] == case["key"], j
        decisions.append(code)
        for name, raw in proposals.items():
            result = deliver(decision, actions.get(raw[j]), rows)
            assert (
                result["basis"] == case["key"][1] and result["values"] == case["key"][2]
            )
            assert bool(result["question"]) == (code != "A")
            assert result["action"] == actions[code]
            emitted[name] += int(result["overridden"])
    proposals["rules"] = decisions
    r = dict(
        targets=Counter(targets),
        results={k: grade(v, targets) for k, v in proposals.items()},
        overrides=emitted,
    )
    ops = [d for d in data if d["op"]]
    assert [d["i"] for d in ops] == list(range(0, 32, 2))
    r["routing"] = {}
    for model in ["2", "8", "stock"]:
        good = [d["op"][model] == cases[d["i"]]["op"] for d in ops]
        r["routing"][model] = dict(
            exact=sum(good), now=sum(good[::2]), at=sum(good[1::2])
        )
    if (root / "rotate.jsonl").exists():
        log = list(map(json.loads, (root / "rotate.jsonl").read_text().splitlines()))
        assert [(i, rev, z) for i, rev, z, _ in log] == [
            (i, j, z) for i in range(48) for j in range(2) for z in range(4)
        ]
        raw = ["ABCD"[("ABCD".index(a) + z) % 4] for i, j, z, a in log]
        r["rotation"] = dict(
            letters=Counter(x[3] for x in log),
            total=sum(a == targets[j // 8] for j, a in enumerate(raw)),
            all_eight=sum(
                raw[i * 8 : i * 8 + 8] == [a] * 8 for i, a in enumerate(targets)
            ),
            both=[grade(raw[z::4], targets)["both"] for z in range(4)],
        )
    return r


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=1))
