"""Build one offline source store per history, independent of question rankings."""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from dialogue_pack import chats
from inventory import addresses


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def pack(data):
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"


def load(p):
    return json.loads(p.read_bytes())


def envelope(key, text, frames, review, related):
    concerns = set()
    if not frames:
        concerns.add("no_action_frame")
    for lo, hi, a, b, _, actor, obj, cues in frames:
        if not (0 <= lo <= a < b <= hi <= len(text)):
            raise ValueError("stale predicate")
        for role, span in (("actor", actor), ("object", obj)):
            if not span:
                concerns.add("open_" + role)
            elif not (0 <= span[0] < span[1] <= len(text)):
                raise ValueError("stale role")
        concerns.update(cues)
    if related:
        concerns.add("possible_dispute")
    for u in review:
        a, b = u["span"]
        if digest(text[a:b]) != u["unit_sha256"]:
            raise ValueError("stale grammar review")
        if u["reason"] != "agreed":
            concerns.add("grammar_" + u["reason"])
    return {
        "id": key,
        "original": text,
        "sha256": digest(text),
        "proposed_actions": frames,
        "checked_units": review,
        "other_units": "unchecked",
        "review_with": related,
        "review_reasons": sorted(concerns),
        "occurrence": "unverified",
        "paradox": "unassessed",
    }


def resolve(f, index, key):
    start, size, sha = index[key]
    f.seek(start)
    buf = f.read(size)
    if hashlib.sha256(buf).hexdigest() != sha:
        raise ValueError("stale row")
    row = json.loads(buf)
    if row["id"] != key or digest(row["original"]) != row["sha256"]:
        raise ValueError("stale source")
    return row


def run(s, x, t, front, e, out):
    dest = out / "handoff"
    dest.mkdir(exist_ok=True)
    counts = Counter()
    reviews = defaultdict(dict)
    for row in map(json.loads, (front / "gate/reviews.jsonl").open()):
        scope, k = row["source"]
        reviews[scope][k] = row["checked_units"]
    root = s / "action-rows-v1/replay"
    challenges = load(root / "disputes.json")
    for name, ts, _ in chats(s, False):
        filename = name + ".json"
        _, docs = addresses(ts)
        spans = load(root / "spans" / filename)["spans"]
        replies = load(front / "frames" / filename)
        assert not spans.keys() & replies.keys()
        frames = spans | replies
        assert frames.keys() <= docs.keys()
        index = {}
        with (dest / (name + ".rows")).open("w+b") as f:
            for k, d in docs.items():
                hints = reviews[name].get(k, [])
                links = challenges[name].get(k, [])
                assert all(k in challenges[name][j] and j in docs for j in links)
                r = envelope(k, d["content"], frames.get(k, []), hints, links)
                r.update(speaker=d["role"], recorded=d["time_anchor"])
                buf = pack(r)
                index[k] = [f.tell(), len(buf), hashlib.sha256(buf).hexdigest()]
                f.write(buf)
                counts.update(
                    sources=1,
                    with_frames=bool(frames.get(k)),
                    actions=len(frames.get(k, [])),
                    checked=bool(hints),
                    units=len(hints),
                    flagged=bool(r["review_reasons"]),
                    disputed_sources=bool(links),
                )
            f.seek(0)
            for k in docs:
                assert resolve(f, index, k)["original"] == docs[k]["content"]
        tracks = load(t / "streams" / filename)
        pairs = load(x / "walks" / filename)["pairs"]
        assert all(set(r["ids"]) <= docs.keys() for r in tracks)
        assert all(a in docs and b in docs for a, b in pairs)
        counts.update(histories=1, streams=len(tracks), reply_pairs=len(pairs))
        base = {
            "scope": name,
            "records": index,
            "mention_streams": tracks,
            "replies": pairs,
            "order": "mention_only",
            "availability": "source_only",
            "schema": "source-review-v1",
        }
        (dest / filename).write_bytes(pack(base))
        # Query-level routing is separate from the existing intake annotations.
        queries = load(x / "queries" / filename)["reads"]
        gates = load(e / "trial/events" / filename)
        requests = []
        for i, (q, g) in enumerate(zip(queries, gates, strict=True)):
            requests.append(
                {
                    "question": q["text"],
                    "scope": name,
                    "order_index": i,
                    "event_gap": g["reason"],
                    "source_index": filename,
                    "may_expand_to_full_history": True,
                    "semantic_completeness": "unknown",
                }
            )
            counts.update(requests=1, unclosed=int(not g["stop"]["clear"]))
        (dest / (name + ".requests")).write_bytes(pack(requests))
        print(name, flush=True)
    stats = Counter()
    for path in sorted((out / "router-8-typed").glob("fiction-*.json")):
        d = load(path)
        rows = {}
        for k, role, received, text in d["rows"]:
            review = reviews["fiction"][k]
            r = envelope(k, text, [], review, [])
            r.update(
                speaker=role,
                received=received,
                reported_plate=d["fields"][k],
                identity="unresolved",
            )
            rows[k] = r
        links = load(t / "streams" / path.name)
        # Never expand past a receipt's delivered addresses.
        scoped = [dict(v, ids=[k for k in v["ids"] if k in rows]) for v in links]
        bundle = {"records": rows, "streams": [v for v in scoped if len(v["ids"]) > 1]}
        target = dest / path.name
        target.write_bytes(pack(bundle))
        assert load(target) == bundle
        stats.update(views=1, rows=len(rows), streams=len(bundle["streams"]))
    assert stats["views"] == 54 and counts["requests"] == 2000
    print(counts, stats)
    (dest / "audit.json").write_bytes(pack({"beam": counts, "fiction": stats}))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
