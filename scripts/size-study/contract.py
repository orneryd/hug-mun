"""Read-side decision over an authorized, complete slice of one relation."""

from collections import defaultdict, deque
from graphlib import TopologicalSorter, CycleError


def decide(rows, *, scope, predicate, subject, at, known, rule, complete, target=None):
    if rule not in {"one", "many", "strict_order"}:
        raise ValueError(rule)
    if rule == "strict_order" and not target:
        raise ValueError("target required")
    relevant = sorted(
        [
            dict(r)
            for r in rows
            if r["scope"] == scope
            and r["predicate"] == predicate
            and r["recorded"] <= known
            and (rule == "strict_order" or r["subject"] == subject)
        ],
        key=lambda r: r["id"],
    )
    context = dict(
        scope=scope,
        subject=subject,
        predicate=predicate,
        target=target,
        at=at,
        known=known,
        rule=rule,
        complete=complete,
    )

    def response(status, reason, ids=(), question=None, values=()):
        return dict(
            request=context,
            status=status,
            reason=reason,
            basis=sorted(ids),
            values=list(values),
            evidence=relevant,
            question=question,
        )

    def ask(status, reason, ids, prompt):
        return response(
            status, reason, ids, f"{subject} / {predicate} at {at}. " + prompt
        )

    if complete is not True:
        return ask("unknown", "incomplete", [], "Can you provide the missing records?")
    index = {r["id"]: r for r in relevant}
    if len(index) != len(relevant) or any(not i for i in index):
        return ask(
            "unknown",
            "duplicate_id",
            index,
            "Which assertion identifier belongs to each record?",
        )
    active = {}
    removed = set()
    uncertain = []
    for i, r in index.items():
        if not all(
            r[k] for k in ("document", "address", "quote", "subject", "object")
        ) or r["mode"] not in ("assert", "deny"):
            uncertain.append(i)
            continue
        if r["since"] is None or r["until"] is None:
            uncertain.append(i)
            continue
        if r["since"] >= r["until"]:
            return ask(
                "paradox",
                "invalid_interval",
                [i],
                f"Which boundary of {i} needs correction?",
            )
        if r["since"] <= at < r["until"]:
            active[i] = r
    for i, r in active.items():
        old = r["replaces"]
        if not old:
            continue
        if (
            old not in index
            or index[old]["subject"] != r["subject"]
            or index[old]["recorded"] >= r["recorded"]
        ):
            return ask(
                "unknown",
                "unverified_revision",
                [i],
                f"Which earlier claim does {i} correct?",
            )
        removed.add(old)
    current = {i: r for i, r in active.items() if i not in removed}
    yes, no = defaultdict(list), defaultdict(list)
    for i, r in current.items():
        (yes if r["mode"] == "assert" else no)[r["subject"], r["object"]].append(i)
    if rule == "strict_order":
        graph = TopologicalSorter()
        adj = defaultdict(list)
        for u, v in yes:
            graph.add(v, u)
            adj[u].append(v)
        try:
            graph.prepare()
        except CycleError as err:
            loop = err.args[1]
            ids = [i for a, b in zip(loop, loop[1:]) for i in yes[a, b]]
            return ask(
                "paradox",
                "cycle",
                ids,
                "Which ordering link in " + " → ".join(loop) + " should be corrected?",
            )

        def path(start, end):
            todo = deque([(start, [])])
            seen = {start}
            while todo:
                node, support = todo.popleft()
                for v in adj[node]:
                    if v in seen:
                        continue
                    ids = support + yes[node, v]
                    if v == end:
                        return ids
                    seen.add(v)
                    todo.append((v, ids))
            return []

        for (a, b), neg in no.items():
            support = path(a, b)
            if support:
                return ask(
                    "contradiction",
                    "denied_path",
                    support + neg,
                    f"Which account of the order of {a} and {b} should be revised?",
                )
        basis = path(subject, target)
        if basis and not uncertain:
            return response("supported", "path", basis, values=[target])
    else:
        conflict = set(yes) & set(no)
        if conflict or (rule == "one" and len(yes) > 1):
            ids = [i for group in yes.values() for i in group] + [
                i for key in conflict for i in no[key]
            ]
            return ask(
                "contradiction",
                "opposing_claims",
                ids,
                "Which account applies, or is a correction missing?",
            )
        if yes and not uncertain:
            return response(
                "supported",
                "direct",
                [i for group in yes.values() for i in group],
                values=sorted(v for _, v in yes),
            )
    if uncertain:
        return ask(
            "unknown",
            "incomplete_support",
            uncertain,
            "Can you verify the source, qualification and effective interval?",
        )
    return ask(
        "unknown",
        "no_positive_support",
        current,
        "What evidence establishes the requested relation?",
    )
