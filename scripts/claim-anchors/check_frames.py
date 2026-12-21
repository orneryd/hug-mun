"""Small counterexamples test a matching rule, never the research corpus."""

import json
import sys
from pathlib import Path

import en_core_web_sm

from bind import bind, claims

CONTROLS = [
    ("denial", "I did not repair the bicycle.", "I repaired the bicycle.", True),
    ("owner", "I did not repair my bicycle.", "I repaired her bicycle.", False),
    ("actor", "I did not repair the bicycle.", "We repaired the bicycle.", False),
    ("object", "I did not repair the bicycle.", "I repaired the computer.", False),
    ("plan", "I did not repair the bicycle.", "I will repair the bicycle.", False),
    (
        "condition",
        "I did not repair the bicycle.",
        "If needed I repaired the bicycle.",
        False,
    ),
    ("question", "I did not repair the bicycle.", "Did I repair the bicycle?", False),
    (
        "reported",
        "I did not repair the bicycle.",
        "I heard that I repaired the bicycle.",
        False,
    ),
    (
        "polarity",
        "I did not repair the bicycle.",
        "I did not repair the bicycle.",
        False,
    ),
    (
        "episode",
        "I did not repair the bicycle on Monday.",
        "I repaired the bicycle on Tuesday.",
        False,
    ),
    ("partial", "I did not repair the bicycle.", "I repaired it.", False),
    ("never", "I have never repaired the bicycle.", "I repaired the bicycle.", True),
]


def main(out):
    nlp = en_core_web_sm.load(disable=["ner"])
    rows = []
    for tag, a, b, target in CONTROLS:
        hit = bool(bind(list(claims(nlp(a))), list(claims(nlp(b)))))
        rows.append([tag, int(target), int(hit)])
    out.mkdir()
    (out / "frames.json").write_text(json.dumps(rows))
    pairs = [[a, b] for _, a, b, _ in CONTROLS]
    (out / "text.json").write_text(json.dumps(pairs + [[b, a] for a, b in pairs]))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
