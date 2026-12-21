"""One additional read from a frozen graph, with a stable cursor for both queues."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from activity import family
from measure import save
from page import Reader
from prefer import contexts
from read_slot import words

ARMS = ("continue", "same", "graph", "alternate", "conditional")


def extend(prefix, queue, front, limit, mix):
    """Only unread addresses may consume a slot. Keep frontier order on fallback."""
    chosen = list(prefix)
    seen = set(chosen)
    assert len(seen) == len(chosen)
    regular, linked = iter(queue), iter(front)

    def take(it):
        return next((x for x in it if x not in seen), None)

    for slot in range(limit):
        first, second = (
            (regular, linked) if mix and slot % 2 == 0 else (linked, regular)
        )
        item = take(first)
        if item is None:
            item = take(second)
        if item is None:
            break
        chosen.append(item)
        seen.add(item)
    return chosen


def choices(initial, rest, related, same, budget, more):
    combined = extend(initial, rest, related, budget, True)
    return {
        "continue": list(initial) + rest[:budget],
        "same": extend(initial, rest, same, budget, False),
        "graph": extend(initial, rest, related, budget, False),
        "alternate": combined,
        "conditional": combined if more else list(initial),
    }


def gaps(ask, have, temporal, roles, challenged, unfinished):
    reasons = []
    if ask - have:
        reasons.append("kind")
    if temporal - roles:
        reasons.append("role")
    if challenged:
        reasons.append("challenge")
    if unfinished:
        reasons.append("siblings")
    return reasons


class Follow:
    def __init__(self, s, native, g):
        k = g["scope"]
        file = k + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", k)
        self.r = r
        self.index = {src: i for i, src in enumerate(r.keys)}
        raw = json.loads((native / "input" / file).read_text())
        self.questions = raw["questions"]
        docs = {row["id"]: row["text"] for row in raw["reports"]}
        assert list(docs) == r.keys
        prior = json.loads((s / "bound-reader-v1/replay/bound" / file).read_text())
        self.requests = prior["answers"]
        self.orders = json.loads((native / "ranked" / file).read_text())
        with np.load(s / "distinct-evidence-v1/replay/orders" / (k + ".npz")) as f:
            self.mention = f["mention"]
        self.by = defaultdict(list)
        self.src = []
        self.terms = []
        self.types = []
        self.roles = []
        self.risks = []
        for j, (x, t, frame) in enumerate(
            zip(
                g["values"],
                json.loads((native / "bindings" / file).read_text()),
                prior["frames"],
                strict=True,
            )
        ):
            i = self.index[x[0]]
            self.by[i].append(j)
            self.src.append(i)
            self.terms.append(contexts(x, t, docs[x[0]])[1])
            self.types.append(family(x[3]))
            self.roles.append(set(frame["temporal"]))
            self.risks.append(
                bool(
                    frame["exact_challenges"]
                    or r.challenges.get(x[0])
                    or set(t["Flags"]) - {"coordination"}
                )
            )
        self.joins = defaultdict(list)
        for path in json.loads((native / "returned" / file).read_text())["paths"]:
            indexes = tuple(self.index[p] for p in path)
            for i in indexes:
                self.joins[i].append(indexes)
        self.episodes = [tuple(self.index[x] for x in e) for e in r.links["episodes"]]
        self.date = defaultdict(set)
        for x, dates in r.dates.items():
            for d in dates:
                self.date[d].add(self.index[x])

    def neighbors(self, i):
        r = self.r
        key = r.keys[i]
        yield i, 4
        for other, _ in r.challenges.get(key, ()):
            yield self.index[other], 4
        for j in (i - 1, i + 1):
            if 0 <= j < len(r.keys):
                yield j, 2
        for j in self.episodes[r.episode[key]]:
            yield j, 1
        for group in self.joins.get(i, ()):
            for j in group:
                yield j, 2 if len(group) <= 8 else 1
        for d in r.dates.get(key, ()):
            for j in self.date[d]:
                yield j, 1

    def ask(self, qi):
        order = list(map(int, self.mention[qi]))
        pos = {j: i for i, j in enumerate(order)}
        page = order[:96]
        fields = self.orders[qi]["arms"]["frozen"]["fields"]
        head = fields[:12]
        first = {self.src[j] for j in head}
        assert first <= set(page)
        request = self.requests[qi]["request"]
        terms = words(self.questions[qi]["text"])
        kinds = set(request["units"]) - {"amount"}
        when = set(request["temporal"])
        missing = gaps(
            kinds,
            {self.types[j] for j in head},
            when,
            set().union(*(self.roles[j] for j in head)),
            any(self.risks[j] for j in head),
            any(self.src[j] in first for j in fields[12:]),
        )
        # Anchor a field by a requested term, unit or temporal role. Unanchored
        # first-page values cannot introduce expansion terms.
        anchors = [
            j
            for j in head
            if terms & self.terms[j] or self.types[j] in kinds or when & self.roles[j]
        ]
        anchor_terms = set().union(*(self.terms[j] for j in anchors))
        link = {}
        for i in dict.fromkeys([self.src[j] for j in anchors] + page[:4]):
            for target, weight in self.neighbors(i):
                link[target] = max(link.get(target, 0), weight)

        def relevance(j):
            shared = self.terms[j] & anchor_terms
            requested = self.terms[j] & terms
            typed = self.types[j] in kinds
            role = bool(when & self.roles[j])
            if not (shared or requested or typed or role):
                return 0
            return 2 * typed + 2 * role + min(2, len(requested)) + int(bool(shared))

        def priority(j):
            return link.get(self.src[j], 0) * relevance(j)

        same = [j for j in fields[12:] if self.src[j] in first]
        related = [j for j in fields[12:] if priority(j)]
        related.sort(key=lambda j: -priority(j))
        selected = choices(head, fields[12:], related, same, 12, bool(missing))
        pool = {i for i in link if pos[i] >= 96}
        # Preserve linked reports without quantities. They may contain explanations.
        promoted = sorted(
            pool,
            key=lambda i: (
                -link[i]
                * (1 + max((relevance(j) for j in self.by.get(i, ())), default=0)),
                pos[i],
            ),
        )
        near = [i for i in order[96:] if any(abs(i - k) == 1 for k in first)]
        reports = choices(page, order[96:], promoted, near, 24, bool(missing))
        return {
            "rows": selected,
            "reports": {a: v[96:] for a, v in reports.items()},
            "decision": None,
            "causes": missing,
            "anchors": anchors,
            "field_links": len(related),
            "report_links": len(pool),
        }


def run(s, native, out):
    folder = out / "reads"
    folder.mkdir(parents=True)
    total = Counter()
    with (s / "field-observations-v1/final/fields.jsonl").open() as f:
        for g in map(json.loads, f):
            k = g["scope"]
            graph = Follow(s, native, g)
            records = [graph.ask(i) for i in range(20)]
            for tr in records:
                total.update(
                    n=1,
                    no_field_links=int(not tr["field_links"]),
                    no_report_links=int(not tr["report_links"]),
                    no_anchor=int(not tr["anchors"]),
                    continued=int(bool(tr["causes"])),
                    field_backfill=int(tr["field_links"] < 6),
                    report_backfill=int(tr["report_links"] < 12),
                )
                total.update(tr["causes"])
            (folder / (k + ".json")).write_text(
                json.dumps(records, separators=(",", ":"))
            )
            print(k, flush=True)
    assert total["n"] == 2000
    save(out / "routes.csv", [dict(total)])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
