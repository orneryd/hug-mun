"""Check only the incumbent and one alternative. No rubric input."""

import re
import sys
from pathlib import Path

from activity_action import actor, related
from binding_rules import action
from claim_links import link, valid
from claim_links_luna import read
from clauses import csv_rows
from comparable import archive, literal, signature
from contradiction_trial import records
from measure import save, sha
from neighbor_trial import proof
from parallel_search import passage
from question_audit import proposals
from reader import digest, load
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
UNBOUND = PRONOUNS | {
    "i",
    "me",
    "my",
    "mine",
    "we",
    "our",
    "us",
    "you",
    "your",
    "yours",
    "myself",
    "ourselves",
}


def speaker(actor_text, text, identity):
    if actor_text not in {"i", "me", "my", "mine", "myself"} or not identity:
        return None
    if re.search(
        r"""["“”«»‘]|(?<!\w)'|'(?!\w)|\b(?:said|says|told|asked|wrote|reported|quoted|according to|repeating|relaying|heard)\b""",
        text,
        re.IGNORECASE,
    ):
        return None
    return identity


def verb(words, code):
    acts = literal(words, code, "action")
    if not acts:
        return ""
    return FAMILIES.get(acts[0], action(acts[0]))


def gate(old, j, same, who, compatible, direct, year):
    row = {
        "old": old,
        "candidate": j,
        "sameAction": same,
        "participant": who,
        "compatible": compatible,
        "direct": direct,
        "fullDate": year,
    }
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
        n: (text, words)
        for n, text, words, _ in proposals(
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
    diagnostics = []
    rows = []
    scoped = []
    last = None
    for n, scope, ctx, turns, bank in records(
        s, notes, base.joinpath("base", *(["prior"] * 6))
    ):
        if scope != last:
            rawturns = dict(
                load(s / "ledger-first-2026-12-17/inputs" / (scope + ".json"))
            )
            last = scope
        text, words = qs[n]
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
                same_user = False
                if j:
                    w = bank[j]
                    key = "source", digest(w.words)
                    c = codes[key].get("a", {})
                    src = signature(w.words, c)
                    assert w.turn in turns
                    user = (scope, "user")
                    asked = speaker(a, text, user)
                    same_user = bool(
                        asked
                        and asked
                        == speaker(actor(w.words, c), passage(rawturns[w.turn]), user)
                    )
                    same = bool(v and v == verb(w.words, c))
                    if not old and same:
                        other = actor(w.words, c)

                        def kind(x):
                            return (
                                "absent"
                                if not x
                                else "pronoun"
                                if UNBOUND.intersection(x.split())
                                else "other"
                            )

                        diagnostics.append(
                            {
                                "name": n,
                                "side": k,
                                "arm": name,
                                "query": kind(a),
                                "source": kind(other),
                                "equal": int(bool(a and a == other)),
                            }
                        )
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
                flags[1] = flags[1] or same_user
                item, result = gate(old, j, *flags)
                tests.append((item, result))
                scoped.append(
                    {
                        "name": n,
                        "side": k,
                        "arm": name,
                        "linked": int(same_user),
                        "picked": result[0],
                        "review": int(result[1]),
                    }
                )
    assert len(rows) == len(scoped) == 800
    save(out / "speaker.csv", scoped)
    save(
        out / "speaker-seal.csv",
        [{"file": "speaker.csv", "sha256": sha(out / "speaker.csv")}],
    )
    for r in csv_rows(notes / "temporal-agreement/reports.csv"):
        for cut in ("arrival", "final"):
            assert speaker("i", r["text"], None) is None
    # These reports have no named human participant or dated personal action.
    for r in csv_rows(out / "native-motion.csv"):
        for arm in ("native", "stage2"):
            item, decision = gate(0, int(r[arm]), False, False, False, False, False)
            assert decision == [0, False]
            tests.append((item, decision))
    assert proof("DialGate", [t for t, _ in tests]) == [x for _, x in tests]
    save(out / "participants.csv", diagnostics)
    save(out / "gate.csv", rows)
    save(out / "gate-seal.csv", [{"file": "gate.csv", "sha256": sha(out / "gate.csv")}])
    print(len(tests), "gate decisions matched Lean")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
