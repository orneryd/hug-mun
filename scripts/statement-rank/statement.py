"""Score a path's endpoints separately. Only the evidence text varies across arms."""

from dataclasses import dataclass

from discover import keywords
from linkage import affinity, features, fields

# Reuse the locked prior packet and score code. These are transport column names.
VIEWS = {"Recent": "report", "Destination": "stored", "Joint": "sentence"}


@dataclass
class Mention:
    clause: object
    lo: int
    hi: int
    terms: set
    context: set


def mentions(text, parsed):
    result = []
    for tokens in parsed:
        lo = tokens[0][0]
        hi = tokens[-1][0] + tokens[-1][1]
        assert 0 <= lo < hi <= len(text)
        context = keywords(text[lo:hi])
        for x in fields([tokens]):
            assert lo <= x.lo < x.hi <= hi
            result.append(
                Mention(x, lo, hi, keywords(text[x.lo : x.hi]) | features([x]), context)
            )
    return result


def both(query, left, right):
    a = query & left
    b = query & right
    return (len(a | b) + min(len(a), len(b)), len(a & b))


def choose(query, left, right):
    # Both endpoint clauses must be compatible. No borrowing a name from a different sentence.
    best = None
    for x in left:
        for y in right:
            similarity = affinity(x.clause, y.clause)
            if similarity is None:
                continue
            span = (x.lo, x.hi, y.lo, y.hi)
            score = (
                both(query, x.terms, y.terms),
                both(query, x.context, y.context),
                similarity,
                -(x.hi - x.lo + y.hi - y.lo),
                span,
            )
            if best is None or score > best:
                best = score
    if best is None:
        raise ValueError("candidate has no eligible assertion pair")
    return best[-1]


def project(execute, query, qvec, cut, docs, turn, vecs, links, offsets):
    # Each link owns two endpoint nodes even when two links share the same report.
    reports = []
    edges = []
    names = {}
    assert len({tuple(pair) for pair in links}) == len(links)
    for j, ((new, old), span) in enumerate(zip(links, offsets, strict=True)):
        assert turn[old] < turn[new] <= cut and len(span) == 4
        pair = []
        for side, key in enumerate((new, old)):
            ident = f"p{j}s{side}"
            a, b = span[side * 2 : side * 2 + 2]
            assert 0 <= a < b <= len(docs[key])
            names[ident] = key
            reports.append(
                {
                    "ID": ident,
                    "Turn": turn[key],
                    "Vector": vecs[key],
                    "Text": docs[key][a:b],
                }
            )
            pair.append(ident)
        edges.append(pair)
    if not edges:
        return [], 0
    res = execute(
        {
            "Query": query,
            "Vector": qvec,
            "Cut": cut,
            "Reports": reports,
            "Links": edges,
            "Adjacent": [],
        }
    )
    path = (res["Joint"] or [])[:2]
    if not path:
        return [], 0
    assert path in edges and res["Checked"] >= 1
    return [names[i] for i in path], sum(len(r["Text"]) for r in reports)


def select(execute, query, qvec, cut, docs, turn, vecs, links, stored, parts, qwords):
    spans = {
        "report": [(0, len(docs[a]), 0, len(docs[b])) for a, b in links],
        "stored": stored,
        "sentence": [choose(qwords, parts[a], parts[b]) for a, b in links],
    }
    hits = {}
    sizes = {}
    for method, view in VIEWS.items():
        hits[method], sizes[method] = project(
            execute, query, qvec, cut, docs, turn, vecs, links, spans[view]
        )
    return hits, sizes, spans
