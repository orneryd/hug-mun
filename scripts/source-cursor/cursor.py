"""Compact provisional report directory. Only opened, complete messages count."""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from activity import family
from dialogue_pack import chats
from inventory import addresses
from pack_source import dump
from page import Reader
from read_slot import words

LIMITS = (32000, 128000)
RESERVES = {"quarter": 1, "half": 2, "three_quarters": 3}
ARMS = (
    "pair",
    "separate",
    "author",
    "prefer",
    "directory",
    "event",
    "local",
    "reuse",
    "root",
    "size",
    "reverse",
    "unrestricted",
    *RESERVES,
    "shortest",
    "top_shortest",
)
ASK_REPLY = re.compile(
    r"\b(?:your|assistant|reply|answer|response|responded|advice|advise\w*|recommend\w*|suggest\w*|propos\w*|you (?:gave|said|told|mentioned|shared|provided|helped|wrote))\b",
    re.IGNORECASE,
)


def wire(obj):
    return (dump(obj) + "\n").encode("utf8")


def directory(rows, allowance):
    # Each row is [segment, rank, user, reply, flags]. Segments establish
    # conversational proximity only. Include all bytes of even the empty header.
    groups = defaultdict(list)
    length = len(wire(["index", []]))
    if allowance < length:
        raise ValueError("directory header does not fit")
    for row in rows:
        group, *entry = row
        cost = len(wire(entry)) - 1
        if group in groups:
            cost += 1
        else:
            cost += len(wire([group, []])) - 1 + int(bool(groups))
        if length + cost > allowance:
            break
        groups[group].append(entry)
        length += cost
    blob = wire(["index", list(groups.items())])
    assert len(blob) == length
    return blob


def load_directory(blob):
    label, groups = json.loads(blob)
    if label != "index":
        raise ValueError("invalid directory")
    rows = sorted(
        ([g, *x] for g, entries in groups for x in entries), key=lambda x: x[1]
    )
    keys = [i for _, _, u, a, _ in rows for i in (u, a) if i]
    if len(keys) != len(set(keys)) or any(p != j for j, (_, p, *_) in enumerate(rows)):
        raise ValueError("duplicate or unordered reference")
    return rows


def schedule(rows, mode, reply, bank=None):
    if mode == "pair":
        return [tuple(x for x in (u, a) if x) for _, _, u, a, _ in rows]
    # Protect the top three exchanges. A preference delays but never discards a reply.
    groups = {g for g, _, _, _, flag in rows if flag & 3}
    jobs = []
    for g, p, u, a, flag in rows:
        for second, key in enumerate((u, a)):
            if not key:
                continue
            scale = 1
            if second and mode != "separate" and not (reply and mode != "author"):
                scale = 4
            if mode in ("root", "size"):
                scale = len(bank[key][1]) ** (0.5 if mode == "root" else 1)
            if mode == "reverse":
                scale = 1 if second else 4
            bonus = 1
            if mode in ("event", "local", "reuse", "unrestricted"):
                bonus += (
                    0.4 * bool(flag & 1)
                    + 0.4 * bool(flag & 2)
                    + 0.2 * (g in groups)
                    + 0.15 * bool(flag & 4)
                )
            score = p if p < 3 else 3 + (p - 2) * scale / bonus
            jobs.append((score, p, second, (key,)))
    return [j[-1] for j in sorted(jobs)]


def pack(bank, queue, limit, header=b"", reuse=False):
    if len(header) > limit:
        raise ValueError("over budget header")
    sent = []
    seen = set()
    size = len(header)
    known = {}
    repeated = skipped = 0
    for group in queue:
        ids = []
        for key in group:
            if key in seen or key in ids:
                raise ValueError("repeated address")
            ids.append(key)
        chunks = []
        for key in ids:
            record, full = bank[key]
            payload = full
            if reuse and record[-1] in known:
                alt = wire([*record[:-1], ["repeat", known[record[-1]]]])
                if len(alt) < len(full):
                    payload = alt
            chunks.append(payload)
        cost = sum(map(len, chunks))
        if size + cost > limit:
            skipped += 1
            continue
        for key, chunk in zip(ids, chunks, strict=True):
            record, full = bank[key]
            if chunk != full:
                recovered = json.loads(chunk)
                target = recovered[-1][1]
                assert target in seen and bank[target][0][-1] == record[-1]
                assert recovered[:-1] == record[:-1]
                repeated += 1
            known.setdefault(record[-1], key)
            sent.append(key)
            seen.add(key)
        size += cost
        if limit - size < 8:
            break
    return {
        "opened": sent,
        "charged": size,
        "header": len(header),
        "skipped": skipped,
        "repeated": repeated,
    }


def protected(bank, paired, priced, allowance):
    prefix = []
    locked = set()
    for group in paired:
        cost = sum(len(bank[key][1]) for key in group)
        if cost > allowance:
            break
        prefix.append(group)
        locked.update(group)
        allowance -= cost
    return prefix + [job for job in priced if job[0] not in locked]


def requests(rows, bank, text, limit):
    reply = bool(ASK_REPLY.search(text))
    blob = directory(rows, limit // 8)
    ranked = load_directory(blob)
    assert ranked == rows[: len(ranked)]
    result = {}
    paired = schedule(rows, "pair", reply)
    priced = schedule(rows, "size", reply, bank)
    shortest = sorted(priced, key=lambda job: (len(bank[job[0]][1]), job[0]))
    top = [(key,) for pair in paired[:3] for key in pair]
    first = set(top)
    for mode in ARMS:
        header = blob if mode in ("directory", "event") else b""
        if mode == "shortest":
            queue = shortest
        elif mode == "top_shortest":
            queue = top + [job for job in shortest if job not in first]
        elif mode in RESERVES:
            queue = protected(bank, paired, priced, limit * RESERVES[mode] // 4)
        elif mode == "pair":
            queue = paired
        elif mode == "size":
            queue = priced
        elif header:
            queue = schedule(ranked, mode, reply)
        elif mode in ("local", "reuse"):
            # Same directory and policy, with a server-side projection.
            queue = schedule(ranked, mode, reply)
        else:
            queue = schedule(rows, mode, reply, bank)
        result[mode] = pack(bank, queue, limit, header, mode == "reuse")
    return {
        "arms": result,
        "refs": len(ranked),
        "depth": len(rows),
        "reply": reply,
        "decision": None,
    }


def prepare(s, native, out):
    dest = out / "results"
    dest.mkdir(parents=True)
    for k, ts, _ in chats(s, False):
        name = k + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", k)
        _, docs = addresses(ts)
        raw = json.loads((native / "input" / name).read_text())
        old = json.loads((s / "bound-reader-v1/replay/bound" / name).read_text())
        units = json.loads((s / "mention-units-v1/projected" / name).read_text())[
            "rows"
        ]
        with np.load(s / "distinct-evidence-v1/replay/orders" / (k + ".npz")) as data:
            orders = data["mention"]
        bank = {}
        for key, t in docs.items():
            obj = [key, t["role"], t["time_anchor"], t["content"]]
            payload = wire(obj)
            assert json.loads(payload) == obj
            bank[key] = (obj, payload)
        activity = defaultdict(set)
        kinds = defaultdict(set)
        times = defaultdict(set)
        for x, frame in zip(
            json.loads((native / "bindings" / name).read_text()),
            old["frames"],
            strict=True,
        ):
            src = x["Source"]
            activity[src].update(words(" ".join(p[2] for p in x["Spans"])))
            kinds[src].add(family(x["Unit"]))
            times[src].update(frame["temporal"])
        for u, item in units.items():
            times[u].update(d[3] for d in item["dates"])
            times[u].update(e[4] for e in item["edges"])
        results = []
        for question, seq, prior in zip(
            raw["questions"], orders, old["answers"], strict=True
        ):
            text = question["text"]
            terms = words(text)
            ask = set(prior["request"]["units"])
            when = set(prior["request"]["temporal"])
            rows = []
            for p, i in enumerate(seq[: max(LIMITS) // 128]):
                u = r.keys[i]
                a = r.replies[i] or None
                flag = int(bool(activity.get(u, set()) & terms))
                flag += 2 * int(
                    bool(kinds.get(u, set()) & ask or times.get(u, set()) & when)
                )
                flag += 4 * int(bool(r.challenges.get(u)))
                rows.append([r.episode[u], p, u, a, flag])
            results.append(
                {
                    limit: requests(rows[: limit // 128], bank, text, limit)
                    for limit in LIMITS
                }
            )
        assert len(results) == 20
        (dest / name).write_text(dump(results))
        print(k, flush=True)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
