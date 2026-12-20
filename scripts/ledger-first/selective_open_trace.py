"""Reference-side audit on already locked choices. No assignments are fed back."""

from collections import Counter

from joint_assignment import greedy
from measure import save
from timeline_axes import clean, keywords

STEPS = (
    "first",
    "three",
    "neighbors",
    "pooled",
    "packet",
    "assertions",
    "turns",
    "indexed",
    "missing",
)


def supports(group, wanted, current, proposal=None):
    valid = {
        k
        for k, values in current.items()
        if any(
            len(words & wanted) >= 2
            and (proposal is None or len(words & proposal) >= 2)
            for words in values
        )
    }
    return any(bool(option) and valid.issuperset(option) for option in group)


def trace(name, width, method, material, ptr, bank, picks, groups, ref, draft, bits):
    if len(groups) != len(ref):
        return
    n = len(ref)
    assert len(picks) == len(draft) and len(bits) == n * len(draft)
    pairs = greedy(
        [[j for j in range(n) if bits[i * n + j] == "1"] for i in range(len(picks))]
    )
    for i, j in pairs.items():
        group = groups[j]
        terms = keywords(ref[j])
        proposal = keywords(clean(draft[i]))
        keys = {k for option in group for k in option}

        def selected(indices, limit=3, keys=keys):
            answers = {k: [] for k in keys}
            for pos in indices:
                for t, slot in picks[pos][:limit]:
                    k = f"u{t}"
                    if k in keys:
                        answers[k].append(keywords(material[k][slot][2]))
            return answers

        pools = [
            selected([i], 1),
            selected([i]),
            selected(range(max(0, i - 1), min(len(picks), i + 2))),
            selected(range(len(picks))),
            {k: [keywords(x[2]) for x in material[k]] for k in keys & material.keys()},
            {
                k: [keywords(bank[k][z][2]) for z, _, _ in ptr[k]]
                for k in keys & ptr.keys()
            },
            {k: [keywords(x[2]) for x in bank[k]] for k in keys & ptr.keys()},
            {k: [keywords(x[2]) for x in bank[k]] for k in keys & bank.keys()},
        ]
        stage = next(
            (
                key
                for key, pool in zip(STEPS[:-1], pools, strict=True)
                if supports(group, terms, pool)
            ),
            "missing",
        )
        yield {
            "name": name,
            "width": width,
            "method": method,
            "line": i,
            "target": j,
            "stage": stage,
            "one_turn": int(any(len(set(o)) == 1 for o in group)),
            "visible": int(supports(group, terms, pools[4])),
            "selectable": int(supports(group, terms, pools[4], proposal)),
            "two_shared": int(len(terms & proposal) >= 2),
        }


def summarize(rows, out):
    assert len(rows) == 2480
    save(out / "trace.csv", rows)
    totals = []
    for n, m in sorted({(r["width"], r["method"]) for r in rows}):
        part = [r for r in rows if r["width"] == n and r["method"] == m]
        counts = Counter(r["stage"] for r in part)
        assert len(part) == 310
        totals.append(
            dict(
                width=n,
                method=m,
                **{k: counts[k] for k in STEPS},
                **{
                    k: sum(r[k] for r in part)
                    for k in ("one_turn", "visible", "selectable", "two_shared")
                },
            )
        )
    save(out / "stages.csv", totals)
