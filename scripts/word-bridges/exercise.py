"""External read-only contract test. Execute in a private copy of the assistant repo."""

import csv
import json
import sys
from datetime import date
from pathlib import Path

TODAY = "2033-06-15"
FIRST = "2033-01-01"
END = "2034-01-01"
CHANGE = "2033-05-09"
RECORDED = "2033-06-10"
ALIAS = "marble kite"


def ledger():
    return [
        ("c1", "e1", FIRST, END, "inspected", "s1", "2033-01-02", None),
        ("c2", "e2", FIRST, END, "waiting", "s2", "2033-01-03", None),
        ("c3", "e3", FIRST, END, "ready", "s3", "2033-01-03", None),
        ("c4", "e3", FIRST, END, "missing", "s4", "2033-01-03", None),
        ("c5", "e4", FIRST, END, "held", None, "2033-01-03", None),
        ("c6", "e1", CHANGE, END, "released", "s6", RECORDED, "c1"),
    ]


def snapshot(when):
    nodes = []
    edges = []

    def node(key, label, **props):
        nodes.append({"ID": key, "Label": label, "Props": {"key": key, **props}})

    def edge(a, b, kind, **props):
        edges.append({"From": a, "To": b, "Kind": kind, "Props": props})

    node("tag", "Marker", term="handover", day=CHANGE)
    for i, title in enumerate(
        ["Mauve parcel", "Ivory parcel", "Tin parcel", "Slate parcel"], 1
    ):
        key = f"e{i}"
        node(key, "Entity", title=title, content=title, kind="parcel")
    edge("e1", "tag", "MARKS")
    for i, (term, entity) in enumerate(
        [
            (ALIAS, "e1"),
            ("night sail", "e1"),
            ("kite", "e1"),
            ("kite", "e2"),
            ("tin finch", "e3"),
            ("slate finch", "e4"),
            ("white spice", "e2"),
        ]
    ):
        node(f"a{i}", "Alias", term=term)
        edge(f"a{i}", entity, "DENOTES")
    prior = {}
    # Explicit supersession is supplied by this synthetic fixture. Claims sharing
    # a subject otherwise coexist. Rebuild at a receipt cutoff, never rewrite input.
    visible = [
        r for r in ledger() if date.fromisoformat(r[6]) <= date.fromisoformat(when)
    ]
    closed = {}
    for key, entity, start, stop, value, source, received, sup in visible:
        if sup:
            (original,) = [r for r in visible if r[0] == sup]
            if not (
                original[1] == entity
                and original[2] < start < original[3] == stop
                and original[6] < received
                and sup not in closed
            ):
                raise ValueError("invalid synthetic correction")
            closed[sup] = start
    for key, entity, start, stop, value, source, received, sup in sorted(
        visible, key=lambda r: (r[1], r[2], r[0])
    ):
        stop = closed.get(key, stop)
        node(
            key,
            "Claim",
            since=start,
            until=stop,
            state=value,
            title=key,
            content="observation " + value,
            received=received,
        )
        node("l" + key, "Lane")
        for a, b in [(entity, "l" + key), ("l" + key, key)]:
            edge(a, b, "TRACK", validFrom=start, validTo=stop)
        edge(prior.get(entity, entity), key, "NEXT" if entity in prior else "START")
        prior[entity] = key
        if sup:
            edge(key, sup, "CORRECTS", recorded=received, effective=start)
        if source:
            node(source, "Evidence", content="Recorded " + value)
            edge(key, source, "SUPPORTED_BY")
    return {"Nodes": nodes, "Edges": edges}


def prompts():
    return [
        ("current", 'What state is "marble kite" in right now?', None, True),
        ("alternate", 'What is the current status of "night sail"?', None, True),
        ("neighbor", 'What is the current status of "white spice"?', None, True),
        ("old", 'What was the status of "marble kite" on 2033-05-08?', None, True),
        ("boundary", 'What was the status of "night sail" on 2033-05-09?', None, True),
        (
            "before",
            'What was the state of "marble kite" before "handover"?',
            None,
            True,
        ),
        ("after", 'What was the state of "night sail" after "handover"?', None, True),
        ("pronoun", "What is its current status?", ALIAS, True),
        ("missing_prior", "What is its current status?", None, True),
        ("unknown", 'What is the current status of "dawn sail"?', None, True),
        ("ambiguous", 'What is the current status of "kite"?', None, True),
        ("conflict", 'What is the current status of "tin finch"?', None, True),
        ("unsupported", 'What is the current status of "slate finch"?', None, True),
        ("denied", 'What is the current status of "night sail"?', None, False),
        ("resolve", 'Which entity does "night sail" refer to?', None, True),
        ("evidence", 'What evidence supports the status of "marble kite"?', None, True),
    ]


def reference(name, late):
    other = {
        "missing_prior": {"result": "clarify"},
        "unknown": {"result": "unknown"},
        "ambiguous": {"result": "ambiguous"},
        "conflict": {"result": "conflict", "claims": ["c3", "c4"]},
        "unsupported": {"result": "unverified"},
        "denied": {"result": "blocked"},
        "resolve": {"result": "resolve", "key": "e1", "title": "Mauve parcel"},
    }
    if name in other:
        return other[name]
    day = {
        "old": "2033-05-08",
        "before": "2033-05-08",
        "boundary": CHANGE,
        "after": "2033-05-10",
    }.get(name, TODAY)
    key, claim, source, value = (
        ("e2", "c2", "s2", "waiting")
        if name == "neighbor"
        else ("e1", "c6", "s6", "released")
        if late and day >= CHANGE
        else ("e1", "c1", "s1", "inspected")
    )
    return {
        "result": "evidence" if name == "evidence" else "status",
        "key": key,
        "day": day,
        "claim": claim,
        "source": source,
        "value": "Recorded " + value if name == "evidence" else value,
    }


def route(name):
    return {
        "old": "at",
        "boundary": "at",
        "before": "before",
        "after": "after",
        "resolve": "resolve",
        "evidence": "evidence",
    }.get(name, "now")


def run(out, head_name="qat1kd"):
    sys.path.insert(0, str(Path.cwd()))
    import mlx.core as mx
    from access_host import execute, fixture, slots
    from access_train import features, predict

    head = mx.load(f"results/access/{head_name}.safetensors")
    with features("qat1kd") as encode:
        chosen = {
            name: predict(head, encode(slots(q)[0])) for name, q, _, _ in prompts()
        }
    (out / "operations.json").write_text(json.dumps(chosen, sort_keys=True))
    outcomes = []
    for stage, cut in [("earlier", "2033-06-09"), ("later", TODAY)]:
        data = snapshot(cut)
        with fixture(data) as db:
            for name, q, prior, allowed in prompts():
                for arm, op in [("supplied", route(name)), ("frozen", chosen[name])]:
                    calls = []

                    def read(operation, calls=calls, **params):
                        calls.append(operation)
                        return db(operation, **params)

                    row = execute(read, op, q, TODAY, prior=prior, allowed=allowed)
                    assert allowed or not calls
                    want = reference(name, stage == "later")
                    outcomes.append(
                        {
                            "stage": stage,
                            "case": name,
                            "arm": arm,
                            "operation": op,
                            "selected": int(op == route(name)),
                            "expected": want["result"],
                            "result": row["result"],
                            "exact": int(row == want),
                            "calls": len(calls),
                            "returned": json.dumps(row, sort_keys=True),
                        }
                    )
    with (out / "access.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(outcomes[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(outcomes)


if __name__ == "__main__":
    run(Path(sys.argv[1]), *sys.argv[2:])
