"""Index page-bounded PDF passages. Only run with an approved private BGE-M3 endpoint."""

import csv
import hashlib
import json
import math
import os
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

MODEL = "bge-m3"
CATALOG = (
    Path(__file__).resolve().parents[2]
    / "notes/ai-generated/literature-20261219/catalog.csv"
)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def embed(texts):
    body = json.dumps({"model": MODEL, "input": texts}).encode()
    req = urllib.request.Request(
        os.environ["PAPER_EMBED_URL"], body, {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=90) as f:
        data = sorted(json.load(f)["data"], key=lambda x: x["index"])
    if [r["index"] for r in data] != list(range(len(texts))):
        raise ValueError("Incomplete batch")
    vectors = [r["embedding"] for r in data]
    if not all(
        len(v) == 1024 and all(map(math.isfinite, v)) and any(v) for v in vectors
    ):
        raise ValueError("Invalid embedding")
    return vectors


def passages(raw):
    text = unicodedata.normalize("NFKC", raw).replace("\x00", " ")
    text = " ".join(re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text).split())
    start = 0
    while start < len(text):
        end = min(start + 1350, len(text))
        if end < len(text):
            cut = text.rfind(". ", start + 850, end)
            end = (
                cut + 1
                if cut > 0
                else max(text.rfind(" ", start + 950, end), start + 950)
            )
        yield text[start:end]
        if end == len(text):
            break
        start = max(end - 155, text.rfind(" ", end - 155, end - 90) + 1)


def catalog_entries(root):
    """Keep the published cohort fixed and validate the private extension separately."""
    seen_versions, seen_files, seen_hashes = set(), set(), set()
    for path in [CATALOG, root / "additions.csv"]:
        if path != CATALOG and not path.exists():
            continue
        with path.open(newline="") as stream:
            for row in csv.DictReader(stream):
                if (
                    row["file"] != Path(row["file"]).name
                    or row["file"] in seen_files
                    or row["sha256"] in seen_hashes
                    or (
                        row["version"] in seen_versions
                        and row["pdf"].startswith("https://arxiv.org/")
                    )
                ):
                    raise ValueError("Unexpected or duplicate catalog entry")
                seen_versions.add(row["version"])
                seen_files.add(row["file"])
                seen_hashes.add(row["sha256"])
                yield row


def prepare(root):
    import pymupdf

    paths = []
    for entry in catalog_entries(root):
        path = root / "papers" / entry["file"]
        if digest(path.read_bytes()) != entry["sha256"]:
            raise ValueError(path.name)
        with pymupdf.open(path) as doc:
            if len(doc) != int(entry["pages"]):
                raise ValueError("Page mismatch")
            for page in doc:
                for part, text in enumerate(passages(page.get_text()), 1):
                    key = digest(
                        f"{MODEL}\n{entry['sha256']}\n{entry['title']}\n{page.number + 1}\n{part}\n{text}".encode()
                    )
                    paths.append(
                        dict(entry, uid=key, page=page.number + 1, part=part, body=text)
                    )
    return paths


def build(root):
    rows = prepare(root)
    cache = root / "vectors"
    cache.mkdir(exist_ok=True, mode=0o700)
    unique = {row["uid"] for row in rows}
    if len(unique) != len(rows):
        raise ValueError("Duplicate passage")
    missing = [r for r in rows if not (cache / r["uid"]).exists()]
    print(len(rows), "passages", len(missing), "to embed", flush=True)
    for i in range(0, len(missing), 4):
        batch = missing[i : i + 4]
        vectors = embed([r["title"] + "\n" + r["body"] for r in batch])
        for row, v in zip(batch, vectors, strict=True):
            tmp = cache / (row["uid"] + ".tmp")
            tmp.write_text(json.dumps(v))
            tmp.replace(cache / row["uid"])
        if i % 100 == 0:
            print(i + len(batch), "embedded", flush=True)
    path = root / "chunks.jsonl"
    with path.with_suffix(".tmp").open("w") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    path.with_suffix(".tmp").replace(path)
    print(len(rows), "ready", flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    build(Path(sys.argv[1]))
