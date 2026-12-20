"""Check only the incumbent and one alternative. No rubric input."""

import sys
from pathlib import Path

from activity_action import actor, related
from binding_rules import action
from claim_links import valid, link
from claim_links_luna import read
from clauses import csv_rows
from comparable import archive, literal, signature
from contradiction_trial import records
from measure import save, sha
from neighbor_trial import proof
from question_audit import proposals
from reader import digest
from whole_question import PRONOUNS

FAMILIES = {
    w: k
    for k, words in {
        "meet": "meet meets met meeting meetings",
        "join": "join joins joined joining",
        "attend": "attend attends attended attending attendance",
        "host": "host hosts hosted hosting",
        "organize": "organize organizes organized organizing organisation organization",
        "visit": "visit visits visited visiting",
        "arrive": "arrive arrives arrived arriving arrival",
        "leave": "leave leaves left leaving",
        "return": "return returns returned returning",
    }.items()
    for w in words.split()
}
UNBOUND = PRONOUNS | set(
    "i me my mine we our us you your yours myself ourselves".split()
)


def verb(words, code):
    acts = literal(words, code, "action")
    if not acts:
        return ""
    return FAMILIES.get(acts[0], action(acts[0]))


def gate(old, j, same, who, compatible, direct, year):
    row = dict(
        old=old,
        candidate=j,
        sameAction=same,
        participant=who,
        compatible=compatible,
        direct=direct,
        fullDate=year,
    )
    eligible = bool(j and same and who and compatible)
    return row, [
        old or (j if eligible else 0),
        bool(not old and eligible and direct and year),
    ]


def run(s, notes, base, lab):
    out = lab / "output"
    for seal in ("sealed.csv", "native-seal.csv"):
        assert sha(out / seal) == sha(notes / "temporal-attention-dials/results" / seal)
        for r in csv_rows(out / seal):
            assert sha(out / r["file"]) == r["sha256"]
    codes = archive(s, notes, notes / "temporal-comparable/proposals.csv")
    raw = read(s, notes)
    qs = {
        n: words
        for n, _, words, _ in proposals(
            s / "temporal-independent-v1/split/packets.json",
            notes / "temporal-actions/literal.csv",
        )
    }

    def table(file):
        return {
            (r["name"], r["side"]): r
            for r in csv_rows(file)
            if r.get("arm", "prior") == "prior"
        }

    prior = table(base / "output/decisions.csv")
    pooled = table(base / "output/rank.csv")
    native = table(out / "native.csv")
    tests = []
    rows = []
    for n, _, ctx, _, bank in records(
        s, notes, base.joinpath("base", *(["prior"] * 6))
    ):
        words = qs[n]
        for k in "ab":
            assert ctx == pooled[n, k]["context"] == native[n, k]["context"]
            old = int(prior[n, k]["uid"]) // 2
            wanted = int(prior[n, k]["wanted"])
            code = codes["question", digest(words)].get(k, {})
            q = signature(words, code)
            v = verb(words, code)
            a = actor(words, code)
            for name, j in (
                ("pooled", int(pooled[n, k]["pooled"])),
                ("stage2", int(native[n, k]["stage2"])),
            ):
                flags = [False] * 5
                if j:
                    w = bank[j]
                    key = "source", digest(w.words)
                    c = codes[key].get("a", {})
                    src = signature(w.words, c)
                    same = bool(v and v == verb(w.words, c))
                    participant = bool(
                        a
                        and not UNBOUND.intersection(a.split())
                        and a == actor(w.words, c)
                    )
                    ok = not related(q, src)[1] and all(
                        q[t] <= src[t] for t in ("theme", "person", "order")
                    )
                    claims = [
                        link(w.words, b, src["action"])
                        for b in raw[key].values()
                        if b["state"] != "absent"
                    ]
                    direct = (
                        not w.src["condition"]
                        and sum(valid(t) and t["claim"] == wanted for t in claims) == 1
                    )
                    flags = [
                        same,
                        participant,
                        ok,
                        direct,
                        bool(w.src["year"] and w.src["day"]),
                    ]
                item, decision = gate(old, j, *flags)
                tests.append((item, decision))
                rows.append(
                    dict(
                        name=n,
                        side=k,
                        arm=name,
                        **{key: int(x) for key, x in item.items()},
                        picked=decision[0],
                        review=int(decision[1]),
                    )
                )
    assert len(rows) == 800
    # These reports have no named human participant or dated personal action.
    for r in csv_rows(out / "native-motion.csv"):
        for arm in ("native", "stage2"):
            item, decision = gate(0, int(r[arm]), False, False, False, False, False)
            assert decision == [0, False]
            tests.append((item, decision))
    assert proof("DialGate", [t for t, _ in tests]) == [x for _, x in tests]
    save(out / "gate.csv", rows)
    save(out / "gate-seal.csv", [dict(file="gate.csv", sha256=sha(out / "gate.csv"))])
    print(len(tests), "gate decisions matched Lean")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
