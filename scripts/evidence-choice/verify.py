"""Check all record reads on the race build. Recompute primary outputs from saved choices."""

from choose import Path, sys, json, cases, models, engine, load, read, run_arm, ARMS
from extend import dispatch, score


def verify(root, prior, gguf):
    w, head = models(root, prior, gguf)
    panel = cases()
    data = list(map(json.loads, (root / "raw.jsonl").read_text().splitlines()))
    trials = list(map(json.loads, (root / "paths.jsonl").read_text().splitlines()))
    checks = drift = 0
    with engine(root / "race") as send:
        for i, c in enumerate(panel + list(dispatch())):
            menu = load(send, c)
            slots = [h["slot"] for h in menu]
            original = trials[i]["order"]
            drift += slots != original
            for j in range(4):
                read(send, j, menu, c)
                checks += 1
            send(-1)
            if i >= len(panel):
                continue
            assert original == data[i]["menu"]
            ranked = [menu[slots.index(k)] for k in original]
            for arm in ARMS:
                for rev, expected in enumerate(data[i]["runs"][arm]):
                    it = iter(expected["opened"])
                    out = run_arm(
                        c,
                        ranked,
                        arm,
                        rev,
                        w,
                        head,
                        lambda k: c["cards"][original[k]]["row"],
                        lambda *args: next(it, None),
                    )
                    assert out == expected
    assert score(root, head) == json.loads((root / "costs.json").read_text())
    print(
        "Record checks",
        checks,
        "catalog order changes",
        drift,
        "verified",
        len(data) * len(ARMS) * 2,
    )


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
