"""Validate training balance, held-out values and native equivalence inputs."""

from pathlib import Path
import sys, json

here = Path(__file__).resolve().parent


def matching():
    from study import examples

    names = set()
    refs = set()
    states = set()
    for i, ((hq, ha), (eq, ea)) in enumerate(
        zip(examples(True), examples(False), strict=True)
    ):
        assert ha == ea
        parts = hq.splitlines()
        assert parts[:3] == eq.splitlines()[:3]
        rows = dict(s.split(": ") for s in parts[:2])
        assert len(rows) == 2
        names.update(rows.keys())
        for value in rows.values():
            state, ref = value.split(" [")
            refs.add(ref)
            states.add(state)
        if i % 8 >= 4:
            assert hq == eq
            assert ha in rows.values()
            continue
        subject = parts[2].split("belong to ")[1].split("?")[0]
        gold = rows[subject]
        alternate = next(x for x in rows.values() if x != gold)
        j = "AB".index(ha)
        assert parts[3 + j][3:] == gold
        wrong = parts[4 - j][3:].split(" [")
        easy = eq.splitlines()[4 - j][3:].split(" [")
        swap = int(i % 8 < 2)
        assert wrong[swap] == alternate.split(" [")[swap]
        assert wrong[1 - swap] == easy[1 - swap] == gold.split(" [")[1 - swap]
        assert easy[swap] not in [v.split(" [")[swap] for v in rows.values()]
    assert i == 767
    items = json.loads((here / "binding.json").read_text())
    for item in items:
        for line in item["lines"]:
            key, value = line.split(": ")
            state, ref = value.split(" [")
            assert key not in names and state not in states and ref not in refs
    print(
        "matched 768 training turns per arm, disjoint test keys, states and citations"
    )


def native(root, routers):
    sys.path.insert(0, str(here.parents[1] / "evidence/heimdall-assistant"))
    from train import classify

    ops = [
        q
        for items in json.loads((here / "operations.json").read_text()).values()
        for q in items
    ]
    for arm in ["2", "8"]:
        raw = json.loads((routers / f"router-{arm}.json").read_text())
        data = json.loads((root / f"result-{arm}.json").read_text())
        out = []
        for q, (_, pred) in zip(ops, data["ops"], strict=True):
            assert classify(raw, q) == pred
            out.append(dict(Text=q, Choice=pred))
        for q in [
            "Report the present state of [term]",
            "What is the present state of [term]",
            "Report the present state of flint shuttle",
            "Report the present state of pearl crane",
        ]:
            out.append(dict(Text=q, Choice=classify(raw, q)))
        (root / f"{arm}.parity").write_text("".join(json.dumps(r) + "\n" for r in out))
        print(arm, out[-4:])


if __name__ == "__main__":
    matching()
    native(Path(sys.argv[1]), Path(sys.argv[2]))
