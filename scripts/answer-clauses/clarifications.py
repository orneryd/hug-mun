"""Stress test follow-up extraction on every feasible fictional final history."""

import re
import sys
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations
from pathlib import Path

from action_windows_tracks import compare, worlds
from clauses import csv_rows
from measure import save
from witness import conflicts, domains, inputs, mask

from speech import analyze

PAIR = re.compile(r"\b(v[0-9]+) at 21:([0-5]\d)\b", re.IGNORECASE)
DIRECT = re.compile(r"For (r\d+), I observed (v\d+) at 21:([0-5]\d)\.", re.IGNORECASE)


def statement(subject, value):
    v, t = value
    return f"For {subject}, I observed {v} at 21:{t:02d}."


def tests(subject, actual, alternative):
    other = statement(subject, alternative)
    phrase = other.split("observed ")[1].rstrip(".")
    return {
        "verified_input": statement(subject, actual),
        "question": f"Did you mean {phrase}?",
        "deferral": f"I will check whether it was {phrase}.",
        "quote": f'The dispatcher said "{phrase}".',
        "correction": f"Correction: it was {phrase}.",
        "other_record": statement("r99", alternative),
        "uncertain": f"It was possibly {phrase}.",
        "false_direct": other,
    }


@cache
def extract(subject, text, method):
    if method == "strict":
        m = DIRECT.fullmatch(text)
        return (m[2].lower(), int(m[3])) if m and m[1].lower() == subject else None
    if method == "function":
        acts = analyze(f"Which vehicle and what time for {subject}?", text)
        text = " ".join(
            text[a.start : a.stop] for a in acts if a.kind in ("answer", "correct")
        )
    matches = PAIR.findall(text)
    return (matches[0][0].lower(), int(matches[0][1])) if len(matches) == 1 else None


def run(s, notes, prior, out):
    folder = out / "simulation"
    folder.mkdir()
    items, spec, roads, texts = inputs(notes, s / "repeated-events-v1/windows")
    for i, r in items.items():
        r["pattern"] = mask(r["pattern"], texts[i]["text"])
    bad = conflicts(items, roads, prior / "reports/vehiclesRun/vehicles/native", folder)
    cutoff = max(r["received"] for r in items.values())
    pool = domains(items, spec["anchors"], roads, cutoff)
    feasible = list(worlds(pool, bad, 0))
    assert len(feasible) == 180
    mapping = {items[i]["id"]: i for i in pool}
    plans = csv_rows(notes / "dialogue-links/contacts.csv")
    (selected,) = [
        r
        for r in plans
        if r["asked"] == "both"
        and int(r["cut"]) == cutoff
        and int(r["unresolved"]) == 0
    ]
    subjects = selected["example"].split()
    observations = [tuple(w[mapping[k]][:2] for k in subjects) for w in feasible]
    outcomes = [
        tuple(w[i][0] for i in pool)
        + tuple(compare(w[i][1], w[j][1]) for i, j in combinations(pool, 2))
        for w in feasible
    ]
    assert len(set(outcomes)) == 120

    @cache
    def evaluate(replies):
        kept = [
            j
            for j, v in enumerate(observations)
            if all(a is None or a == b for a, b in zip(replies, v, strict=True))
        ]
        return frozenset(outcomes[j] for j in kept)

    counts = defaultdict(Counter)
    for j, truth in enumerate(observations):
        true_texts = [statement(k, v) for k, v in zip(subjects, truth, strict=True)]
        for i, key in enumerate(subjects):
            # Prefer a wrong reply surviving the other four correct observations, if possible.
            changed = [
                h
                for h, x in enumerate(observations)
                if x[i] != truth[i] and outcomes[h] != outcomes[j]
            ]
            h = min(
                changed,
                key=lambda h: sum(
                    x != y for x, y in zip(observations[h], truth, strict=True)
                ),
            )
            for name, reply in tests(key, truth[i], observations[h][i]).items():
                if name == "verified_input" and i:
                    continue
                messages = true_texts.copy()
                messages[i] = reply
                assert (
                    sum(map(len, messages)) + sum(16 + len(r["text"]) for r in texts)
                    < 16000
                )
                for method in ("pattern", "function", "strict"):
                    values = tuple(
                        extract(k, t, method)
                        for k, t in zip(subjects, messages, strict=True)
                    )
                    result = evaluate(values)
                    counts[name, method].update(
                        cases=1,
                        admitted=int(values[i] is not None),
                        conflict=int(not result),
                        excluded=int(bool(result) and outcomes[j] not in result),
                        wrong_unique=int(
                            len(result) == 1 and outcomes[j] not in result
                        ),
                        right_unique=int(len(result) == 1 and outcomes[j] in result),
                        open=int(len(result) > 1),
                    )
    save(
        out / "simulated.csv",
        [{"scenario": k, "method": m, **v} for (k, m), v in sorted(counts.items())],
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
