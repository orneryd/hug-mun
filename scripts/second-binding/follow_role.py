"""Ask for an earlier lexical witness. These are leads, never resolved facts."""

from collections import Counter, defaultdict

from index_events import Index, compatibility, materialize
from scope_binding import extract


def compatible(left, right):
    hit = compatibility(left, right)
    if isinstance(hit, str):
        return None
    return hit


def gather(index, query, shown, pending, clock, cutoff):
    assert not shown & pending
    counts = Counter()
    seeds = {}
    for q in query:
        for slot in sorted(q.refs):
            seeds[("query", q.position, slot)] = q
    counts.update(direct=len(seeds))
    by_verb = defaultdict(list)
    for q in query:
        by_verb[q.verb].append(q)
    cache = {}

    def mentions(verb):
        if verb not in cache:
            postings = index.by_verb.get(verb, {})
            cache[verb] = [
                materialize(k, index.docs[k]["content"], f)
                for k in sorted(postings.keys() & (shown | pending))
                for f in postings[k]
            ]
        return cache[verb]

    # Choose the best delivered open action per verb and role. Later mentions
    # break ties, but neither time nor repetition establishes the antecedent.
    best = {}
    for verb, questions in by_verb.items():
        for m in mentions(verb):
            if m.key not in shown or not m.refs or clock[m.key] >= cutoff:
                continue
            for q in questions:
                hit = compatible(q, m)
                if hit is None:
                    continue
                for slot in sorted(m.refs):
                    key = verb, slot
                    order = (hit, clock[m.key], m.key, -m.position)
                    if key not in best or order > best[key][0]:
                        best[key] = (order, m)
    for (_, slot), (_, m) in best.items():
        seeds[m.key, m.position, slot] = m
    counts.update(derived=len(seeds) - counts["direct"])
    hits = {}
    for (key, pos, slot), m in seeds.items():
        limit = clock[key] if key != "query" else cutoff
        present = defaultdict(list)
        candidates = []
        for other in mentions(m.verb):
            label = getattr(other, slot)
            if not label or clock[other.key] >= limit or other.flags:
                continue
            support = compatible(m, other)
            if support is None:
                continue
            if other.key in shown:
                present[label].append((other.key, other.position))
            else:
                candidates.append((other.key, label, other.position, support))
        counts.update(
            visible=int(bool(present)),
            competing=int(len(present) > 1),
            no_visible=int(not present),
            with_path=int(bool(candidates)),
        )
        for dest, label, offset, support in candidates:
            if label in present:
                counts["repeat"] += 1
                continue
            record = (
                int(not present),
                support,
                key,
                pos,
                slot,
                offset,
                label,
                dict(present),
            )
            hits.setdefault(dest, []).append(record)
    return counts, hits


def priorities(hits, ranks, guide, query_only=False):
    def metric(k):
        best = max(r[:2] for r in hits[k] if not query_only or r[2] == "query")
        return (-best[0], tuple(-x for x in best[1]), -ranks[k] - guide.get(k, 0), k)

    return sorted(
        (k for k in hits if not query_only or any(r[2] == "query" for r in hits[k])),
        key=metric,
    )


class Fiction:
    def __init__(self, rows, raw, shown):
        assert {k: t for k, (t, _) in rows.items()} == {
            k: r["text"] for k, r in raw.items()
        }
        self.rows = rows
        self.clock = {k: int(r["received"]) for k, r in raw.items()}
        self.index = Index(
            {k: {"content": r["text"]} for k, r in raw.items()},
            {k: f for k, (_, f) in rows.items()},
        )
        self.shown = shown
        self.stats = defaultdict(Counter)
        self.last = None

    def __call__(self, arm, key, available, base, boost, sides, links):
        if key != self.last:
            src = key[2]
            # Report text is a request at its receipt time. Later evidence
            # can be visible in the snapshot but cannot be its antecedent.
            counts, hits = gather(
                self.index,
                extract(*self.rows[src]),
                self.shown[key],
                available,
                self.clock,
                self.clock[src],
            )
            self.stats[key[:2]].update(counts)
            self.stats[key[:2]].update(
                requests=1,
                eligible=len(available),
                matches=len(hits),
                activated=int(bool(hits)),
            )
            self.hits = hits
            self.last = key

        def order(lexical, score):
            if arm == "plain":
                return lexical
            hot = priorities(
                self.hits,
                base,
                {} if arm == "local_only" else boost,
                arm == "question_only",
            )
            if not hot:
                return lexical
            k = hot[0]
            if k not in lexical:
                score[k] += 10**9
            return [k] + [j for j in lexical if j != k]

        return order
