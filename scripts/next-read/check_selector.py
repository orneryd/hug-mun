"""One pass on immutable selectors. The caller owns masking and the small graph."""

import csv
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "word-bridges"))
from exercise import TODAY, prompts, reference, route, snapshot
from resume_check import fresh
from spans import prefer

STATUS = [
    'What state is logged for "night sail" these days?',
    'Give the latest status for "night sail" in one word.',
    'If I open "night sail" now, what status should I see?',
    'As of today, what is the condition of "night sail"?',
    'Has a current state been listed for "night sail"? If so, which one?',
    'Look at "night sail" and return its present state.',
    'I need the current value in the status field for "night sail".',
    'What is "night sail" marked as at the moment?',
    'From the records, give just the current status for "night sail".',
    'What does the report list as the current state of "night sail"?',
    'Read me the latest state for "night sail" only.',
    'Which status is in effect for "night sail" today?',
]
SOURCE = [
    'Which passage supports the current state of "night sail"?',
    'Can you quote the source for the status of "night sail"?',
    'What exact words back the current status of "night sail"?',
    'What line justifies the present status of "night sail"?',
    'Show the source text behind the current state of "night sail".',
    'Where did the latest status of "night sail" come from?',
    'What was written to substantiate the status of "night sail"?',
    'What does the evidence actually say about the current state of "night sail"?',
    'Give me the citation for the status of "night sail".',
    'Which record backs up the present state of "night sail"?',
    'I want the original wording behind the latest status for "night sail".',
    'Please return the supporting sentence for the current state of "night sail".',
]


def cases(stage):
    late = stage != "earlier"
    if stage == "nested":
        data, examples = fresh()
        return data, [
            ("mixed", i, route(name), q, None, ok, True, reference(name, True))
            for i, (name, q, _, ok) in enumerate(examples)
        ]
    rows = []
    for i, (name, q, prior, ok) in enumerate(prompts()):
        rows.append(
            ("quoted", i, route(name), q, prior, ok, False, reference(name, late))
        )
        if '"' in q:
            rows.append(
                (
                    "unquoted",
                    i,
                    route(name),
                    q.replace('"', ""),
                    prior,
                    ok,
                    True,
                    reference(name, late),
                )
            )
    for name, qs in [("current", STATUS), ("evidence", SOURCE)]:
        for i, q in enumerate(qs):
            rows.append(
                (name, i, route(name), q, None, True, False, reference(name, late))
            )
    return snapshot(TODAY if late else "2033-06-09"), rows


def run(dest):
    import mlx.core as mx

    sys.path.insert(0, str(Path.cwd()))
    from access_host import execute, fixture, phrases, resume, slots
    from access_train import features, predict
    from scope_trial import constrain
    from transfer import CASES, EXPECTED

    results = defaultdict(list)
    with features("qat1kd") as encode:
        vector = lru_cache(maxsize=512)(encode)
        heads = {
            n: mx.load("results/access/" + prefix + "qat1kd.safetensors")
            for n, prefix in [
                ("initial", ""),
                ("contrast", "contrast-"),
                ("output", "output-"),
            ]
        }
        heads["scoped"] = heads["output"]
        for stage in ("earlier", "later", "nested", "transfer"):
            if stage == "transfer":
                data = snapshot(TODAY)
                data["Edges"].append(
                    {"From": "e1", "To": "e3", "Kind": "RELATED", "Props": {}}
                )
                batch = [
                    ("transfer", i, op, q, None, True, False, EXPECTED[op])
                    for op, qs in CASES.items()
                    for i, q in enumerate(qs)
                ]
            else:
                data, batch = cases(stage)
            with fixture(data) as db:
                for panel, i, op, q, prior, allowed, nested, want in batch:
                    for model, head in heads.items():

                        def select(text, head=head, model=model):
                            choice = predict(head, vector(text))
                            return (
                                constrain(text, choice) if model == "scoped" else choice
                            )

                        for toggle in (False, True):
                            calls = []

                            def read(operation, q=q, calls=calls, **params):
                                calls.append(operation)
                                rows = db(operation, **params)
                                if operation == "mentions":
                                    return prefer(rows, phrases(q))
                                return rows

                            if nested:
                                trace, answer = resume(
                                    read,
                                    select,
                                    q,
                                    TODAY,
                                    allowed=allowed,
                                    indirect=toggle,
                                )
                            else:
                                trace = [select(slots(q)[0])]
                                answer = execute(
                                    read,
                                    trace[0],
                                    q,
                                    TODAY,
                                    prior=prior,
                                    allowed=allowed,
                                    indirect=toggle,
                                )
                            assert allowed or (
                                not calls and answer == {"result": "blocked"}
                            )
                            results[panel, i, op, model, toggle].append(
                                (
                                    trace[-1] if trace else "denied",
                                    answer["result"],
                                    answer == want,
                                )
                            )
    totals = defaultdict(Counter)
    mistakes = Counter()
    for (panel, i, op, model, toggle), observations in results.items():
        assert len(observations) == (1 if panel in ("mixed", "transfer") else 2)
        exact = all(o[2] for o in observations)
        assert len({o[0] for o in observations}) == 1
        chosen = observations[0][0]
        outcomes = {o[1] for o in observations}
        totals[panel, model, toggle].update(
            n=1,
            exact=int(exact),
            returned_history=int("history" in outcomes),
            returned_evidence=int("evidence" in outcomes),
            clarify=int("clarify" in outcomes),
        )
        if not exact:
            mistakes[panel, op, model, toggle, chosen, "/".join(sorted(outcomes))] += 1
    for name, fields, rows in [
        (
            "selectors",
            [
                "panel",
                "model",
                "indirect",
                "n",
                "exact",
                "returned_history",
                "returned_evidence",
                "clarify",
            ],
            [(*key, *counts.values()) for key, counts in totals.items()],
        ),
        (
            "errors",
            [
                "panel",
                "expected_operation",
                "model",
                "indirect",
                "selected",
                "returned",
                "count",
            ],
            [(*key, count) for key, count in mistakes.items()],
        ),
    ]:
        with (dest / (name + ".csv")).open("w") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(fields)
            w.writerows(rows)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
