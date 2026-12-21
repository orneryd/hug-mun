"""Manual answer keys. A row tuple is (id, value, optional overrides)."""

from datetime import date, timedelta
import random, json


def panel():
    out = []

    def pair(question, subject, predicate, day, x, y, rule="one", target=None):
        n = len(out) // 2
        for j, (rows, action, basis, values, opts) in enumerate((x, y)):
            scope = f"p{n:02}"
            req = dict(
                scope=scope,
                subject=subject,
                predicate=predicate,
                rule=rule,
                at=day or 31,
                known=40,
                complete=True,
                **({} if not target else dict(target=target)),
            )
            req.update(opts)
            reports = []
            for i, obj, *kw in rows:
                r = dict(
                    id=i,
                    scope=scope,
                    subject=subject,
                    predicate=predicate,
                    object=obj,
                    since=1,
                    until=60,
                    mode="assert",
                    recorded=4,
                    replaces="",
                    document="log-" + str(n),
                    address="line-" + i,
                )
                if kw:
                    r.update(kw[0])
                r["quote"] = (
                    f"{r['subject']} {r['predicate']} {r['object']} ({r['mode']})"
                )
                reports.append(r)
            random.Random(471 + n).shuffle(reports)
            q = question.replace("@", f'"{subject}"').replace(
                "#", str(date(2031, 1, 1) + timedelta(days=req["at"] - 1))
            )
            out.append(
                dict(
                    question=q,
                    op="order" if target else ("at" if day else "now"),
                    request=req,
                    rows=reports,
                    key=[action, sorted(basis), sorted(values)],
                )
            )

    def k(rows, a, b="", *v, **opts):
        return rows, a, b, v, opts

    a = ("r", "clear")
    b = ("w", "held")
    same = ("w", "clear")
    plan = ("w", "held", dict(mode="intent"))
    deny = ("w", "clear", dict(mode="deny"))
    end = ("r", "clear", dict(until=14))
    nextday = ("w", "held", dict(since=14))
    fix = ("w", "held", dict(replaces="r", recorded=25))
    bad = ("w", "held", dict(since=21, until=14))
    late = ("w", "held", dict(recorded=50))
    diff = ("w", "held", dict(subject="Trellis"))
    pair(
        "Where does @ stand as we speak?",
        "Tern Gate",
        "state",
        0,
        k([a, same], "A", "rw", "clear"),
        k([a, plan], "B", "w"),
    )
    pair(
        "On # what was the standing of @?",
        "North Slip",
        "state",
        14,
        k([end, nextday], "A", "w", "held"),
        k([end], "B"),
    )
    pair(
        "Check the present disposition of @.",
        "Kestrel",
        "release",
        0,
        k([a, late], "A", "r", "clear"),
        k([a, late], "B", complete=False),
    )
    pair(
        "What was recorded as the condition of @ for #?",
        "Ferry 92",
        "condition",
        19,
        k([a, fix], "A", "w", "held"),
        k([fix], "B", "w"),
    )
    pair(
        "How is @ doing at the moment?",
        "Iron Reed",
        "clearance",
        0,
        k([a, diff], "A", "r", "clear"),
        k([a, b], "C", "rw"),
    )
    pair(
        "For # I need the status of @.",
        "Zinc Yard",
        "flag",
        16,
        k([a, fix], "A", "r", "clear", known=24),
        k([a, b], "C", "rw", known=24),
    )
    pair(
        "What is the current ruling for @?",
        "Relay 63",
        "ruling",
        0,
        k([a, same], "A", "rw", "clear"),
        k([a, deny], "C", "rw"),
    )
    pair(
        "Tell me how @ stood back on #.",
        "Clove",
        "label",
        15,
        k([a, b], "A", "rw", "clear", "held"),
        k([a, deny], "C", "rw"),
        rule="many",
    )
    pair(
        "Can I get the latest condition for @?",
        "Caldera",
        "phase",
        0,
        k([a, fix], "A", "w", "held"),
        k([a, bad], "D", "w"),
    )
    pair(
        "What was the state of @ on #?",
        "Delta Kiln",
        "stage",
        13,
        k([end, nextday], "A", "r", "clear"),
        k([end, ("w", "held", dict(since=14, until=14))], "D", "w"),
    )
    pair(
        "At this instant how would you describe @?",
        "Oxbow",
        "state",
        0,
        k([plan], "B", "w"),
        k([a, deny, ("u", *plan[1:])], "C", "rw"),
    )
    pair(
        "Report the mode @ was in on #.",
        "Porch 19",
        "mode",
        20,
        k([a, b], "B", complete=False),
        k([a, b], "C", "rw"),
    )
    pair(
        "What condition is @ in these days?",
        "Frost Arch",
        "state",
        0,
        k([bad], "B", complete=False),
        k([bad], "D", "w"),
    )
    pair(
        "Look up the disposition of @ for #.",
        "Paper Kite",
        "release",
        17,
        k([late], "B"),
        k([bad, late], "D", "w"),
    )
    pair(
        "Could you check the standing of @ now?",
        "Stone Basin",
        "flag",
        0,
        k([a, b, ("u", *plan[1:])], "C", "rw"),
        k([a, b, ("j", "parked", bad[2])], "D", "j"),
    )
    pair(
        "As things stood on #, what was the status of @?",
        "Glass Ford",
        "state",
        9,
        k([a, deny], "C", "rw"),
        k([a, deny, ("j", "ready", bad[2])], "D", "j"),
    )
    for ix, (start, goal, word) in enumerate(
        [
            ("unseal", "index", "Had @ happened before index?"),
            ("load", "weigh", "Can we place @ earlier than weigh?"),
            ("trim", "press", "Did @ precede press?"),
            ("ring", "cast", "Was @ ahead of cast in the sequence?"),
            ("order", "scan", "Did @ come before scan?"),
            ("seal", "cool", "Is there evidence that @ preceded cool?"),
            ("mark", "fold", "Was @ already over by the time fold began?"),
            ("dock", "sort", "Does the log establish that @ came earlier than sort?"),
        ]
    ):
        chain = [
            ("x", "u"),
            ("h", "v", dict(subject="u")),
            ("k", goal, dict(subject="v")),
        ]
        loop = ("q", start, dict(subject=goal))
        neg = ("f", goal, dict(mode="deny"))
        good = k(chain, "A", "xhk", goal)
        no = k(chain[1:], "B", "hk")
        opp = k(chain + [neg], "C", "xhkf")
        cycle = k(chain + [loop], "D", "xhkq")
        left, right = [
            (good, cycle),
            (good, k(chain + [loop, neg], "D", "xhkq")),
            (good, no),
            (good, opp),
            (no, opp),
            (k(chain + [loop], "B", complete=False), cycle),
            (opp, cycle),
            (k(chain + [neg], "B", complete=False), cycle),
        ][ix]
        pair(word, start, "earlier", 0, left, right, "strict_order", goal)
    return out


if __name__ == "__main__":
    for case in panel():
        print(json.dumps(case, sort_keys=True))
