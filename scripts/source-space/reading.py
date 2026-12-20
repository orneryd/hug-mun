"""Repack a fixed set of verified paths. No rubric access."""

import re
from collections import defaultdict

from packet import expense
from prewrite import encode, short
from prewrite_score import unpack
from source_inventory import arrangement
from timeline_axes import keywords

LIMIT = 32000
HEADER = {
    "fixed": "First two characters of each line are its source ID.\n",
    "lines": "Cite by line number, starting with 1 on the next line.\n",
}
CAUTION = re.compile(
    r"\d|\b(no|not|never|if|unless|maybe|might|may|possibly|perhaps|before|after|about|around|probably|roughly|approximately|could|would|should|planned|reportedly)\b|n['’]t",
    re.IGNORECASE,
)


def cost(mode, n):
    if mode == "usual":
        return expense(n)
    if mode == "fixed":
        assert n <= 36**2
    return len(HEADER[mode]) + n * (3 if mode == "fixed" else 1)


def print_page(bank, rows, mode, limit):
    if mode == "usual":
        body, view = encode(bank, rows)
        assert len(body) <= limit
        return body, view
    assert rows == arrangement(rows)
    billed = cost(mode, len(rows))
    lines = [HEADER[mode]]
    seen = set()
    for i, (k, j, a, b) in enumerate(rows):
        start, end, text, *_ = bank[k][j]
        assert (k, j) not in seen and 0 <= a < b <= len(text) == end - start
        seen.add((k, j))
        piece = text[a:b]
        assert "␊" not in piece and "␍" not in piece
        key = short(i).zfill(2) if mode == "fixed" else ""
        lines.append(key + piece.replace("\n", "␊").replace("\r", "␍") + "\n")
        billed += len(piece)
    body = "".join(lines)
    assert len(body) == billed <= limit
    # Decode the actual billed bytes before scoring against the private source map.
    view = defaultdict(list)
    legend, *records, tail = body.split("\n")
    assert legend + "\n" == HEADER[mode] and tail == ""
    for i, (line, (k, j, a, b)) in enumerate(zip(records, rows, strict=True)):
        if mode == "fixed":
            assert int(line[:2], 36) == i
            line = line[2:]
        piece = line.replace("␊", "\n").replace("␍", "\r")
        start, _, text, *_ = bank[k][j]
        assert piece == text[a:b]
        view[k].append((start + a, start + b, piece))
    return body, dict(view)


def unpack_page(bank, page):
    if isinstance(page, list):
        return unpack(bank, page)
    body, view = print_page(bank, page["rows"], page["mode"], LIMIT)
    return (
        len(body),
        [[int(k[1:]), a, b] for k, parts in view.items() for a, b, _ in parts],
        view,
    )


def margins(bank, obs, existing, protected, want):
    candidates = []
    for (k, j), row in existing.items():
        a, b = row[2:]
        _, _, raw, _, flag, *_ = bank[k][j]
        if (k, j) in protected or b - a == len(raw) or b - a <= 12 or flag or obs[k][j]:
            continue
        text = raw[a:b]
        if CAUTION.search(text) or keywords(text) & want:
            continue
        floor = max(12, (2 * len(text) + 2) // 3)
        cuts = []
        for m in re.finditer(r"\s+", text):
            if m.start() >= floor and m.start() > 0:
                cuts.append((a, a + m.start()))
            if len(text) - m.end() >= floor:
                cuts.append((a + m.end(), b))
        if cuts:
            lo, hi = min(cuts, key=lambda p: (p[1] - p[0], p[0]))
            if raw[lo:hi].strip():
                candidates.append((b - a - (hi - lo), k, j, lo, hi))
    return sorted(candidates, reverse=True)


def repack(bank, obs, rows, winners, q, mode, limit=LIMIT):
    existing = {(k, j): row for row in rows for k, j, _, _ in [row]}
    assert len(existing) == len(rows)
    protected = {(k, j) for k, a, b in winners for j in (a, b)}
    trim = mode == "trim"
    layout = "usual" if trim else mode
    n = len(existing)
    size = sum(b - a for _, _, a, b in rows) + cost(layout, n)
    pending = []
    for k, a, b in winners:
        assert (k, a) in existing
        _, _, lo, hi = existing[k, a]
        x, y = len(bank[k][a][2]), len(bank[k][b][2])
        if (k, b) in existing:
            assert (lo, hi) == (0, x) and existing[k, b][2:] == [0, y]
            continue
        pending.append((k, a, b, x, y, x - (hi - lo) + y))
    spare = (
        margins(bank, obs, existing, protected, keywords(q)) if trim and pending else []
    )
    saved = added = changed = 0
    for k, a, b, x, y, delta in pending:
        price = size + delta + cost(layout, n + 1) - cost(layout, n)
        take = 0
        while price > limit and take < len(spare):
            price -= spare[take][0]
            take += 1
        if price > limit:
            continue
        for credit, source, j, lo, hi in spare[:take]:
            existing[source, j] = [source, j, lo, hi]
            saved += credit
            changed += 1
        del spare[:take]
        existing[k, a] = [k, a, 0, x]
        existing[k, b] = [k, b, 0, y]
        n += 1
        size = price
        added += 1
    result = arrangement(list(existing.values()))
    body, _ = print_page(bank, result, layout, limit)
    assert len(body) == size and len(result) == len(rows) + added
    for k, j, lo, hi in rows:
        start, end = existing[k, j][2:]
        if start > lo or end < hi:
            raw = bank[k][j][2]
            assert trim and (k, j) not in protected and hi - lo < len(raw)
            assert (
                not obs[k][j] and not bank[k][j][4] and not CAUTION.search(raw[lo:hi])
            )
            assert not keywords(raw[lo:hi]) & keywords(q)
            assert lo <= start < end <= hi and end - start >= 12
    page = result if layout == "usual" else {"mode": layout, "rows": result}
    return page, {
        "offered": len(pending),
        "used": added,
        "chars": size,
        "trimmed": changed,
        "saved": saved,
        "label_saving": expense(len(rows)) - cost(layout, len(rows)),
    }
