"""Optional source audit. Check text costs, session boundaries and scoring labels."""
import ast
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import sys

from score import read

HASHES = {
    "500K": "af05921c979355038e1761b7cde3d2dd713200dd3071b278de0200f6c7f30122",
    "1M": "41b5acbbb55a586b1305514ef9d9fb03365d9b3331b598a1c2dd7603d93ef533",
}


def check(split, path):
    if sha256(path.read_bytes()).hexdigest() != HASHES[split]:
        raise ValueError(f"{split} input differs from the pinned BEAM file")
    import pyarrow.parquet as pq

    table = pq.read_table(path, columns=["chat", "conversation_id", "probing_questions"])
    features = read(split, "inputs")
    refs = read(split, "references")
    n = 0
    for row in table.to_pylist():
        positions = defaultdict(list)
        lengths, costs = [], []
        for section in row["chat"]:
            start = len(costs)
            for msg in section:
                if msg["role"] == "user":
                    positions[msg["id"]].append(len(costs))
                    costs.append(len(msg["content"]) + 2)
            lengths.append(len(costs) - start)
        for question in ast.literal_eval(row["probing_questions"])["event_ordering"]:
            raw = question["source_chat_ids"]
            groups = raw.values() if isinstance(raw, dict) else raw
            expected = {
                "thread": f"Chat{row['conversation_id']}",
                "ambiguous": any(len(p) > 1 for p in positions.values()),
                "groups": [[positions.get(k, []) for k in (g if isinstance(g, list) else [g])]
                           for g in groups],
            }
            if (refs[n] != expected or features[n]["costs"] != costs
                    or features[n]["lengths"] != lengths):
                raise ValueError(f"{split} mismatch at question {n+1}")
            n += 1
    if not n == len(features) == len(refs) == 70:
        raise ValueError(f"{split} question count mismatch")
    print(split, n, "questions matched source costs, sections and labels")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in HASHES:
        raise SystemExit("Usage: check_source.py {500K|1M} FILE.parquet")
    check(sys.argv[1], Path(sys.argv[2]))
