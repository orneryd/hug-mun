"""Append screened, versioned arXiv PDFs to the private research library."""

import argparse
import csv
import fcntl
import os
import re
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from embed import build, catalog_entries, digest
from library import Library, NoRedirect

ID = re.compile(r"[0-9]{4}\.[0-9]{4,5}v[1-9][0-9]*")
ORIGIN = "https://arxiv.org"


class Citation(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}
        self.authors = []

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            meta = dict(attrs)
            name = meta.get("name") or meta.get("property")
            content = " ".join((meta.get("content") or "").split())
            if name == "citation_author" and content:
                self.authors.append(content)
            self.fields[name] = content


def metadata(version, html):
    citation = Citation()
    citation.feed(html)
    fields = citation.fields
    title = fields.get("citation_title")
    if (
        fields.get("citation_arxiv_id") != version.split("v")[0]
        or fields.get("og:url") != f"{ORIGIN}/abs/{version}"
        or not title
        or not citation.authors
        or not fields.get("citation_abstract")
        or re.search(
            r"\bwithdrawn\b", title + " " + fields["citation_abstract"], re.IGNORECASE
        )
    ):
        raise ValueError(f"Check arXiv metadata for {version}")
    return {
        "file": version + ".pdf",
        "author": "; ".join(citation.authors),
        "title": title,
        "ref": "arXiv",
        "version": version,
        "pdf": f"{ORIGIN}/pdf/{version}",
    }


def fetch(url, limit):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Hug-Mun/1.0 (https://github.com/orneryd/hug-mun)"}
    )
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=90) as reply:
            data = reply.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Oversized response")
            return data
    finally:
        time.sleep(3.1)


def download(version):
    import pymupdf

    row = metadata(version, fetch(f"{ORIGIN}/abs/{version}", 2_000_000).decode())
    pdf = fetch(row["pdf"], 64_000_000)
    if not pdf.startswith(b"%PDF-"):
        raise ValueError("Expected PDF")
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        if not 1 <= len(doc) <= 500 or not re.search(
            r"arXiv:\s*" + re.escape(version) + r"\b", doc[0].get_text()
        ):
            raise ValueError(f"Check PDF version for {version}")
        row.update(pages=str(len(doc)), sha256=digest(pdf))
    return row, pdf


def append(root, versions):
    if not all(ID.fullmatch(v) for v in versions):
        raise ValueError("Expected versioned arXiv IDs only")
    entries = list(catalog_entries(root))
    target = root / "additions.csv"
    additions = []
    if target.exists():
        with target.open(newline="") as f:
            additions = list(csv.DictReader(f))
    for version in dict.fromkeys(versions):
        if any(r["version"] == version for r in entries):
            print("Known", version, flush=True)
            continue
        row, pdf = download(version)
        path = root / "papers" / row["file"]
        if any(
            row["sha256"] == r["sha256"] or row["file"] == r["file"] for r in entries
        ):
            raise ValueError("Duplicate source")
        if path.exists():
            if digest(path.read_bytes()) != row["sha256"]:
                raise ValueError("Existing file differs")
        else:
            temp = path.with_suffix(".part")
            temp.write_bytes(pdf)
            temp.replace(path)
        additions.append(row)
        with target.with_suffix(".tmp").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(entries[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(additions)
        target.with_suffix(".tmp").replace(target)
        entries.append(row)
        print("Staged", version, row["pages"], "pages", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("versions", nargs="*")
    args = parser.parse_args()
    os.umask(0o077)
    root = args.root
    with (root / "import.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        append(root, args.versions)
        # Reconcile even on a duplicate-only retry after a partial network failure.
        build(root)
        Library(args.profile).ingest(root)


if __name__ == "__main__":
    main()
