"""Join citations only to sealed matrices. Paired changes use the speaker control."""

import ast
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import continue_paths
import grade_paths
import numpy as np
from dialogue_pack import chats
from dual_pack import flatten, sources
from grade_cursor import bootstrap
from inventory import addresses
from measure import save
from selection import ARMS, CONTROLS


def run(
    s,
    w,
    out,
    *,
    arms=ARMS,
    controls=CONTROLS,
    primary="exchange",
    compare=("no_vote", "single"),
):
    continue_paths.POLICIES = controls + arms
    grade_paths.run(s, out, out)
    for file in ("coverage.csv", "delivery.csv"):

        def retained(f):
            return sorted(
                tuple(v.values()) for v in csv.DictReader(f) if v["arm"] in controls
            )

        with (w / file).open() as old, (out / file).open() as new:
            assert retained(old) == retained(new)
    counts = defaultdict(Counter)
    hist = defaultdict(Counter)
    for scope, ts, meta in chats(s, True):
        ix, docs = addresses(ts)
        questions = [q for qs in ast.literal_eval(meta).values() for q in qs]
        pos = {k: j for j, k in enumerate(docs)}
        with np.load(out / "depth" / (scope + ".npz")) as z:
            data = dict(z)
        assert data["ids"].tolist() == list(docs)
        reply = np.array([docs[k]["role"] == "assistant" for k in docs])
        for i, q in enumerate(questions):
            raw = q.get("source_chat_ids")
            status, _ = sources(raw, ix)
            if status not in ("valid", "nonuser") or not flatten(raw):
                continue
            need = [pos[ix[x][0]] for x in set(flatten(raw))]
            roles = reply[need]
            ctl = data["conditional"][i, need] <= 5
            for arm in arms:
                got = data[arm][i, need] <= 5
                held = data[arm + "held"][i, need]
                assert np.all(got[held])
                gain = int(got.all()) - int(ctl.all())
                hist[scope]["full", arm, "conditional"] += gain
                if arm in compare:
                    hist[scope]["full", primary, arm] += int(
                        (data[primary][i, need] <= 5).all()
                    ) - int(got.all())
                extra = got & ~ctl
                lost = ctl & ~got
                counts[arm].update(
                    scored=1,
                    won=int(gain > 0),
                    lost=int(gain < 0),
                    won_with_reply=int(gain > 0 and roles.any()),
                    lost_with_reply=int(gain < 0 and roles.any()),
                    added_replies=int(sum(extra & roles)),
                    lost_replies=int(sum(lost & roles)),
                    added_reports=int(sum(extra & ~roles)),
                    lost_reports=int(sum(lost & ~roles)),
                    reserved_gains=int(sum(held & extra)),
                    orig_missed_replies=int(sum(roles & ~ctl)),
                )
    assert all(
        c["scored"] == 1733 and c["orig_missed_replies"] == 1485
        for c in counts.values()
    )
    save(out / "comparison.csv", [dict(arm=k, **v) for k, v in counts.items()])
    dest = out / "relative"
    dest.mkdir()
    bootstrap(hist, dest)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
