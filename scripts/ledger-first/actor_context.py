"""Rank with provisional actors. All inputs are visible text or cached blind search ranks."""

import re
from collections import Counter

from role_match import compare, order
from role_match_boost import candidates
from role_match_parse import DENIAL, FUTURE
from timeline_axes import clean, index, keywords

STUDY = "temporal-actor-context"
METHODS = ("prior", "explicit", "question", "source", "both")
QUOTE = re.compile(r"""["“”‘’]|(?:^|\s)'""")
COMPETING = re.compile(r"\b(?:and|or|they|he|she|we|you|someone|it)\b", re.IGNORECASE)
FRAGMENT = re.compile(r"^[a-z]+(?:ed|ing)\b", re.IGNORECASE)


def transfer(current, context, same, earlier, checks, question=False):
    """Return only NEW proposals. No inherited actor may supply another transfer."""
    text, frames = current
    names = {a[0] for _, fs in context for a in fs if a[0]}
    known = any(f[0] for f in frames)
    clean_context = all(
        not (
            QUOTE.search(t)
            or COMPETING.search(t)
            or DENIAL.search(t)
            or FUTURE.search(t.replace("?", "") if question else t)
        )
        for t, _ in context
    )
    safe = bool(
        clean_context
        and len(frames) == 1
        and FRAGMENT.match(clean(text))
        and not (
            frames[0][5]
            or QUOTE.search(text)
            or COMPETING.search(text)
            or re.search(
                r"\b(?:planning|intending|expecting|trying|hoping|by)\b",
                text,
                re.IGNORECASE,
            )
        )
    )
    allowed = not known and same and earlier and safe and len(names) == 1
    checks.append(list(map(int, (known, same, earlier, safe, len(names), allowed))))
    return next(iter(names)) if allowed else ""


def supports(q, src, speaker, qhint, shint):
    for a in q:
        for b in src:
            actor = a[0] or qhint
            if not actor or actor != (b[0] or shint) or a[1] != b[1]:
                continue
            if not compare([actor, *a[1:]], [actor, *b[1:]], speaker)[1]:
                return True
    return False


def choose(mat, queries, parsed, frames, ranks, same, checks):
    bank = {int(k[1:]): v for k, v in mat.items()}
    idx = index(bank, {w for q in queries for w in keywords(q)})
    answers = {m: [] for m in METHODS}
    details = []
    cache = {}
    for i, text in enumerate(queries):
        q = parsed[text][1]
        original = queries[0]
        hint = (
            transfer(
                (text, q), [(original, parsed[original][1])], True, True, checks, True
            )
            if i
            else ""
        )
        scores = {m: {} for m in METHODS}
        counts = Counter()
        for addr, (base, prior) in candidates(text, *idx, ranks).items():
            t, j = addr
            src = frames[addr]
            if addr not in cache:
                lo, _, raw = bank[t][j]
                before = sorted((a, b, x) for a, b, x in bank[t] if b <= lo and a < lo)[
                    -2:
                ]
                cache[addr] = transfer(
                    (raw, parsed[raw][1]),
                    [(x, parsed[x][1]) for _, _, x in before],
                    True,
                    bool(before),
                    checks,
                )
            prop = cache[addr]
            counts["eligible"] += 1
            counts["inherited"] += int(bool(prop))
            for m in METHODS:
                bonus = m != "prior" and supports(
                    q,
                    src,
                    same,
                    hint if m in ("question", "both") else "",
                    prop if m in ("source", "both") else "",
                )
                counts[m] += int(bonus)
                scores[m][addr] = base + prior + 0.5 * int(bonus)
        for m in METHODS:
            answers[m].append(order(scores[m])[:3])
        details.append(
            dict(
                line=i,
                explicit_actor=int(any(f[0] for f in q)),
                hint=int(bool(hint)),
                eligible=counts["eligible"],
                inherited=counts["inherited"],
                **{m: counts[m] for m in METHODS[1:]},
                **{
                    "change_" + m: int(answers[m][-1][:1] != answers["prior"][-1][:1])
                    for m in METHODS[1:]
                },
            )
        )
    return answers, details
