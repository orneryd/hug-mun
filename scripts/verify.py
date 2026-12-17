"""Check frozen research, project links, and optionally the original Git blobs."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "archive/nornicdb"
NOTES = ROOT / "notes/ai-generated"


def require(test, message):
    if not test:
        raise SystemExit(message)


def check_file(directory, name, expected):
    file = directory / name
    require(file.resolve().is_relative_to(directory) and not file.is_symlink(),
            f"Unexpected path {name}")
    content = file.read_bytes()
    require(hashlib.sha256(content).hexdigest() == expected, f"Changed file {name}")
    return content


def archive(source):
    files = set()
    manifest = ARCHIVE / "sources.tsv"
    with manifest.open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            path = row["path"]
            require(path not in files, f"Duplicate entry {path}")
            files.add(path)
            data = check_file(ARCHIVE, path, row["sha256"])
            origin = re.fullmatch(
                r"(?:https://github\.com/orneryd/NornicDB/blob/|local:orneryd/NornicDB@)"
                r"([a-f0-9]{40})/(.+)", row["upstream"])
            require(origin, f"Unknown source for {path}")
            if source:
                rev, original = origin.groups()
                blob = subprocess.check_output(
                    ["git", "-C", source, "cat-file", "blob", f"{rev}:{original}"])
                require(blob == data, f"Upstream mismatch {path}")
    present = {str(p.relative_to(ARCHIVE)) for p in ARCHIVE.rglob("*")
               if p.is_file() and p != manifest and ".lake" not in p.parts}
    require(files == present, f"Inventory mismatch {files ^ present}")
    print(f"{len(files)} archive checksums passed" +
          (" and Git objects matched" if source else " (local files only)"))


def notes():
    recorded = set()
    for line in (NOTES / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        check_file(NOTES, name, digest)
        recorded.add(name)
    actual = {str(p.relative_to(NOTES)) for d in ("snapshots", "data")
              for p in (NOTES / d).rglob("*") if p.is_file()}
    require(recorded == actual, f"Note inventory mismatch {recorded ^ actual}")
    print(f"{len(recorded)} research artifacts matched")


def links():
    files = list(ROOT.glob("*.md")) + [ARCHIVE.parent / "README.md"]
    for tree in (NOTES, ROOT / "evidence", ARCHIVE / "docs/research"):
        files.extend(p for p in tree.rglob("*.md") if ".lake" not in p.parts)
    checked = 0
    for file in files:
        for link in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
            path = unquote(link.split("#", 1)[0])
            if not path or path.startswith(("https://", "http://")):
                continue
            dest = (file.parent / path).resolve()
            require(dest.is_relative_to(ROOT) and dest.exists(),
                    f"Broken reference in {file.relative_to(ROOT)} to {path}")
            checked += 1
    print(f"{checked} local Markdown targets found (anchors and remote URLs excluded)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="NornicDB checkout with original revisions")
    archive(parser.parse_args().source)
    notes()
    links()
