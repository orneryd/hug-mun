"""An untrusted selection can nominate an ID, never supply the answer value."""

from neighbor_trial import proof


def eligible(q, f):
    return bool(
        f["id"] > 0
        and q["scope"] > 0
        and q["scope"] == f["scope"]
        and q["role"] > 0
        and q["role"] == f["role"]
        and f["grounded"]
        and f["matched"]
        and f["checked"]
    )


def pool(q):
    return [f for f in q["facts"] if eligible(q, f)]


def choose(q):
    xs = pool(q)
    if len(xs) == 1 and xs[0]["id"] == q["lead"]:
        return xs[0]
    return None


def evaluate(t):
    x, y = choose(t["left"]), choose(t["right"])
    value = 0
    if (
        x
        and y
        and x["scope"] == y["scope"]
        and x["id"] != y["id"]
        and min(x["value"], y["value"]) > 0
        and max(x["role"], y["role"]) <= 5
    ):
        value = 1 + abs(x["value"] - y["value"])
    return [x["id"] if x else 0, y["id"] if y else 0, value]


def verify(trials):
    expected = [evaluate(t) for t in trials]
    assert expected == proof("AnswerGate", trials)
    return expected
