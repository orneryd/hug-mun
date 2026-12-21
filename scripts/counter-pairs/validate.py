"""Check the saved candidates, balanced interventions and separation of fixture fields."""

from pathlib import Path
import sys, json
from pairs import ARMS, HERE, PROJ, records, model, load, mx


def fields(lines):
    result = [set(), set(), set()]
    for line in lines:
        name, value = line.split(": ")
        state, source = value.split(" [")
        for group, key in zip(result, [name, state, source[0]]):
            group.add(key)
    return result


def validate(root, shipped):
    assert shipped.stat().st_size == model.LIMIT
    assert mx.default_device() == mx.gpu
    calibration = json.loads((root / "calibration.json").read_text())
    layers = sorted(range(26), key=calibration["loss"].__getitem__)[:2]
    assert calibration["layers"] == layers
    tests = json.loads((HERE / "binding.json").read_text())
    held = fields(x for r in tests for x in r["lines"])
    assert len(set(r["lines"][r["index"]].split(":")[0] for r in tests)) == 32
    for seed, n, paired, cal in [
        (4711, 128, True, False),
        (4711, 128, False, False),
        (2759, 3, True, True),
    ]:
        prompts = list(records(seed, n, paired, cal))
        assert len(prompts) == 8 * n
        seen = []
        for i in range(0, len(prompts), 2):
            (x, y), (z, w) = prompts[i : i + 2]
            a, b = x.splitlines(), z.splitlines()
            choice = i % 8 < 4
            if choice:
                assert {y, w} == {"A", "B"}
                a, b = [[q[3:] for q in p[1:3]] + [p[-1]] for p in [a, b]]
            if paired:
                assert a[:2] == b[1::-1] and a[-1] == b[-1]
                assert choice or y == w
            seen.extend(a[:2] + b[:2])
        for group, excluded in zip(fields(seen), held):
            assert not group & excluded, group & excluded
    for arm in ARMS:
        folder = root / arm
        size = sum(f.stat().st_size for f in folder.iterdir())
        assert size < model.LIMIT
        net, t = load(folder)
        assert len(net.layers) == 26 and len(t) == 262144
        for i, l in enumerate(net.layers):
            for k in PROJ:
                q = getattr(l.self_attn, k)
                assert q.linear.bits == (6 if arm == "restored" and i in layers else 4)
                assert q.lora_a.shape[-1] == 3 and q.lora_a.dtype == mx.bfloat16
            assert all(
                getattr(l.mlp, k + "_proj").bits == 3 for k in ["gate", "up", "down"]
            )
        print(arm, size, "bytes, checks passed")
        del net


if __name__ == "__main__":
    validate(Path(sys.argv[1]), Path(sys.argv[2]))
