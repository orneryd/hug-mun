"""Ablation for unquoted phrases. No prior binding API on the resume operation."""

import csv
import sys
from pathlib import Path

from exercise import TODAY, prompts, reference, route, snapshot
from spans import prefer


def fresh():
    data = snapshot(TODAY)
    for i, (name, key) in enumerate(
        [
            ("copper bell", "e1"),
            ("bell", "e1"),
            ("bell", "e2"),
            ("silver bell", "e1"),
            ("silver bell", "e2"),
            ("copper bell tower", "e2"),
            ("bell tower", "e2"),
        ]
    ):
        alias = f"new{i}"
        data["Nodes"].append({"ID": alias, "Label": "Alias", "Props": {"term": name}})
        data["Edges"].append({"From": alias, "To": key, "Kind": "DENOTES", "Props": {}})
    cases = [
        ("current", "Where does copper bell stand today?"),
        ("alternate", "Tell me the present status of copper bell."),
        ("old", "On 2033-05-08, which state applied to copper bell?"),
        ("boundary", "What was true of copper bell on 2033-05-09?"),
        ("resolve", "What entity is meant by copper bell?"),
        ("evidence", "Cite the record backing the current state of copper bell."),
        ("ambiguous", "What is the status of bell?"),
        ("ambiguous", "Which entity is named silver bell?"),
        ("ambiguous", "What is the current status of copper bell and silver bell?"),
        ("ambiguous", "What is the current status of bell or copper bell?"),
        ("ambiguous", "What is the status of copper bell tower?"),
        ("ambiguous", "What is the status of copper bell or copper bell?"),
    ]
    return data, [(k, text, None, True) for k, text in cases]


def run(out):
    sys.path.insert(0, str(Path.cwd()))
    import mlx.core as mx
    from access_host import execute, fixture, phrases, resume, slots
    from access_train import features, predict

    rows = []
    with features("qat1kd") as encode:
        heads = {
            n: mx.load("results/access/" + n + "qat1kd.safetensors")
            for n in ("", "contrast-")
        }
        for stage, data, examples in [
            ("early", snapshot("2033-06-09"), prompts()),
            ("late", snapshot(TODAY), prompts()),
            ("fresh", *fresh()),
        ]:
            with fixture(data) as db:
                for num, (k, q, prior, allow) in enumerate(examples, 1):
                    if prior or (stage != "fresh" and '"' not in q):
                        continue
                    bare = q.replace('"', "")
                    expected = reference(k, stage != "early")
                    for n, head in heads.items():

                        def choose(text, head=head):
                            return predict(head, encode(text))

                        for arm in (
                            ("resume", "nested")
                            if stage == "fresh"
                            else ("direct", "resume", "supplied_resume", "nested")
                        ):
                            calls = []
                            candidates = []

                            def read(
                                operation,
                                calls=calls,
                                candidates=candidates,
                                arm=arm,
                                bare=bare,
                                **params,
                            ):
                                calls.append(operation)
                                rows = db(operation, **params)
                                if operation == "mentions":
                                    candidates.extend(sorted(rows))
                                    if arm == "nested":
                                        return prefer(rows, phrases(bare))
                                return rows

                            if arm == "direct":
                                trace = [choose(slots(bare)[0])]
                                result = execute(
                                    read, trace[0], bare, TODAY, allowed=allow
                                )
                            else:
                                selector = (
                                    choose
                                    if arm != "supplied_resume"
                                    else lambda _, name=k: route(name)
                                )
                                trace, result = resume(
                                    read, selector, bare, TODAY, allowed=allow
                                )
                            assert allow or not calls
                            rows.append(
                                {
                                    "stage": stage,
                                    "case": k,
                                    "number": num,
                                    "model": "contrast" if n else "baseline",
                                    "arm": arm,
                                    "alternatives": "/".join(
                                        t + "=" + key for t, key in candidates
                                    ),
                                    "steps": "/".join(trace),
                                    "calls": "/".join(calls),
                                    "expected": expected["result"],
                                    "result": result["result"],
                                    "exact": int(result == expected),
                                }
                            )
    with (out / "resume.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
