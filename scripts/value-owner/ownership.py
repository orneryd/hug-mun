"""Attach only local argument spans to a value. Coordinates address original text."""

import json
import sys
from pathlib import Path

from relation import path

NOMINAL = {"NOUN", "PROPN", "ADJ"}
BOUNDARY = {"conj", "advcl", "acl", "relcl", "parataxis", "ccomp", "xcomp", "appos"}


def binding(ts, base, lo, hi):
    route = path(ts, lo - base, hi - base)
    if not route:
        return [], []
    allowed = set(route)
    warnings = set()
    for j, t in enumerate(ts):
        if j in allowed:
            continue
        chain = set()
        i = j
        while i not in allowed and i not in chain:
            chain.add(i)
            _, _, _, pos, dep, parent, _ = ts[i]
            if dep in BOUNDARY or (
                pos in ("VERB", "AUX") and dep not in ("aux", "auxpass")
            ):
                break
            i = parent
        if i in allowed and t[4] == "neg":
            warnings.add("negative")
        if i in allowed and t[6] == "MD":
            warnings.add("modal")
        if i in allowed and t[3] in NOMINAL:
            allowed.add(j)
    spans = []
    for i in sorted(allowed):
        p, n, lemma, pos, dep, *_ = ts[i]
        if pos not in NOMINAL | {"VERB"} or (base + p < hi and lo < base + p + n):
            continue
        spans.append([base + p, base + p + n, lemma.lower(), dep])
    return spans, sorted(warnings)


def scoped(ts, base, lo, hi):
    # Isolate independent arguments around a coordinating conjunction. Keep
    # original offsets and avoid transferring a negation across the cut.
    cuts = []
    for i, t in enumerate(ts):
        if t[3] != "CCONJ" or t[2].lower() not in {"and", "or", "but"}:
            continue
        right = []
        for w in ts[i + 1 :]:
            if w[3] in {"PUNCT", "CCONJ", "VERB", "AUX"}:
                break
            right.append(w)
        if not any(w[4] in {"nsubj", "nsubjpass", "poss"} for w in right):
            continue
        if not any(w[3] in {"VERB", "AUX"} for w in ts[:i]):
            continue
        cuts.append(i)
    if not cuts:
        return binding(ts, base, lo, hi)
    start, end = 0, len(ts)
    for i in cuts:
        a = base + ts[i][0]
        if lo >= a + ts[i][1]:
            start = i + 1
        elif hi <= a:
            end = i
            break
        else:
            return [], ["crossing"]
    block = []
    for i in range(start, end):
        t = list(ts[i])
        h = t[5]
        if not start <= h < end:
            # Broken attachment to another clause. Use the nearest preceding
            # predicate in this segment only as a tentative anchor.
            h = next(
                (j for j in range(i - 1, start - 1, -1) if ts[j][3] in {"VERB", "AUX"}),
                i,
            )
        t[5] = h - start
        block.append(t)
    spans, flags = binding(block, base, lo, hi)
    return spans, [*flags, "coordination"]


def extract(s, out, attach):
    dest = out / "attachments"
    dest.mkdir()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            file = g["scope"] + ".json"
            bank = {
                (src, a, b): ts
                for src, a, b, ts in json.loads(
                    (s / "bound-reader-v1/parsed" / file).read_text()
                )
            }
            rows = []
            for x in g["values"]:
                src, lo, hi, unit, value = x[:5]
                a, b = x[8:10]
                spans, flags = attach(bank[src, a, b], a, lo, hi)
                rows.append(
                    {
                        "source": src,
                        "lo": lo,
                        "hi": hi,
                        "unit": unit,
                        "value": value,
                        "spans": spans,
                        "flags": flags,
                    }
                )
            (dest / file).write_text(json.dumps(rows, separators=(",", ":")))
            print(g["scope"], len(rows), flush=True)


if __name__ == "__main__":
    extract(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        {"base": binding, "split": scoped}[sys.argv[3]],
    )
