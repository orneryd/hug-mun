"""Offline hybrid passage reader. References enter only the independent score pass."""

import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import local_chunks
from handoff import load, pack, resolve

word = re.compile(r"\w+")


def words(text):
    return {t for t in word.findall(text.casefold()) if len(t) >= 3}


def chunks(text, length=480):
    lo = 0
    while lo < len(text):
        hi = min(lo + length, len(text))
        if hi < len(text):
            for sep in ("\n", ". ", " "):
                j = text.rfind(sep, lo + length // 2, hi)
                if j != -1:
                    hi = j + len(sep)
                    break
        yield lo, hi
        lo = hi


def passage(text, terms, center=None):
    spans = list(chunks(text))
    if not spans:
        return [0, 0]
    best = (
        center
        if center is not None
        else max(
            range(len(spans)),
            key=lambda j: sum(
                min(10, len(t)) for t in terms & words(text[slice(*spans[j])])
            ),
        )
    )
    return [spans[max(0, best - 1)][0], spans[min(len(spans) - 1, best + 1)][1]]


def tracks(streams):
    rel = defaultdict(list)
    for v in streams:
        ids = v["ids"]
        for j, k in enumerate(ids):
            rel[k].append(
                [
                    v["role"],
                    v["form"],
                    ids[j - 1] if j else None,
                    ids[j + 1] if j + 1 < len(ids) else None,
                ]
            )
    return rel


def packet(row, terms, links, center=None):
    text = row["original"]
    a, b = passage(text, terms, center)
    body = text[a:b]
    near = [r for r in links if r[1] and r[1].casefold() in body.casefold()]
    # Offsets remain relative to the unmodified complete source.
    events = [f for f in row["proposed_actions"] if a <= f[2] < f[3] <= b]
    hints = [r for r in row["checked_units"] if a <= r["span"][0] < r["span"][1] <= b]
    return {
        "id": row["id"],
        "span": [a, b],
        "length": len(text),
        "speaker": row["speaker"],
        "recorded": row["recorded"],
        "text": body,
        "possible_actions": events,
        "review": hints,
        "other_units": "unchecked",
        "review_with": row["review_with"],
        "mention_links": near,
        "occurrence": "unverified",
    }


def run(s, x, out, mode):
    dest = out / mode
    dest.mkdir(exist_ok=True)
    root = out / "handoff"
    for src in sorted(root.glob("*.rows")):
        name = src.stem
        destfile = dest / (name + ".json")
        requests = load(src.with_suffix(".requests"))
        index = load(src.with_suffix(".json"))
        directory = index["records"]
        links = tracks(index["mention_streams"])
        replies = dict(index["replies"])
        parents = {v: k for k, v in replies.items()}
        roots = [k for k in directory if k not in parents]
        pos = {k: i for i, k in enumerate(roots)}
        ranks = load(s / "beam-m3-2026-12-17/data" / name / "rankings.json")
        walks = load(x / "walks" / (name + ".json"))["reads"]
        saved = []
        with src.open("rb") as f:
            idx = local_chunks.build(f, directory, chunks) if mode == "deep" else None
            for i, (q, r, w) in enumerate(zip(requests, ranks, walks, strict=True)):
                anchors = r["porter-hybrid-24"]
                assert set(anchors) <= pos.keys() and len(anchors) == len(set(anchors))
                terms = words(q["question"])
                centers = {}
                if idx:
                    anchors, centers = local_chunks.fuse(
                        idx, terms, parents, r["vector-24"]
                    )

                # Direct seed → complete exchange pointer → linked review and mention neighbors.
                def exchange(k, replies=replies):
                    return [k, replies[k]] if k in replies else [k]

                picked = {}
                for k in anchors:
                    for addr in exchange(k):
                        row = resolve(f, directory, addr)
                        picked[addr] = packet(
                            row, terms, links[addr], centers.get(addr)
                        )
                for n in [3, 6, 12, 24]:
                    current = anchors[:n]
                    ids = [j for k in current for j in exchange(k)]
                    records = [picked[k] for k in ids]
                    ptr = {
                        k: [
                            roots[j]
                            for j in (pos[k] - 1, pos[k] + 1)
                            if 0 <= j < len(roots)
                        ]
                        for k in current
                    }
                    targets = set()
                    for item in records:
                        targets.update(item["review_with"])
                        for _, form, prev, nxt in item["mention_links"]:
                            if words(form) & terms:
                                targets.update(k for k in (prev, nxt) if k)
                    if n == 6:
                        preview = {
                            "scope": name,
                            "question": q["question"],
                            "event_gap": q["event_gap"],
                            "passages": records,
                            "nearby_exchanges": ptr,
                            "reply_pairs": [[k, replies.get(k)] for k in current],
                            "order": "mention_only",
                            "semantic_completeness": "unknown",
                        }
                        with (dest / (name + ".preview")).open(
                            "wb" if i == 0 else "ab"
                        ) as stream:
                            stream.write(pack(preview))
                    extra = {parents.get(k, k) for k in targets}
                    guided = {parents.get(k, k) for k in w["guided"]}
                    adjacent = {k for ks in ptr.values() for k in ks}

                    def grow(keys, ids=ids):
                        return sorted({j for k in keys for j in exchange(k)} - set(ids))

                    saved.append(
                        {
                            "i": i,
                            "n": n,
                            "spans": {r["id"]: r["span"] for r in records},
                            "timeline": grow(extra),
                            "near": grow(adjacent),
                            "guided": grow(guided),
                            "links": sum(len(r["mention_links"]) for r in records),
                        }
                    )
            if idx:
                idx[0].close()
        destfile.write_bytes(pack(saved))
        print(name, flush=True)
    fiction(x, root, dest)


def lexical(query, docs):
    # BM25 and cosine over padded character trigrams. No trained embeddings here.
    def tri(t):
        v = "  " + t.casefold() + "  "
        return Counter(v[j : j + 3] for j in range(len(v) - 2))

    def norm(v):
        return math.sqrt(sum(n * n for n in v.values()))

    bag = {k: Counter(word.findall(t.casefold())) for k, t in docs.items()}
    mean = sum(v.total() for v in bag.values()) / len(bag)
    df = Counter(t for v in bag.values() for t in v)
    scores = Counter()
    grams = tri(query)
    for lane in ("word", "char"):
        channel = {}
        for k, v in bag.items():
            if lane == "word":
                channel[k] = sum(
                    math.log((len(docs) + 1) / (df[t] + 0.5))
                    * v[t]
                    * 2.2
                    / (v[t] + 1.2 * (0.25 + 0.75 * v.total() / mean))
                    for t in set(word.findall(query.casefold()))
                    if v[t]
                )
            else:
                g = tri(docs[k])
                channel[k] = sum(grams[t] * n for t, n in g.items()) / (
                    norm(g) * norm(grams)
                )
        for j, k in enumerate(sorted(channel, key=lambda k: (-channel[k], k)), 1):
            if channel[k] > 0:
                scores[k] += 1 / (60 + j)
    return sorted(scores, key=lambda k: (-scores[k], k))


def fiction(x, root, dest):
    packets = []
    for file in sorted(root.glob("fiction-*.json")):
        _, stage, src = file.stem.split("-")
        view = load(file)
        rows = view["records"]
        text = {k: v["original"] for k, v in rows.items()}
        anchors = [k for k in lexical(text[src], text) if k != src][:3]
        chosen = {src, *anchors}
        expanded = set(chosen)
        ordered = sorted(rows, key=lambda k: (int(rows[k]["received"]), k))
        for k in chosen:
            i = ordered.index(k)
            expanded.update(ordered[max(i - 1, 0) : i + 2])
        for a, b in load(x / "walks" / file.name)["pairs"]:
            if {a, b} <= rows.keys() and chosen.intersection({a, b}):
                expanded.update((a, b))
        for k, rels in tracks(view["streams"]).items():
            if k in chosen:
                expanded.update(v for rel in rels for v in rel[2:] if v)
        assert expanded <= rows.keys()
        packets.append(
            {
                "stage": stage,
                "source": src,
                "first": sorted(chosen),
                "follow": sorted(expanded),
                "identity": "unresolved",
            }
        )
    assert len(packets) == 54
    (dest / "fiction.json").write_bytes(pack(packets))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:4]), sys.argv[4])
