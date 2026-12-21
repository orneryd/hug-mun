"""Build term links before opening even the benchmark questions."""

import json
import sys
from pathlib import Path

from page import Reader

from align import associations, rotation, tokens


def source(s, k):
    path = s / "claim-anchors-v1/verified/exchanges" / (k + ".json")
    reply = {r["user"]: r for r in json.loads(path.read_text())}
    reader = Reader(s / "chain-reader-v1/final/chains", k)
    projected = json.loads((s / "mention-units-v1/projected" / path.name).read_text())[
        "rows"
    ]
    reports = json.loads((s / "mention-units-v1/input" / path.name).read_text())[
        "reports"
    ]
    assert [x["id"] for x in reports] == reader.keys
    texts = []
    responses = []
    for r, aid in zip(reports, reader.replies, strict=True):
        src = r["id"]
        text = r["text"]
        # Reassemble from the lossless native mention graph.
        combined = "".join(text[a:b] for a, b, _ in projected[src]["parts"])
        assert combined == text and reply.get(src, {}).get("reply", "") == aid
        texts.append(combined)
        responses.append(reply.get(src, {}).get("text", ""))
    return reader, texts, responses


def run(s, out):
    dest = out / "pairs"
    dest.mkdir()
    files = sorted((s / "claim-anchors-v1/verified/exchanges").glob("*.json"))
    assert len(files) == 100
    for path in files:
        k = path.stem
        reader, texts, responses = source(s, k)
        u = list(map(tokens, texts))
        a = list(map(tokens, responses))
        groups = [reader.episode[key] for key in reader.keys]
        links = {}
        for name, perm in [
            ("paired", list(range(len(u)))),
            ("rotated", rotation(groups)),
        ]:
            links[name] = associations(u, a, groups, perm)
        (dest / path.name).write_text(json.dumps(links, separators=(",", ":")))
        print(k, *(sum(map(len, L.values())) for L in links.values()), flush=True)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
