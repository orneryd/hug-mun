"""One visible assertion opens a path to an unshown assertion in the same report."""

import hashlib
from collections import Counter, defaultdict

from packet import expense
from prewrite import encode
from source_inventory import arrangement
from timeline_axes import keywords

MODES = ("Flat", "Neighbor", "Shuffle", "Pair")


def offers(bank, links, rows, want, idf, priority):
    visible = defaultdict(set)
    for k, j, _, _ in rows:
        visible[k].add(j)
    result = {}
    weights = {}
    for k, indices in visible.items():
        best = None
        for j, i, kind, marked in links[k]:
            if (i in indices) == (j in indices):
                continue
            a, b = (i, j) if i in indices else (j, i)
            left, right = bank[k][a][2], bank[k][b][2]
            if max(len(left), len(right)) > 480:
                continue
            x, y = keywords(left), keywords(right)
            if not x or not y:
                continue
            shared = (x | y) & want
            hit = sum(idf.get(t, 1) for t in sorted(shared))
            quality = (hit + min(len(y), 8) / 8 + 0.5 * bool((y - x) & want)) / (
                1 + (len(left) + len(right)) / 320
            )
            key = (quality, -(j - i), -i)
            if best is None or key > best[0]:
                best = (key, a, b, kind, marked)
        if best is None:
            continue
        key, a, b, kind, marked = best
        available = [
            j
            for j, r in enumerate(bank[k])
            if j not in indices and 0 < len(r[2]) <= 480 and keywords(r[2])
        ]
        neighbor = min(available, key=lambda j: (abs(a - j), j))
        random_pick = min(
            available,
            key=lambda j: hashlib.sha256(f"20261220/{k}/{a}/{j}".encode()).digest(),
        )
        result[k] = (a, b, neighbor, random_pick, kind, marked)
        weights[k] = key[0]

    def order(scores):
        return {k: i for i, k in enumerate(sorted(result, key=lambda k: -scores[k]))}

    topical, dense = order(weights), order(priority)
    selected = sorted(
        result, key=lambda k: -(1 / (60 + topical[k]) + 1 / (60 + dense[k]))
    )[:60]
    return {k: result[k] for k in sorted(selected, key=lambda k: int(k[1:]))}


def select(execute, bank, choices, q, qvec, vector, *, evidence=None):
    # A local position is a source ordinal, never a real event time.
    chosen = {k: [] for k in MODES}
    stats = Counter()
    keys = list(choices)
    for start in range(0, len(keys), 10):
        block = keys[start : start + 10]
        coords = sorted(
            {(k, j) for k in block for j in choices[k][:4]},
            key=lambda z: (int(z[0][1:]), z[1]),
        )
        ids = {c: f"a{i}" for i, c in enumerate(coords, 1)}
        reverse = {i: c for c, i in ids.items()}
        reports = [
            {"ID": ids[k, j], "Text": bank[k][j][2], "Vector": vector(k), "Turn": t}
            for t, (k, j) in enumerate(coords, 1)
        ]

        def edges(index, block=block, ids=ids):
            result = []
            for k in block:
                a, b = choices[k][0], choices[k][index]
                result.append([ids[k, max(a, b)], ids[k, min(a, b)]])
            return result

        common = {"Query": q, "Vector": qvec, "Reports": reports, "Cut": len(reports)}
        if evidence is not None:
            annotations = {
                ids[k, j]: data for k, j in coords if (data := evidence(k, j))
            }
            common["Evidence"] = annotations
            stats["annotations"] += sum(map(len, annotations.values()))
        result = execute({**common, "Links": edges(1), "Adjacent": edges(2)})
        other = execute({**common, "Links": edges(3), "Adjacent": []})
        assert result["Flat"] == other["Flat"]
        stats["groups"] += 1
        stats["different_neighbor"] += sum(
            choices[k][1] != choices[k][2] for k in block
        )
        stats["different_shuffle"] += sum(choices[k][1] != choices[k][3] for k in block)
        for m, hits, idx in [
            ("Pair", result["Joint"], 1),
            ("Neighbor", result["Recent"], 2),
            ("Shuffle", other["Joint"], 3),
        ]:
            if not hits:
                continue
            k, x = reverse[hits[0]]
            g, y = reverse[hits[1]]
            assert g == k and x > y and {x, y} == {choices[k][0], choices[k][idx]}
            stats[m] += 1
            chosen[m].append((k, choices[k][0], choices[k][idx]))
        # Match the same proposed pairs, taking the first ranked endpoint without guidance.
        for hit in result["Flat"]:
            k, j = reverse[hit]
            if j in choices[k][:2]:
                chosen["Flat"].append((k, *choices[k][:2]))
                stats["Flat"] += 1
                break
    return chosen, stats


def pack(
    bank, rows, selected, want, idf, priority, limit=32000, conserve=False, *, retain=()
):
    # Protect every candidate anchor. Check a change on a copy before committing it.
    protected = {(k, j) for k, a, b in selected for j in (a, b)}
    protected.update(retain)
    existing = {(k, j): [k, j, lo, hi] for k, j, lo, hi in rows}
    count = Counter(k for k, j in existing)

    def grade(key):
        k, j, lo, hi = existing[key]
        words = keywords(bank[k][j][2][lo:hi])
        return (
            int(count[k] == 1),
            sum(idf.get(t, 1) for t in sorted(words & want)),
            priority[k],
            -(hi - lo),
        )

    removable = sorted([c for c in existing if c not in protected], key=grade)
    size = len(encode(bank, rows)[0])
    applied = []
    for k, a, b in selected:
        assert (k, a) in existing and (k, b) not in existing
        _, _, lo, hi = existing[k, a]
        left, right = len(bank[k][a][2]), len(bank[k][b][2])
        n = len(existing)
        cost = size + left - (hi - lo) + right + expense(n + 1) - expense(n)
        proposed = []
        avail = count.copy()
        for key in removable:
            if cost <= limit:
                break
            h = key[0]
            if key not in existing or (conserve and avail[h] == 1):
                continue
            _, _, x, y = existing[key]
            cost -= y - x + expense(n + 1) - expense(n)
            n -= 1
            avail[h] -= 1
            proposed.append(key)
        if cost > limit:
            continue
        for key in proposed:
            del existing[key]
        existing[k, a] = [k, a, 0, left]
        existing[k, b] = [k, b, 0, right]
        count = avail
        count[k] += 1
        size = cost
        applied.append((k, a, b))
    result = arrangement(list(existing.values()))
    assert len(encode(bank, result)[0]) == size <= limit
    if conserve:
        assert {r[0] for r in rows} <= {r[0] for r in result}
    return result, applied
