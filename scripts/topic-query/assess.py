"""Labels are opened here only after all retrieval has finished."""

import ast
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade import clocks
from measure import save
from reply_score import tables


def interval(sample):
    rng = np.random.default_rng(20261221)
    wins = np.zeros(5000)
    size = np.zeros(5000)
    for level in sorted({k.split("-")[0] for k in sample}):
        m = np.array([sample[k] for k in sorted(sample) if k.split("-")[0] == level])
        a = m[rng.integers(0, len(m), size=(5000, len(m)))].sum(axis=1)
        wins += a[:, 0]
        size += a[:, 1]
    assert size.min() > 0
    return np.percentile(wins / size * 100, [2.5, 97.5]).round(3)


def run(s, notes, out):
    native = tables(out, "native.jsonl")
    old = tables(s / "claim-anchors-v1/verified", "exchanges.jsonl")
    reads = tables(out, "ranked.jsonl")
    result = defaultdict(Counter)
    sample = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    audit = defaultdict(Counter)
    paired = []
    for scope, turns, labels in chats(s, True):
        index = defaultdict(list)
        sessions = {}
        sess = 0
        for j, t in enumerate(turns, 1):
            if t["role"] == "user":
                sess += int(bool(t.get("time_anchor")))
            addr = t["role"][0] + str(j)
            sessions[addr] = sess
            index[t["id"]].append(addr)
        corrected = json.loads(
            (s / "event-spans-v1/corrected" / scope / "rubrics.json").read_text()
        )
        tasks = [
            (c, q, q2)
            for c, qs in ast.literal_eval(labels).items()
            for q, q2 in zip(qs, corrected[c], strict=True)
        ]
        checked = json.loads((out / "input" / (scope + ".json")).read_text())[
            "questions"
        ]
        for i, ((cat, q, q2), raw, native_row, prior, read) in enumerate(
            zip(
                tasks,
                checked,
                native.pop(scope),
                old.pop(scope),
                reads.pop(scope),
                strict=True,
            ),
            1,
        ):
            assert q["question"] == q2["question"] == raw["text"] and q.get(
                "source_chat_ids"
            ) == q2.get("source_chat_ids")
            refs = q.get("source_chat_ids")
            status, _ = sources(refs, index)
            for key in ("all", cat):
                a = audit[key]
                a.update(
                    n=1,
                    format_change=int(read["format_change"]),
                    words=read["original_count"],
                    topic_words=read["term_count"],
                    mapped=int(status in ("valid", "nonuser")),
                )
                a["min_cosine"] = min(a.get("min_cosine", 1.0), read["cosine"])
            keep = set(prior["back"]) | set(read["wide"]["original"])
            for name, base, cap in [
                *[("follow", keep, n) for n in (64, 256, 1024)],
                ("guided", set(native_row["guided"]), 48),
                ("wide", set(prior["back"]), 24),
                ("wide", set(prior["back"]), 96),
                ("wide", set(prior["back"]), 256),
            ]:
                target = (
                    {index[x][0] for x in flatten(refs)}
                    if status == "valid" or (name != "guided" and status == "nonuser")
                    else set()
                )
                assert len(set(map(len, read[name].values()))) == 1
                n = cap if name == "guided" else 2 * cap
                basic = base.union(read[name]["original"][:n])
                reached = {sessions[t] for t in basic if t.startswith("u")}
                previous = bool(target) and target <= basic
                full = len(base) == (
                    len(turns)
                    if name != "guided"
                    else sum(x.startswith("u") for x in sessions)
                )
                for arm, ids in read[name].items():
                    chosen = base.union(ids[:n])
                    assert chosen <= sessions.keys() and len(chosen) == len(
                        basic
                    ) == len(base) + min(n, len(ids))
                    if name == "follow":
                        assert keep <= chosen and (full or len(chosen) < len(turns))
                    yes = bool(target) and target <= chosen
                    new = (target & chosen) - basic
                    lost = (target & basic) - chosen
                    unseen = {sessions[t] for t in new} - reached
                    missed_new = sum(sessions[t] in unseen for t in new)
                    if (
                        name == "wide"
                        and cap == 256
                        and arm == "both"
                        and target
                        and (new or lost)
                    ):
                        paired.append(
                            {
                                "scope": scope,
                                "position": i,
                                "category": cat,
                                "targets": len(target),
                                "gained": len(new),
                                "lost": len(lost),
                                "before": int(previous),
                                "after": int(yes),
                                "new_sessions": len(unseen),
                            }
                        )
                    for group in ("all", cat, scope.split("-")[0]):
                        key = (name, cap, group, arm)
                        result[key].update(
                            n=1,
                            eligible=int(bool(target)),
                            read=len(chosen),
                            prior_complete=int(bool(target) and target <= base),
                            added_hits=len((chosen - base) & target),
                            complete=int(yes),
                            won=int(yes and not previous),
                            lost=int(previous and not yes),
                            partial=int(bool(target) and not full),
                            partial_complete=int(yes and not full),
                            found=len(target & chosen),
                            targets=len(target),
                            gained=len(new),
                            displaced=len(lost),
                            new_session_hits=missed_new,
                            known_session_hits=len(new) - missed_new,
                        )
                        if group in ("all", "event_ordering") and arm in (
                            "both",
                            "local",
                            "smooth",
                        ):
                            x = sample[key][scope]
                            x[0] += int(yes) - int(previous)
                            x[1] += int(bool(target))
    assert not native and not old and not reads
    rows = []
    for k, r in sorted(result.items()):
        lo, hi = interval(sample[k]) if k in sample else ("", "")
        rows.append(
            dict(pool=k[0], cap=k[1], group=k[2], arm=k[3], **r, low_pp=lo, high_pp=hi)
        )
    save(out / "coverage.csv", rows)
    save(out / "questions.csv", [dict(group=k, **v) for k, v in sorted(audit.items())])
    save(out / "changes.csv", paired)
    clocks(notes, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
