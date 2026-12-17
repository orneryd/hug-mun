import hashlib
import json
from pathlib import Path

import numpy as np

for split in ("500K", "1M"):
    Path(split).mkdir(exist_ok=True)
    vec = np.load("../embeddings/" + split + "/full.npy", mmap_mode="r")
    src = [json.loads(t) for t in Path("../embeddings", split, "rows.jsonl").read_text().splitlines()][
        :-70
    ]
    offset = 0
    for i in range(35):
        path = Path(split, f"{i:02}.json")
        data = json.loads((Path("../beam-ledger/control") / path).read_text())
        data["topics"] = []
        for t in data["turns"]:
            v = src[offset]
            assert v["scope"] == data["scope"] and v["text"] == t["text"] and v["id"] == t["source"]
            key = hashlib.sha256(
                json.dumps([split, v["scope"], t["source"], t["text"]]).encode()
            ).hexdigest()
            t["key"] = key
            data["topics"].append(
                {
                    "key": key,
                    "topic": t["topic"],
                    "pos": t["pos"],
                    "content": t["text"],
                    "vec": vec[offset].tolist(),
                }
            )
            offset += 1
        assert len({t["key"] for t in data["turns"]}) == len(data["turns"])
        path.write_text(json.dumps(data, allow_nan=False))
    assert offset == len(src)
    print(split, offset)
