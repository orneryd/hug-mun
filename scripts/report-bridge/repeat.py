"""Lossless exact line references. No semantic equivalences or model calls."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from clauses import csv_rows
from identity_slots_dates import verify
from measure import save, sha
from packet import bank_for, checks
from reader import load
from reading import HEADER, unpack_page
from source_inventory import arrangement

PREFIX = (
    "Cite by line number. "
    + "↩0007 means this source repeats the exact text of line 7. Count from the next line.\n"
)
MARK = "↩"
MODES = ("single", "flat", "Pair")


def encode(bank, rows, additional):
    literal = {}
    body = []
    refs = []
    assert rows == arrangement(rows) and len(rows) < 10000
    for n, (k, j, a, b) in enumerate(rows, 1):
        text = bank[k][j][2][a:b]
        assert (
            text and not text.startswith(MARK) and "␊" not in text and "␍" not in text
        )
        if k not in additional and len(text) > 5 and text in literal:
            body.append(f"{MARK}{literal[text]:04d}")
            refs.append(n)
        else:
            if k not in additional:
                literal.setdefault(text, n)
            body.append(text.replace("\n", "␊").replace("\r", "␍"))
    return PREFIX + "\n".join(body) + "\n", refs


def decode(body):
    assert body.startswith(PREFIX) and body.endswith("\n")
    lines = body[len(PREFIX) : -1].split("\n")
    for i, line in enumerate(lines):
        if line.startswith(MARK):
            assert len(line) == 5 and line[1:].isascii() and line[1:].isdigit()
            earlier = int(line[1:]) - 1
            assert 0 <= earlier < i and not lines[earlier].startswith(MARK)
            line = lines[earlier]
        yield line.replace("␊", "\n").replace("␍", "\r")


def unpack(bank, page):
    if isinstance(page, list) or page["mode"] != "repeat":
        return unpack_page(bank, page)
    rows = page["rows"]
    extra = set(page["new"])
    body, refs = encode(bank, rows, extra)
    assert len(body) <= 32000
    addresses = []
    view = defaultdict(list)
    for n, ((k, j, a, b), text) in enumerate(zip(rows, decode(body), strict=True), 1):
        start, end, raw, *_ = bank[k][j]
        assert text == raw[a:b] and 0 <= a < b <= end - start
        assert k not in extra or (n not in refs and a == 0 and b == len(raw))
        addresses.append([int(k[1:]), start + a, start + b])
        view[k].append((start + a, start + b, text))
    return len(body), addresses, dict(view)


def place(bank, rows, rec, method, limit=32000, initial=None):
    old = {k for k, j, a, b in rows}
    size, refcount, usual = initial or lengths(bank, rows)
    compressed = size < usual
    if not compressed:
        size = usual
        refcount = 0
    saved = usual - size
    extra = []
    added = []
    rank = rec["flat" if method == "flat" else "joint"]
    for i in rank:
        (u, _v), (k, j) = rec["pairs"][i]
        assert u in old and k not in old and k not in extra
        price = len(bank[k][j][2]) + 1
        if size + price <= limit:
            size += price
            extra.append(k)
            added.append([k, j, 0, price - 1])
    updated = arrangement(rows + added)
    assert size <= limit and [r for r in updated if r[0] in old] == rows
    if compressed:
        page = {"mode": "repeat", "rows": updated, "new": extra}
    else:
        page = {"mode": "lines", "rows": updated}
    return page, {
        "used": len(added),
        "chars": size,
        "references": refcount,
        "saved": saved,
    }


def lengths(bank, rows):
    body, refs = encode(bank, rows, set())
    return (
        len(body),
        len(refs),
        len(HEADER["lines"]) + sum(b - a + 1 for k, j, a, b in rows),
    )


def run(s, notes, parent):
    out = parent / "repeat"
    verify(notes, parent, "winners.csv", "report-bridge")
    verify(notes, parent, "seal.csv", "report-bridge")
    graphs, _ = checks(notes)
    (out / "pack").mkdir()
    stats = []
    files = []
    for f in csv_rows(parent / "winners.csv"):
        if not f["file"].endswith(".json"):
            continue
        path = parent / f["file"]
        bank = bank_for(s / "event-spans-v1", path.stem, graphs[path.stem])
        baseline = load(parent / "pack" / path.name)
        data = {}
        for key, entry in load(path).items():
            pages = {k: baseline[key][k] for k in ("linked", "source")}
            rows = pages["source"]["rows"]
            initial = lengths(bank, rows)
            row = {"name": key}
            for m in MODES:
                item = entry["single" if m == "single" else "multi"]
                page, metrics = place(bank, rows, item, m, initial=initial)
                pages[m] = page
                row.update({m + "_" + k: v for k, v in metrics.items()})
            stats.append(row)
            data[key] = pages
        p = out / "pack" / path.name
        p.write_text(json.dumps(data, separators=(",", ":")))
        files.append(p)
    assert len(files) == 100 and len(stats) == 2000
    save(out / "paths.csv", stats)
    verify(notes, parent, "vehicle-seal.csv", "report-bridge")
    bank = bank_for(s / "event-spans-v1", "fiction", graphs["fiction"])
    mapping = {
        r["id"]: "u" + str(i)
        for i, r in enumerate(csv_rows(notes / "temporal-agreement/reports.csv"), 1)
    }
    rows = csv_rows(parent / "leads.csv")
    eligible = [
        mapping[r["subject"]]
        for r in rows
        if r["stage"] == "arrival" and r["method"] == "Pair"
    ]
    check = []
    for r in rows:
        if r["method"] != "Pair":
            continue
        shown = eligible[: int(r["visible"])]
        full = arrangement(
            [[k, j, 0, len(x[2])] for k in shown for j, x in enumerate(bank[k])]
        )
        price, _n, usual = lengths(bank, full)
        assert usual == int(r["all_chars"]) and min(price, usual) <= 16000
        assert list(decode(encode(bank, full, set())[0])) == [
            bank[k][j][2] for k, j, a, b in full
        ]
        check.append(
            {
                "stage": r["stage"],
                "subject": r["subject"],
                "plain": usual,
                "reference": price,
                "selected": min(price, usual),
            }
        )
    assert len(check) == 36
    save(out / "fiction.csv", check)
    save(
        out / "seal.csv",
        [
            {"file": str(p.relative_to(out)), "sha256": sha(p)}
            for p in files + [out / "paths.csv", out / "fiction.csv"]
        ],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
