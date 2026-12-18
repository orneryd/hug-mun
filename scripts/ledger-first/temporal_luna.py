"""Check exact Qwen exposures before dispatching one Luna request per report."""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from clauses import NOTES, csv_rows, tokens
from measure import sha
from reader import digest, load
from temporal_classify import PROMPT, STOP, dated, infer


def requests(root, lab):
    groups = {}
    hashes = set()
    for row in csv_rows(NOTES / "ledger-query" / "datasets.csv"):
        key = row["key"]
        path = root / "inputs" / (key + ".json")
        if sha(path) != row["input_sha"]:
            raise ValueError(key)
        qwen = load(lab / "qwen" / path.name)
        rules = load(lab / "rules" / path.name)
        history = []
        jobs = []
        for (turn, literal, day, text), ref, base in zip(
            dated(load(path)), qwen, rules, strict=True
        ):
            assert base | {"role": ref["role"]} == ref
            assert (turn, literal, day, text) == tuple(
                ref[k] for k in ("turn", "literal", "day", "text")
            )
            words = tokens(text) - STOP
            if ref["review"]:
                # Only earlier user reports can supply context. Require two shared terms.
                matches = [(len(words & w), t, v) for w, t, v in history]
                overlap, _, prev = max(matches, default=(0, 0, ""))
                data = {
                    "previous": prev if overlap >= 2 else "",
                    "current": text,
                    "date": literal,
                }
                msg = json.dumps(data, ensure_ascii=False)
                identity = digest([PROMPT, "qwen", msg])
                saved = load(lab / "qwen" / "cache" / (identity + ".json"))
                if (
                    saved["role"] != ref["role"]
                    or not saved["valid"]
                    or identity in hashes
                ):
                    raise ValueError("mismatched control")
                hashes.add(identity)
                jobs.append(data)
            history.append((words, turn, text))
        groups[key] = jobs
    if (
        len(hashes) != 745
        or len(groups) != 100
        or hashes != {p.stem for p in (lab / "qwen" / "cache").glob("*.json")}
    ):
        raise ValueError("review set changed")
    return groups


def main(root, lab, live):
    groups = requests(root, lab)
    print("Verified 745 distinct inputs across 100 conversations", flush=True)
    if not live:
        return
    if os.environ.get("ALLOW_LUNA") != "yes" or not __debug__:
        raise ValueError("hosted arm disabled")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    import api

    folder = lab / "luna"
    cache = folder / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    api.CAP = 2_000_000
    client = api.Client(folder)

    def process(pair):
        key, jobs = pair
        for data in jobs:
            infer(client, "luna", data, cache)
        print(key, len(jobs), flush=True)

    try:
        pairs = iter(groups.items())
        process(next(pairs))
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(process, pairs))
    finally:
        client.http.close()
        client.conn.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:] == ["--live"])
