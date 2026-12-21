"""Secondary layout. Preserve every lexical match supported on a single user line."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from identity_slots_dates import verify
from legend import cost, raw
from measure import save, sha
from repeat import unpack
from span_read import bag

from dialogue_pack import HOLD, clean, stream

HEADER = "Assistant excerpts following user turns, keyed by user line number:\n"
DIRECT = re.compile(
    r"\b(?:your (?:advice|suggestion\w*|proposal\w*|recommendation\w*|answer\w*|response\w*)|you (?:originally |first |previously |initially )?(?:recommend\w*|advis\w*|say|said|tell|told|suggest\w*|propos\w*|offer\w*|provid\w*))\b",
    re.IGNORECASE,
)


def remove(bank, old):
    kept = defaultdict(list)
    omit = []
    for j in sorted(
        range(len(old["rows"])), key=lambda j: old["rows"][j][2] - old["rows"][j][3]
    ):
        k, n, a, b = old["rows"][j]
        t = bank[k][n][2][a:b]
        atoms = bag(t)
        if not HOLD.search(t) and any(atoms <= other for other in kept[k]):
            omit.append(j)
        else:
            kept[k].append(atoms)
    return sorted(omit)


def core(old, omit):
    skip = set(omit)
    return {**old, "rows": [row for j, row in enumerate(old["rows"]) if j not in skip]}


def candidates(page, meta):
    ids = {}
    for i, (k, *_) in enumerate(page["rows"], 1):
        ids.setdefault(k, i)
    return ids, {arm: [k for k in meta[arm] if k in ids] for arm in ("Joint", "Flat")}


def lines(docs, meta, ids, keys, opening, limit):
    for k in keys:
        a = 0 if opening else meta["clips"][k][1]
        text = docs[k][3][a : a + limit]
        yield k, a, text, str(ids[k]) + " " + clean(text) + "\n"


def layout(bank, old, docs, meta, q, cap):
    omit = remove(bank, old)
    page = core(old, omit)
    ids, order = candidates(page, meta)
    body = raw(bank, page)
    spare = cap - cost(body) - cost(HEADER)
    room = 32000 - len(body) - len(HEADER)
    if spare >= 10 and room >= 48:
        for limit in (160, 96, 48):
            options = [
                list(lines(docs, meta, ids, order[m][:16], opening, limit))
                for m, opening in (("Joint", False), ("Joint", True), ("Flat", False))
            ]
            n = 0
            for items in zip(*options):
                t = max(cost(r[3]) for r in items)
                x = max(len(r[3]) for r in items)
                if t > spare or x > room:
                    break
                spare -= t
                room -= x
                n += 1
            while n:
                bodies = [
                    body + HEADER + "".join(x[3] for x in group[:n])
                    for group in options
                ]
                if all(cost(txt) <= cap and len(txt) <= 32000 for txt in bodies):
                    return {
                        "omit": omit,
                        "width": n,
                        "limit": limit,
                        "select": bool(DIRECT.search(q)),
                    }
                n -= 1
    return {"omit": [], "width": 0, "limit": 0, "select": False}


def decode(bank, old, docs, meta, plan, arm):
    if arm == "history" or not plan["width"]:
        return raw(bank, old), unpack(bank, old)[2]
    page = core(old, plan["omit"])
    ids, order = candidates(page, meta)
    text = raw(bank, page) + HEADER
    view = unpack(bank, page)[2]
    keys = order["Flat" if arm == "flat" else "Joint"][: plan["width"]]
    for k, a, t, extra in lines(docs, meta, ids, keys, arm == "opening", plan["limit"]):
        pos, rendered = extra[:-1].split(" ", 1)
        assert page["rows"][int(pos) - 1][0] == k
        assert rendered.replace("␊", "\n").replace("␍", "\r") == t
        assert 0 < len(t) <= plan["limit"]
        view["a" + str(int(k[1:]) + 1)] = [(a, a + len(t), t)]
        text += extra
    return text, view


def run(s, notes, trace, out):
    verify(notes, out, "rank-seal.csv", "dialogue-links")
    folder = out / "contained"
    folder.mkdir()
    (folder / "pack").mkdir()
    (folder / "rank").symlink_to(out / "rank")
    (folder / "rank-seal.csv").symlink_to(out / "rank-seal.csv")
    files = []
    widths = Counter()
    for scope, _, _, bank, docs, records in stream(s, notes, trace, out):
        pages = {
            name: layout(bank, old, docs, meta, q, cap)
            for name, q, old, meta, cap in records
        }
        widths.update(p["limit"] for p in pages.values())
        path = folder / "pack" / (scope + ".json")
        path.write_text(json.dumps(pages, separators=(",", ":")))
        files.append(path)
    assert sum(widths.values()) == 2000
    save(
        folder / "widths.csv",
        [{"limit": k, "questions": v} for k, v in sorted(widths.items())],
    )
    save(
        folder / "seal.csv",
        [
            {"file": str(p.relative_to(folder)), "sha256": sha(p)}
            for p in [folder / "rank-seal.csv", *files]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
