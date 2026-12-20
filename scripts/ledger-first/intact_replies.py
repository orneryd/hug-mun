"""Preserve earlier reply identities, then use remaining space for more testimony."""

import json
import sys
from pathlib import Path

from guided_events import STUDY as PRIOR
from guided_replies import link, sentences
from identity_slots_dates import verify
from measure import save, sha
from reader import load
from span_read import inputs
from timeline_axes import keywords

ARMS = ("paired", "short", "conservative")


def price(row):
    k, a, lo, hi = row
    return hi - lo + len(f"[assistant {a} replying to {k}] \n")


def replace(text, parent, want, lo, hi, cautious):
    original = keywords(text[lo:hi])
    keep = original & want
    if cautious:
        if not keep:
            return lo, hi
        keep |= original & keywords(parent)
    best = (lo, hi)
    for a, b, words in sentences(text):
        if b - a < best[1] - best[0] and keep <= words:
            best = (a, b)
    return best


def expand(docs, links, rows, extra, want):
    selected = {x[0] for x in extra}
    assert len(selected) == len(extra)
    pool = []
    for k in {r[0] for r in rows} - selected:
        if k not in links:
            continue
        parts = sentences(docs[k][3])
        if not parts:
            continue
        lo, hi, words = max(parts, key=lambda x: (len(x[2] & want), x[0] - x[1]))
        if words & want:
            pool.append(
                (-len(words & want), hi - lo, int(k[1:]), [k, links[k], lo, hi])
            )
    result = {"paired": extra}
    for mode in ARMS[1:]:
        current = []
        for k, a, lo, hi in extra:
            if links.get(k) != a:
                raise ValueError("reply without the original link")
            start, end = replace(
                docs[k][3], docs[k][2], want, lo, hi, mode == "conservative"
            )
            current.append([k, a, start, end])
        left = 8000 - sum(map(price, current))
        assert left >= 0
        for *_, row in sorted(pool):
            cost = price(row)
            if cost <= left:
                current.append(row)
                left -= cost
        assert selected <= {x[0] for x in current}
        result[mode] = current
    return result


def run(s, notes, old, lab, *, selector=None):
    verify(notes, old, "seal.csv", PRIOR + "/replies")
    out = lab / "replies"
    folder = out / "pack"
    folder.mkdir(parents=True)
    bills = []
    files = []
    for scope, docs, blind, _ in inputs(s, notes):
        links = link(lab / "native/probe", docs, out / "graph.log")
        saved = load(old / "pack" / (scope + ".json"))
        packets = {}
        for i, item in enumerate(blind, 1):
            name = f"{scope}-{i}"
            rows, extra = saved.pop(name)["paired"]
            base = sum(
                b - a + (3 if j < 36 else 4 if j < 1296 else 5)
                for j, (_, _, a, b) in enumerate(rows)
            )
            assert base <= 24000
            packets[name] = {}
            question = item["question"]
            variants = (
                expand(docs, links, rows, extra, keywords(question))
                if selector is None
                else selector(docs, links, rows, extra, question)
            )
            for method, answers in variants.items():
                cost = sum(map(price, answers))
                assert cost <= 8000
                bills.append(
                    {
                        "name": name,
                        "method": method,
                        "chars": cost + base,
                        "replies": len(answers),
                        "changed": sum(
                            x != y for x, y in zip(extra, answers, strict=False)
                        ),
                    }
                )
                packets[name][method] = [rows, answers]
        assert not saved
        path = folder / (scope + ".json")
        path.write_text(json.dumps(packets, separators=(",", ":")))
        files.append(path)
        print(scope, flush=True)
        sentences.cache_clear()
    assert len(bills) == 2000 * len(variants)
    save(out / "routing.csv", bills)
    files.append(out / "routing.csv")
    save(
        out / "seal.csv",
        [{"file": str(f.relative_to(out)), "sha256": sha(f)} for f in files],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
