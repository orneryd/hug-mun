"""Package row-aligned local datasets. Do not put the exported rows in Git."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

import numpy as np
from compare import MODELS, SPLITS
from encode import check, lab, load, root, rows

NAMES = {"mini": "minilm", "small": "bge-small", "m3": "bge-m3-prefix", "full": "bge-m3-full"}


def export(split, dest):
    out = dest / split
    out.mkdir(parents=True)
    source = root / split
    table = [json.loads(s) for s in (source / "rows.jsonl").read_text().splitlines()]
    assert [(r["id"], r["scope"], r["text"]) for r in table] == list(rows(split))
    sections = load(lab / "ordering" / split / "sections.json")
    membership = {
        key: (j + 1, p + 1)
        for parts in sections.values()
        for j, part in enumerate(parts)
        for p, key in enumerate(part)
    }
    assert len(membership) + 70 == len(table)
    with (out / "rows.jsonl").open("x") as f:
        for i, r in enumerate(table):
            section, turn = membership.pop(r["id"], (None, None))
            assert (section is None) == (i >= len(table) - 70)
            row = dict(
                row=i,
                kind="message" if section else "question",
                section=section,
                user_turn_in_section=turn,
                **r,
            )
            print(json.dumps(row, ensure_ascii=False), file=f)
    assert not membership
    for m in MODELS:
        to = out / (NAMES[m] + ".npy")
        copyfile(source / (m + ".npy"), to)
        a = np.load(to, allow_pickle=False)
        assert a.dtype == np.float32
        check(a, len(table), 1024 if m in ("m3", "full") else 384)
        print(split, m, a.shape, flush=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for split in SPLITS:
        export(split, folder)
    with (folder / "SHA256SUMS").open("x") as out:
        for path in sorted(folder.glob("*/*")):
            print(sha256(path.read_bytes()).hexdigest(), path.relative_to(folder), sep="  ", file=out)
