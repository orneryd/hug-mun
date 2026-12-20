import json
import sys

from prepare import fold, records
from prepare import lines as read_lines

stop = {
    "the",
    "and",
    "their",
    "them",
    "about",
    "does",
    "did",
    "with",
    "from",
    "was",
    "were",
    "are",
    "who",
    "what",
    "which",
    "when",
    "where",
    "that",
    "whose",
    "this",
    "into",
    "how",
    "have",
    "has",
    "had",
    "for",
    "its",
    "than",
    "his",
    "her",
    "there",
    "being",
    "been",
    "also",
    "between",
    "these",
    "both",
    "before",
    "after",
    "first",
    "other",
    "more",
    "most",
    "they",
    "one",
    "two",
    "some",
    "but",
    "him",
    "she",
    "would",
    "can",
    "may",
    "such",
    "known",
}


def cues(text):
    return {w for w in fold(text).split() if len(w) >= 3 and w not in stop}


def check(q, wit, route):
    if not route:
        return ["no route"]
    i, j = route[:2]
    key = f"{i}/{j}"
    if not wit.get(key):
        return ["missing witness"]
    titles = q["context"]["title"]
    lines = q["context"]["sentences"]
    query = cues(q["question"])
    anchor = query & cues(titles[i])
    if not anchor:
        return ["no source anchor"]
    terms = query - cues(titles[i]) - cues(titles[j])
    best = None
    for s in wit[key]:
        first = terms & cues(lines[i][s])
        if not first:
            continue
        for t, text in enumerate(lines[j]):
            last = terms & cues(text)
            if not last or len(first | last) < 2:
                continue
            score = (len(first | last), len(first) + len(last), -s, -t)
            if not best or score > best[0]:
                best = (score, s, t)
    return ["accepted", *best[1:]] if best else ["insufficient distinct cues"]


def seal(stem):
    with open(stem + ".pred", "w") as out:
        for q, meta, line in zip(
            records(), read_lines("hot.jsonl"), read_lines(stem + ".jsonl"), strict=True
        ):
            m = json.loads(meta)
            r = json.loads(line)
            assert r["ID"] == q["id"] == m["ID"]
            rank = r["Flat"]
            assert sorted(rank) == list(range(len(m["Pages"])))
            for kind in ["Literal", "Expanded"]:
                pairs = [(a, b) for a, b in m[kind] if a in rank[:8]]
                for name, joint in [
                    (kind, False),
                    ("Joint" if kind == "Literal" else "Both", True),
                ]:
                    key = lambda ab, rank=rank, joint=joint: (
                        1 / (61 + rank.index(ab[1]))
                        + int(joint) / (61 + rank.index(ab[0])),
                        -rank.index(ab[0]),
                    )
                    pair = max(pairs, key=key, default=())
                    expected = list(dict.fromkeys([*pair, *rank]))[:4] if pair else []
                    assert r[name] == expected, (name, r[name], expected)
            if r["Fields"]:
                assert r["Fields"][:2] in m["Expanded"]
            route = r["Both"]
            r["decision"] = check(q, m["Witness"], route)
            if route:
                cut = m["Witness"].copy()
                del cut[f"{route[0]}/{route[1]}"]
                assert check(q, cut, route)[0] != "accepted"
            print(json.dumps(r), file=out)


if __name__ == "__main__":
    seal(sys.argv[1])
