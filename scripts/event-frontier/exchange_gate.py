"""Check the complete lexical four and synthetic reports. Stop at the first gap."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from conservative import assess
from dialogue_pack import chats
from examples import NOTES
from local_score import parts
from measure import save
from parse_ace import run as parse
from read_review import snapshot
from reports import table
from units import clean


def load(root):
    return json.loads((root / "units.json").read_text()), json.loads(
        (root / "expanded-frames.json").read_text()
    )


def pairs(s, prior):
    units, _ = load(prior)
    maps = json.loads((prior / "map.json").read_text())
    for scope, ts, _ in chats(s, False):
        _, docs, parents, *_ = snapshot(s, scope, ts)
        for i, (_, candidates) in enumerate(maps["queries"][scope]):
            for k, j in candidates.items():
                text = docs[k]["content"]
                adjacent = docs[parents[k]]["content"]
                all_parts = [
                    clean(piece) for body in (text, adjacent) for piece in parts(body)
                ]
                assert units[j] in all_parts
                yield scope, i, k, tuple(dict.fromkeys([units[j], *all_parts]))
    for k, v in table(NOTES / "reports.csv").items():
        pieces = [clean(p) for p in parts(v["text"])]
        assert pieces == [units[j] for j in maps["reports"][k]]
        yield "fiction", 0, k, tuple(pieces)


def run(s, prior, dest, py):
    dest.mkdir(exist_ok=True)
    cache = {}

    def remember(root):
        units, rows = load(root)
        for text, r in zip(units, rows, strict=True):
            cache[text] = assess(text, r)

    remember(prior)
    pending = list(pairs(s, prior))
    hist = Counter()
    status = {}
    stages = []
    while pending:
        needed = {}
        remaining = []
        for scope, i, k, units in pending:
            first = cache[units[0]]
            for part in units:
                if part not in cache:
                    needed[part] = None
                    remaining.append((scope, i, k, units))
                    break
                if cache[part] != "agreed":
                    why = cache[part]
                    break
            else:
                why = "agreed"
            if part not in cache:
                continue
            key = f"{scope}/{i}/{k}"
            assert key not in status
            status[key] = [first == "agreed", why == "agreed"]
            hist["reports" if scope == "fiction" else "beam", first, why] += 1
        if not remaining:
            break
        stage = dest / str(len(stages))
        stage.mkdir(exist_ok=True)
        path = stage / "units.json"
        if path.exists():
            assert json.loads(path.read_text()) == list(needed)
        else:
            path.write_text(json.dumps(list(needed)))
        parse(prior / "runtime", stage, 6, True)
        subprocess.run(
            [
                py,
                str(Path(__file__).resolve().parent.parent / "erg-reader/erg_rows.py"),
                str(stage),
                "expanded",
            ],
            check=True,
        )
        remember(stage)
        stages.append(
            {
                "round": len(stages) + 1,
                "remaining": len(remaining),
                "new_inputs": len(needed),
            }
        )
        pending = remaining
    assert len(status) == 7566 + 20
    save(
        dest / "gate.csv",
        [
            {"corpus": c, "passage": p, "exchange": e, "n": v}
            for (c, p, e), v in sorted(hist.items())
        ],
    )
    if stages:
        save(dest / "rounds.csv", stages)
    (dest / "status.json").write_text(json.dumps(status, sort_keys=True))
    print("gate", len(status), hist, flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
