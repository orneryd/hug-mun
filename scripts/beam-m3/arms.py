"""Build controlled variations without access to scoring fields during retrieval."""

import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from embed_m3 import check, fingerprint, inputs, texts
from prepare import pack

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ledger"))
from prepare_ledger import fragments

ARMS = ("dense", "events", "timeline")


def episodes(keys, vectors):
    """Return disjoint half-open observation intervals and each report's opener."""
    assert len(keys) == len(set(keys)) == len(vectors) > 0
    cosines = np.einsum("ij,ij->i", vectors[1:], vectors[:-1])
    starts = [0]
    for i, c in enumerate(cosines, 1):
        if i - starts[-1] >= 8 or c < 0.55:
            starts.append(i)
    ranges = list(zip(starts, starts[1:] + [len(keys)], strict=True))
    links = {k: keys[a] for a, b in ranges for k in keys[a:b]}
    assert list(links) == keys and all(a < b <= a + 8 for a, b in ranges)
    return ranges, links


def walk(hits, links):
    ordered = dict.fromkeys(v for k in hits for v in (k, links[k]))
    return list(ordered)[: len(hits)]


def segment(doc):
    pos, date, s, a = doc
    parts = [(lo, hi, kind, s[lo:hi]) for lo, hi, kind in fragments(s[:800])]
    return {"turn": pos, "date": date, "parts": parts, "reply": a[:270]}


def pack_events(records, hits):
    taken = []
    remaining = 16000
    for key in hits:
        item = records[key]
        if remaining < 100:
            break
        user = " ".join(f"[{kind}] {part}" for _, _, kind, part in item["parts"])
        line = f"[Turn {item['turn']} {item['date']}] User: {user}"
        if item["reply"]:
            line += "\nAssistant: " + item["reply"]
        line = line[: remaining - 1]
        remaining -= len(line) + 1
        taken.append((item["turn"], line))
    return "\n".join(s for _, s in sorted(taken))


def cases(docs, records, links, rankings, qs):
    out = {k: [] for k in ARMS}
    for q, row in zip(qs, rankings, strict=True):
        hits = row["porter-hybrid-24"]
        for name, ids in zip(
            ARMS, [row["vector-24"], hits, walk(hits, links)], strict=True
        ):
            assert 0 < len(ids) == len(set(ids)) <= 24
            evidence = pack(docs, ids) if name == "dense" else pack_events(records, ids)
            assert 0 < len(evidence) <= 16000
            out[name].append({"question": q, "evidence": evidence, "ranks": ids})
    return out


def main(base, root):
    for k in ARMS:
        (root / k / "data").mkdir(parents=True, exist_ok=True)
    for key, docs, qs in inputs(base):
        src = root / "data" / key
        while not (src / "ready").exists():
            if (root / "hybrid.status").exists():
                raise RuntimeError(key)
            time.sleep(2)
        with np.load(root / "cache" / (key + ".npz")) as f:
            assert f["digest"].item() == fingerprint(docs, texts(docs, qs))
            a = f["a"]
            check(a, len(docs) + 20)
        records = {k: segment(doc) for k, doc in docs.items()}
        ranges, links = episodes(list(docs), a[: len(docs)])
        (src / "episodes.json").write_text(
            json.dumps({"ranges": ranges, "records": records})
        )
        outputs = cases(
            docs, records, links, json.loads((src / "rankings.json").read_text()), qs
        )
        for name, items in outputs.items():
            folder = root / name / "data" / key
            folder.mkdir(exist_ok=True)
            assert [i["question"] for i in items] == qs
            if (folder / "ready").exists():
                assert json.loads((folder / "blind.json").read_text()) == items
                continue
            (folder / "blind.json").write_text(json.dumps(items))
            shutil.copyfile(src / "rubrics.json", folder / "rubrics.json")
            (folder / "ready").write_text(str(len(docs)))
        print(
            key,
            len(docs),
            len(ranges),
            sum(len(t["parts"]) for t in records.values()),
            flush=True,
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
