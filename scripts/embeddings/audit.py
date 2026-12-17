"""Check row alignment, prefix boundaries and single-request RTX agreement."""

import json
import sys

import numpy as np
from encode import check, gpu, lab, root, rows
from tokenizers import Tokenizer


def audit(split):
    folder = root / split
    table = [json.loads(s) for s in (folder / "rows.jsonl").read_text().splitlines()]
    assert [(v["id"], v["scope"], v["text"]) for v in table] == list(rows(split))
    short = np.load(folder / "m3.npy")
    full = np.load(folder / "full.npy")
    for arr in (short, full):
        check(arr, len(table), 1024)
    cut = [i for i, v in enumerate(table) if v["cut"] < len(v["text"])]
    assert cut == list(np.flatnonzero(np.any(short != full, axis=1)))
    tok = Tokenizer.from_file(str(lab / "repair/tokenizer.json"))
    tok.no_padding()
    tok.enable_truncation(max_length=256)
    texts = [table[i]["text"] for i in cut]
    prefixes = [table[i]["text"][: table[i]["cut"]] for i in cut]
    diff = sum(a.ids != b.ids for a, b in zip(tok.encode_batch(texts), tok.encode_batch(prefixes)))
    print(
        split,
        "changed rows",
        len(cut),
        "cut questions",
        sum(i >= len(table) - 70 for i in cut),
        "retokenization differences",
        diff,
        flush=True,
    )
    positions = [
        0,
        len(table) // 2,
        len(table) - 1,
        len(table) - 70,
        cut[0],
        cut[-1],
        max(cut, key=lambda i: len(table[i]["text"])),
    ]
    agreement = []
    for i in positions:
        v = table[i]
        for text, ref in [(v["text"][: v["cut"]], short[i]), (v["text"], full[i])]:
            actual = gpu([text])[0]
            agreement.append(float(np.dot(actual, ref)))
    print(split, "independent requests", len(agreement), "min cosine", min(agreement), flush=True)
    assert min(agreement) > 0.999


if __name__ == "__main__":
    audit(sys.argv[1])
