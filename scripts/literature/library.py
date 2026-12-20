"""Query private BGE-M3 vectors or load them into a dedicated NornicDB database."""

import argparse
import base64
import csv
import json
import math
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

from embed import CATALOG, digest, embed

DB = "hugmunpapers"
INDEX = "hugmun_papers_bge_m3"
PROPS = [
    "uid",
    "author",
    "title",
    "version",
    "ref",
    "page",
    "part",
    "body",
    "pdf",
    "sha256",
]
QUERY = """CALL db.index.vector.queryNodes('hugmun_papers_bge_m3', $k, $v)
YIELD node, score
RETURN node.uid AS uid, node.title AS title, node.page AS page,
node.pdf AS pdf, node.body AS body, node.version AS version, score
ORDER BY score DESC"""


def load(root):
    catalog = {r["sha256"]: r for r in csv.DictReader(CATALOG.open())}
    counts = Counter()
    seen = set()
    with (root / "chunks.jsonl").open() as f:
        for line in f:
            row = json.loads(line)
            paper = catalog[row["sha256"]]
            if any(row[k] != v for k, v in paper.items()) or not 1 <= row[
                "page"
            ] <= int(paper["pages"]):
                raise ValueError("Paper metadata mismatch")
            uid = row["uid"]
            expected = digest(
                f"bge-m3\n{row['sha256']}\n{row['title']}\n{row['page']}\n{row['part']}\n{row['body']}".encode()
            )
            if uid != expected or uid in seen:
                raise ValueError("Invalid passage")
            counts[row["sha256"]] += 1
            seen.add(uid)
            v = json.loads((root / "vectors" / uid).read_text())
            if len(v) != 1024 or not all(map(math.isfinite, v)) or not any(v):
                raise ValueError("Invalid vector")
            yield {k: row[k] for k in PROPS} | {"embedding": v}
    if counts.keys() != catalog.keys():
        raise ValueError("Incomplete catalog")


def local(root, vectors, k):
    import numpy as np

    rows = list(load(root))
    matrix = np.array([r.pop("embedding") for r in rows], dtype=np.float64)
    q = np.array(vectors, dtype=np.float64)
    scores = (q / np.linalg.norm(q, axis=1, keepdims=True)) @ (
        matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
    ).T
    return [
        [rows[i] | {"score": float(s[i])} for i in np.argsort(-s)[:k]] for s in scores
    ]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Library:
    def __init__(self, path):
        profile = json.loads(path.read_text())
        url = urllib.parse.urlsplit(profile["url"])
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username
            or url.path not in ("", "/")
            or url.query
            or url.fragment
        ):
            raise ValueError("Expected a profile with an HTTPS origin")
        self.origin = profile["url"].rstrip("/")
        self.auth = (
            "Bearer " + profile["token"]
            if profile.get("token")
            else "Basic "
            + base64.b64encode(
                (profile["user"] + ":" + profile["password"]).encode()
            ).decode()
        )
        self.client = urllib.request.build_opener(NoRedirect())

    def query(self, stmt, *, database=DB, **params):
        payload = {"statements": [{"statement": stmt, "parameters": params}]}
        req = urllib.request.Request(
            self.origin + "/db/" + database + "/tx/commit",
            json.dumps(payload).encode(),
            {"Authorization": self.auth, "Content-Type": "application/json"},
        )
        with self.client.open(req, timeout=120) as resp:
            result = json.load(resp)
        if result.get("errors"):
            raise RuntimeError(str(result["errors"])[:360])
        if not result["results"]:
            return []
        out = result["results"][0]
        return [dict(zip(out["columns"], r["row"], strict=True)) for r in out["data"]]

    def search(self, vectors, k):
        return [self.query(QUERY, k=k, v=v) for v in vectors]

    def ingest(self, root):
        rows = list(load(root))
        self.query("CREATE DATABASE hugmunpapers IF NOT EXISTS", database="system")
        existing = {
            r["uid"]
            for r in self.query("MATCH (p:LiteraturePassage) RETURN p.uid AS uid")
        }
        if not existing.issubset({r["uid"] for r in rows}):
            raise ValueError("Unexpected existing corpus")
        pending = [r for r in rows if r["uid"] not in existing]
        statement = (
            "UNWIND $rows AS r CREATE (p:LiteraturePassage {"
            + ", ".join(f"{k}: r.{k}" for k in [*PROPS, "embedding"])
            + "}) RETURN count(p) AS n"
        )
        for i in range(0, len(pending), 20):
            batch = pending[i : i + 20]
            self.query(statement, rows=batch)
            if i % 200 == 0:
                print(i + len(batch), "inserted", flush=True)
        checked = self.query(
            "MATCH (p:LiteraturePassage) RETURN p.uid AS uid, size(p.embedding) AS dim"
        )
        if len(checked) != len(rows) or {
            r["uid"] for r in checked if r["dim"] == 1024
        } != {r["uid"] for r in rows}:
            raise ValueError("Incomplete database import")
        indexes = {r["name"]: r["type"] for r in self.query("SHOW INDEXES")}
        if INDEX in indexes and indexes[INDEX] != "VECTOR":
            raise ValueError("Index name collision")
        if INDEX not in indexes:
            self.query(
                "CALL db.index.vector.createNodeIndex('hugmun_papers_bge_m3','LiteraturePassage','embedding',1024,'cosine')"
            )
        print(len(checked), "verified")


def by_work(rows):
    # Keep one citation per title. At equal scores prefer the newer archived revision.
    best = {}
    for row in rows:
        key = row["title"]
        if key not in best or (row["score"], row["version"]) > (
            best[key]["score"],
            best[key]["version"],
        ):
            best[key] = row
    return sorted(best.values(), key=lambda r: -r["score"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["load", "search", "local"])
    parser.add_argument("text", nargs="*")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--profile", type=Path)
    parser.add_argument(
        "--distinct",
        action="store_true",
        help="Keep one match per title from the top 100",
    )
    parser.add_argument("-k", type=int, default=5)
    args = parser.parse_args()
    if args.action != "local" and not args.profile:
        parser.error("Specify an explicit private --profile")
    if args.action == "load":
        Library(args.profile).ingest(args.root)
        return
    if not args.text or not 1 <= args.k <= 100:
        parser.error("Give a question and request between 1 and 100 passages")
    vectors = embed([" ".join(args.text)])
    depth = 100 if args.distinct else args.k
    matches = (
        local(args.root, vectors, depth)
        if args.action == "local"
        else Library(args.profile).search(vectors, depth)
    )
    found = by_work(matches[0]) if args.distinct else matches[0]
    for r in found[: args.k]:
        url = r["pdf"]
        if url.endswith("/paper.pdf") and "/blob/" in url:
            url = url.replace("github.com/", "raw.githubusercontent.com/").replace(
                "/blob/", "/"
            )
        print(
            f"{r['score']:.4f}  {r['title']}  {r['version']} p. {r['page']}\n{url}#page={r['page']}\n{r['body']}\n"
        )


if __name__ == "__main__":
    main()
