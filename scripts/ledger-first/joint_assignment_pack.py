"""Preserve candidate report coverage while redistributing a fixed excerpt budget."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from measure import save, sha
from operation_router import fragment
from operation_router_dense import label, restore_compact
from reader import load
from span_read import LIMIT, bag

WIDTHS = (192, 384)
ARMS = ("expand", "independent", "first_turn", "joint_turn")


def allocate(bank, ptr, attention, want, limit=LIMIT):
    result = ptr.copy()

    def cost(k, items):
        return sum(len(label(k, bank[k][j][0] + a, 0)) + b - a + 1 for j, a, b in items)

    for k, (idx, line) in attention.items():
        if k not in ptr:
            continue
        text = bank[k][idx][2]
        a, b = fragment(text, 160, bag(line))
        if not any(c.isalnum() for c in text[a:b]):
            return ptr, 1
        result[k] = [[idx, a, b]]
    sizes = {k: cost(k, v) for k, v in result.items()}
    excess = sum(sizes.values()) - limit
    others = sorted((k for k in ptr if k not in attention), key=lambda k: sizes[k])
    for i, k in enumerate(others):
        if excess <= 0:
            break
        count = len(others) - i
        target = sizes[k] - (excess + count - 1) // count
        keep = []
        for idx, a, b in result[k]:
            source = bank[k][idx]
            available = target - cost(k, keep) - len(label(k, source[0] + b, 0)) - 1
            if available <= 0:
                break
            text = source[2][a:b]
            start, end = fragment(text, available, want)
            if any(c.isalnum() for c in text[start:end]):
                keep.append([idx, a + start, a + end])
        if not keep:
            continue
        excess -= sizes[k] - cost(k, keep)
        result[k] = keep
    if excess > 0:
        return ptr, 1
    return result, 0


def focus(c, saved, method):
    result = {}
    for opts, idx, line in zip(c["options"], saved[method], c["lines"], strict=True):
        if idx is not None:
            t, j, _ = opts[idx]
            result.setdefault("u" + str(t), (j, line))
    return result


def packets(base, axes, out):
    cases = load(axes / "cases.json")
    choices = load(out / "choices.json")
    groups = defaultdict(list)
    for name in cases:
        groups[name.rsplit("-", 1)[0]].append(name)
    (out / "packets").mkdir(exist_ok=True)
    rows = []
    for scope, names in groups.items():
        file = scope + ".json"
        bank = {"u" + k: v for k, v in load(base / "graph" / file)[1].items()}
        previous = load(axes / "packets" / file)
        outputs = {}
        for name in names:
            c = cases[name]
            want = bag(" ".join([c["q"], *c["lines"]]))
            for n in WIDTHS:
                ptr = previous[f"{name}_expand_{n}"][1]
                for method in ARMS:
                    if method == "expand":
                        new, fallback = ptr, 0
                    else:
                        new, fallback = allocate(
                            bank, ptr, focus(c, choices[name], method), want
                        )
                    size, material = restore_compact(bank, new)
                    assert set(material) == set(ptr) and all(
                        any(ch.isalnum() for x in xs for ch in x[2])
                        for xs in material.values()
                    )
                    outputs[f"{name}_{method}_{n}"] = new
                    rows.append(
                        {
                            "name": name,
                            "method": method,
                            "width": n,
                            "chars": size,
                            "turns": len(ptr),
                            "changed": sum(v != new[k] for k, v in ptr.items()),
                            "fallback": fallback,
                        }
                    )
        (out / "packets" / file).write_text(json.dumps(outputs, separators=(",", ":")))
    assert len(rows) == 1872
    save(out / "sizes.csv", rows)
    files = ["sizes.csv"] + [
        "packets/" + p.name for p in sorted((out / "packets").glob("*.json"))
    ]
    assert len(files) == 101
    save(out / "pack-seal.csv", [{"file": f, "sha256": sha(out / f)} for f in files])


if __name__ == "__main__":
    packets(*map(Path, sys.argv[1:]))
