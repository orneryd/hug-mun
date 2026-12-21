"""Budgeted continuation over a checked native stream. No grading inputs."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from dialogue_pack import chats
from measure import save
from preference import stream
from read_review import snapshot
from reply_paths import baseline, ranked

CONTROLS = ("reports", "ordinary", "guided", "conditional")
ARMS = ("chronological", "guided_cursor", "next_gap", "episode")


def run(s, t, out):
    dest = out / "depth"
    dest.mkdir()
    counts = Counter()
    for scope, ts, _ in chats(s, False):
        r, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        name = scope + ".json"
        timeline = json.loads((out / "native" / name).read_text())
        assert timeline == list(docs)
        walks = json.loads((out / "walks" / name).read_text())
        pairs = dict(walks["pairs"])
        assert pairs == {v: k for k, v in parents.items()}
        pos = {k: j for j, k in enumerate(timeline)}
        fn = scope + ".npz"
        with np.load(t / "c/depth" / fn) as z:
            assert z["ids"].tolist() == timeline
            data = {k: z[k] for a in CONTROLS for k in (a, a + "cost")}
        with np.load(s / "distinct-evidence-v1/replay/orders" / fn) as z:
            seqs = z["mention"]
        local = np.zeros_like(data["reports"], dtype=bool)
        for a in ARMS:
            data[a] = data["reports"].copy()
            data[a + "cost"] = data["reportscost"].copy()
        counts.update(
            scopes=1, rows=len(timeline), full_stream_bytes=sum(fees.values())
        )
        for i, (w, seq) in enumerate(zip(walks["reads"], seqs, strict=True)):
            d = data["reports"][i]
            shown = {timeline[j] for j in np.flatnonzero(d <= 4)}
            zero = {timeline[j] for j in np.flatnonzero(d == 0)}
            ids = [r.keys[j] for j in seq]
            plain = ranked(baseline(ids, pairs, fees, zero), set())
            guided = set(w["guided"])
            assert guided <= pos.keys() and shown <= pos.keys()
            # After a guided response, prioritize the immediately following
            # report. Resume ordinary ranked selection for the remaining space.
            after = {
                timeline[pos[k] + 1] for k in guided if pos[k] + 1 < len(timeline)
            } - shown
            counts.update(
                questions=1,
                empty_guided=int(not guided),
                no_next=int(not after),
                no_pending_guided=int(not guided - shown),
            )
            # Exploratory arm. The first guided hit nominates a recorded
            # episode, including replies to its member turns. Never infer identity.
            if w["guided"]:
                e = r.episode[parents[w["guided"][0]]]
                block = set(r.links["episodes"][e])
                block.update(pairs[u] for u in list(block) if u in pairs)
                local[i, [pos[k] for k in block]] = True
            else:
                block = set()
            for a, order in (
                ("ordinary", plain),
                ("episode", sorted(plain, key=lambda k: k not in block)),
                ("chronological", timeline),
                ("guided_cursor", sorted(timeline, key=lambda k: k not in guided)),
                ("next_gap", sorted(plain, key=lambda k: k not in after)),
            ):
                queue = [k for k in order if k not in shown]
                pages, spent = stream(queue, fees, groups, parents, shown, 1)
                attempt = d.copy()
                if pages:
                    attempt[[pos[k] for k in pages[0]]] = 5
                if a == "ordinary":
                    assert np.array_equal(attempt, data[a][i])
                    assert (spent or [0])[0] == data[a + "cost"][i, 4]
                else:
                    data[a][i] = attempt
                    data[a + "cost"][i, 4] = (spent or [0])[0]
                assert np.array_equal(attempt[attempt <= 4], d[attempt <= 4])
                counts[a + "_changed"] += int(
                    not np.array_equal(attempt, data["ordinary"][i])
                )
        np.savez_compressed(dest / fn, ids=timeline, local=local, **data)
    save(out / "activity.csv", [dict(counts)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
