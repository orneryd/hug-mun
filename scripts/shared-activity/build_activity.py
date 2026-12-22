"""Build membership from conversation text or receipt-visible observation fields."""

import json
import sys
from collections import Counter
from pathlib import Path

from activities import describe, tasks
from closure import Scope
from dialogue_pack import chats
from matching import components
from read_events import load
from read_review import snapshot
from selection import verified
from timeline_axes import keywords


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")))


def emit(out, w, file, groups, terms, tags):
    order = load(w / "native" / file)
    pos = {k: i for i, k in enumerate(order)}
    assert Counter(k for g in groups for k in g) == Counter(order)
    assert set(order) == set(terms) == set(tags)
    ids = sorted(
        (sorted(g, key=pos.get) for g in groups), key=lambda g: (-len(g), pos[g[0]])
    )
    streams = [{"role": "activity", "form": g[0], "ids": g} for g in ids]
    if len(order) < 2:
        streams = []
    elif len(ids[0]) < 2:
        streams.insert(0, {"role": "probe", "form": "check", "ids": order[:2]})
    write(out / "admitted" / file, streams)
    write(
        out / "features" / file,
        {"terms": {k: sorted(v) for k, v in terms.items()}, "tags": tags},
    )


def run(s, x, w, out):
    for sub in ("admitted", "features"):
        (out / sub).mkdir()
    slots = {
        (r["stage"], r["id"]): r
        for r in load(s / "evidence-stop-v1/native/control/fiction/slots.json")
    }
    for p in sorted((w / "native").glob("fiction-*.json")):
        stage = p.stem.split("-")[1]
        ids = load(p)
        pairs = verified(x, p.name, load(x / "walks" / p.name))
        groups = list(components(Scope(ids, pairs, {}, {}), [], set()))
        terms = {}
        tags = {}
        for k in ids:
            r = slots[stage, k]
            terms[k] = {
                f"plate:{j}:{c}" for j, c in enumerate(r["pattern"]) if c != "?"
            } | {"site:" + a for a in r["site"]}
            tags[k] = ["observation" if r["origin"] == k else "citation"]
        emit(out, w, p.name, groups, terms, tags)
    for name, ts, _ in chats(s, False):
        file = name + ".json"
        reader, docs, parents, frames, _, _ = snapshot(s, name, ts)
        pairs = verified(x, file, load(x / "walks" / file))
        assert dict(pairs) == {k: a for a, k in parents.items()}
        tags = {
            k: describe(d["content"], k in parents, bool(frames.get(k)))
            for k, d in docs.items()
        }
        words = {k: keywords(d["content"]) for k, d in docs.items()}
        freq = Counter(t for words_ in words.values() for t in words_)
        terms = {
            k: {t for t in v if freq[t] <= max(4, len(words) // 20)}
            for k, v in words.items()
        }
        groups = tasks(reader.links["episodes"], terms, tags, dict(pairs))
        emit(out, w, file, groups, terms, tags)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
