"""Seal delivery depths before reading either scoring panel."""

import json
import sys
from pathlib import Path

import numpy as np
from compare import BROAD
from cursor import LIMITS
from dialogue_pack import chats
from read_review import snapshot

from preference import ARMS, DEPTH, EXTRA, orders, preference, stream


def select(s, control, out):
    dest = out / "depth"
    dest.mkdir(parents=True)
    for scope, ts, _ in chats(s, False):
        name = scope + ".json"
        r, docs, parents, _, groups, fees = snapshot(s, scope, ts)
        questions = json.loads(
            (s / "evidence-stop-v1/native/input" / name).read_text()
        )["questions"]
        prior = json.loads((control / "pages" / name).read_text())
        with np.load(s / "distinct-evidence-v1/replay/orders" / (scope + ".npz")) as z:
            ranking = z["mention"]
        lookup = {k: i for i, k in enumerate(docs)}
        choices = []
        arrays = {}
        for cap in map(str, LIMITS):
            count = DEPTH if cap == "128000" else 1
            for arm in ARMS + EXTRA:
                arrays[cap + arm] = np.full(
                    (len(questions), len(docs)), 255, dtype=np.uint8
                )
                arrays[cap + arm + "cost"] = np.zeros(
                    (len(questions), count), dtype=np.uint16
                )
        for i, (q, record, seq) in enumerate(
            zip(questions, prior, ranking, strict=True)
        ):
            cue = preference(q["text"])
            choices.append(cue or "both")
            ids = [r.keys[j] for j in seq]
            for cap, packet in record.items():
                count = DEPTH if cap == "128000" else 1
                seen = set(packet["seen"])
                zero = [lookup[k] for k in seen]
                rows = {
                    r.keys[j]: [
                        k for k in (r.keys[j], r.replies[j]) if k and k not in seen
                    ]
                    for j in seq
                }
                for arm, order in orders(ids, rows, fees, r.episode, cue):
                    target = arrays[cap + arm][i]
                    cost = arrays[cap + arm + "cost"][i]
                    if order is None:
                        copy = cap + ("neutral" if arm == "speaker" else "episode")
                        target[:] = arrays[copy][i]
                        cost[:] = arrays[copy + "cost"][i]
                        continue
                    pages, spent = stream(order, fees, groups, parents, seen, count)
                    if arm == "neutral":
                        frozen = packet["runs"]["whole"]["results"]["32000"]
                        assert pages[0] == frozen["more"] and spent[0] == frozen["cost"]
                    target[zero] = 0
                    for page, keys in enumerate(pages, 1):
                        target[[lookup[k] for k in keys]] = page
                    cost[: len(spent)] = spent
                broad = bool(BROAD.search(q["text"]))
                prefer = "reports" if broad and cue != "assistant" else "speaker"
                for arm in EXTRA:
                    original = "neutral" if arm == "limited" else prefer
                    through = 64 if not broad and arm != "broad" else DEPTH
                    d = arrays[cap + original][i]
                    arrays[cap + arm][i] = np.where(d <= through, d, 255)
                    arrays[cap + arm + "cost"][i, :through] = arrays[
                        cap + original + "cost"
                    ][i, :through]
        np.savez_compressed(
            dest / (scope + ".npz"),
            ids=np.array(list(docs)),
            cues=np.array(choices),
            broad=np.array([bool(BROAD.search(q["text"])) for q in questions]),
            **arrays,
        )
        print(scope, flush=True)


if __name__ == "__main__":
    select(*map(Path, sys.argv[1:]))
