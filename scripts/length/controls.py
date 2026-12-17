"""Length-matched prefix and seeded word sampling for the event study."""
import hashlib
import json
from pathlib import Path
import random
import sys

SEEDS = (20261217, 20261218, 20261219)
CONTROLS = ("prefix", "random1", "random2", "random3")
PAIRS = (CONTROLS[:2], CONTROLS[2:])


def shorten(text, event, split, row):
    words = text.split()
    k = len(event.split())
    if not 0 < k <= len(words):
        raise ValueError("invalid event length")
    variants = [" ".join(words[:k])]
    for seed in SEEDS:
        digest = hashlib.sha256(f"{split}/{row}/{seed}".encode()).digest()
        rng = random.Random(int.from_bytes(digest, "big"))
        sample = sorted(rng.sample(range(len(words)), k))
        variants.append(" ".join(words[i] for i in sample))
    return variants


def build(source, dest):
    data = json.loads(source.read_text())
    assert dest.name in ("500K", "1M")
    assert len(data["queries"]) == 70 and all(
        q["kw"] == q["stem"] and q["depth"] == 40 for q in data["queries"])
    variants = [shorten(v["text"], v["stem"], dest.name, i)
                for i, v in enumerate(data["items"])]
    for pair, (left, right) in enumerate(PAIRS):
        work = dest / left
        work.mkdir(exist_ok=True)
        items = []
        for v, controls in zip(data["items"], variants, strict=True):
            a, b = controls[pair*2:pair*2+2]
            assert len(a.split()) == len(b.split()) == len(v["stem"].split())
            items.append(dict(v, text=a, stem=b))
        (work/"request.json").write_text(json.dumps(dict(items=items, queries=data["queries"])))
        print(left, right, len(items), sum(len(it["text"].split()) for it in items), flush=True)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
