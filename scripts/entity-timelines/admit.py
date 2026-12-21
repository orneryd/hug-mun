"""Emit keys from original report spans, excluding labels and questions."""

import json
import sys
from collections import defaultdict
from pathlib import Path

from build_links import run as rebuild

PRONOUNS = {
    "he",
    "him",
    "himself",
    "his",
    "she",
    "her",
    "hers",
    "herself",
    "they",
    "them",
    "their",
    "theirs",
    "themselves",
    "it",
    "its",
    "itself",
    "we",
    "our",
    "us",
    "you",
    "your",
    "yours",
    "i",
    "me",
    "mine",
    "myself",
    "that",
    "this",
    "these",
    "those",
    "someone",
    "somebody",
}


def eligible(role, form):
    return form not in PRONOUNS and bool(role and form)


def fragments(pattern):
    for j in range(len(pattern) - 1):
        token = pattern[j : j + 2]
        if "?" not in token and token.isalnum():
            yield "plate/" + str(j), token


def run(s, w, out):
    (out / "input").symlink_to(w / "queries", target_is_directory=True)
    rebuild(s, out)
    dest = out / "admitted"
    dest.mkdir()
    prior = s / "entity-hops-v1/combined/groups"
    for path in sorted((out / "groups").glob("*.json")):
        name = path.name
        assert path.read_bytes() == (prior / name).read_bytes()
        root = s / "chain-reader-v1/final/chains"
        blocks = json.loads((root / name).read_text())["episodes"]
        episode = {k: i for i, group in enumerate(blocks) for k in group}
        rows = []
        for key in json.loads(path.read_text()):
            role, form = key["role"], key["form"]
            ids = [r["id"] for r in key["items"]]
            if not eligible(role, form) or len({episode[k] for k in ids}) < 2:
                continue
            rows.append({"role": role, "form": form, "ids": ids})
        (dest / name).write_text(json.dumps(rows))
    src = s / "evidence-stop-v1/native/control/fiction/slots.json"
    patterns = {
        (r["stage"], r["id"]): r["pattern"] for r in json.loads(src.read_text())
    }
    tick = json.loads((w / "ticks.json").read_text())
    for path in (w / "queries").glob("fiction-*.json"):
        _, stage, origin = path.stem.split("-")
        slots = defaultdict(list)
        for k in sorted(tick, key=lambda k: (tick[k], k)):
            if stage == "arrival" and tick[k] > tick[origin]:
                continue
            for key in fragments(patterns[stage, k]):
                slots[key].append(k)
        rows = [
            {"role": role, "form": form, "ids": ids}
            for (role, form), ids in sorted(slots.items())
            if len(ids) >= 2
        ]
        (dest / path.name).write_text(json.dumps(rows))
    assert len(list(dest.glob("*.json"))) == 154


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
