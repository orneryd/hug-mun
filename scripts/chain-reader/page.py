"""A read-only cursor over a sealed conversation snapshot."""

import json
from collections import defaultdict

import numpy as np


class Reader:
    def __init__(self, root, scope):
        self.scope = scope
        with np.load(root / (scope + ".npz")) as f:
            self.keys = f["ids"].tolist()
            self.replies = f["replies"].tolist()
            self.orders = {
                name: f[name] for name in f.files if name not in ("ids", "replies")
            }
        self.links = json.loads((root / (scope + ".json")).read_text())
        self.episode = {
            x: j for j, block in enumerate(self.links["episodes"]) for x in block
        }
        assert len(self.keys) == len(self.episode) == len(self.replies)
        self.challenges = defaultdict(list)
        for a, b, key in self.links["challenges"]:
            self.challenges[a].append([b, key])
            self.challenges[b].append([a, key])
        self.dates = defaultdict(list)
        for d, members in zip(
            self.links["dates"] or [], self.links["claims"] or [], strict=True
        ):
            for x in members:
                self.dates[x].append(d)

    def fetch(self, question, offset=0, count=24, arm="walk"):
        if (
            not 0 <= question < 20
            or count < 1
            or not 0 <= offset <= len(self.orders[arm][question])
        ):
            raise ValueError("invalid cursor")
        order = self.orders[arm][question]
        rows = []
        for i in order[offset : offset + count]:
            src = self.keys[i]
            rows.append(
                {
                    "user": src,
                    "reply": self.replies[i] or None,
                    "episode": self.episode[src],
                    "reported_order": int(i) + 1,
                    "possible_dates": list(self.dates[src]),
                    "challenges": [list(link) for link in self.challenges[src]],
                    "status": "unverified",
                }
            )
        end = offset + len(rows)
        return {
            "scope": self.scope,
            "question": question,
            "arm": arm,
            "rows": rows,
            "next_offset": end if end < len(order) else None,
            "decision": None,
        }
