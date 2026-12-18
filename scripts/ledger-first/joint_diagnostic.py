"""Post hoc retrieval-only ablation. Never feeds facts, arithmetic, or the graded arms."""

import json
import re
import sys
from pathlib import Path

from axes_trial import excerpt
from joint_refs import ASK, QUESTION, SENTENCE, SPLIT, UNSAFE, cut, hide, pairs, rank
from measure import save
from reader import load
from resolve_audit import labels

MODES = (
    "sentence",
    "split",
    "filtered_sentence",
    "filtered_split",
    "keep_uncertain",
    "keep_questions",
    "both",
)


def spans(text, mode):
    if mode == "filtered_split":
        yield from cut(text)
        return
    for m in SENTENCE.finditer(text):
        raw = m[0]
        if mode == "keep_questions" and UNSAFE.search(raw):
            continue
        if mode in ("filtered_sentence", "keep_uncertain"):
            if ASK.match(raw.strip()) or (
                mode == "filtered_sentence" and UNSAFE.search(raw)
            ):
                continue
            if raw.endswith("?"):
                trail = QUESTION.search(raw)
                if not trail:
                    continue
                raw = raw[: trail.start()]
        # Keep the advice suffix available when testing unfiltered splitting.
        if mode in ("split", "keep_questions"):
            breaks = sorted(
                [*SPLIT.finditer(raw), *QUESTION.finditer(raw)], key=lambda z: z.start()
            )
        elif mode == "keep_uncertain":
            breaks = list(SPLIT.finditer(raw))
        else:
            breaks = []
        start = 0
        for stop in [*breaks, None]:
            if stop and stop.start() < start:
                continue
            piece = raw[start : stop.start() if stop else len(raw)]
            val = piece.strip()
            if 5 <= len(val) <= 500 and not (
                mode == "keep_uncertain" and ASK.match(val)
            ):
                lo = m.start() + start + len(piece) - len(piece.lstrip())
                yield lo, lo + len(val), val
            if stop:
                start = stop.end()


def candidates(scope, p, raw, mode):
    for turn in p["ids"]:
        text = re.sub(r"\s*->->\s*[\d,]+\s*$", "", raw[turn])
        shown = excerpt(p["evidence"], turn)
        for lo, hi, s in spans(text, mode):
            assert text[lo:hi] == s
            if s in shown:
                yield {
                    "scope": scope,
                    "turn": turn,
                    "lo": lo,
                    "hi": hi,
                    "text": hide(s),
                }


def prepare(lab, root):
    selected = load(lab / "selected.json")
    out = {}
    for name, p in load(lab / "guarded/packets.json").items():
        scope = name.rsplit("-", 1)[0]
        raw = dict(load(root / "inputs" / (scope + ".json")))
        refs = selected[name]["refs"]
        variants = {}
        for mode in MODES[:-1]:
            items = list(candidates(scope, p, raw, mode))
            left, right = [rank(r, items) for r in refs] or [[], []]
            options = pairs(left, right)
            if mode == "filtered_split":
                assert options == selected[name]["options"]
            variants[mode] = [[o["a"]["turn"], o["b"]["turn"]] for o in options]
        # Prefer strict sources and allow other sentences only when no pair exists.
        variants["both"] = variants["filtered_split"] or variants["sentence"]
        out[name] = variants
    (lab / "diagnostic.json").write_text(json.dumps(out))


def score(base, lab, notes):
    rows = load(lab / "diagnostic.json")
    out = []
    for name, _, _, groups in labels(base):
        if not groups:
            continue
        x, y = groups
        rec = {"name": name}
        for mode, options in rows[name].items():
            hits = [a in x and b in y for a, b in options]
            rec[mode + "_pair"] = int(bool(hits))
            rec[mode + "_ordered"] = int(bool(hits and hits[0]))
            rec[mode + "_available"] = int(any(hits))
        out.append(rec)
    assert len(out) == 195
    save(notes / "diagnostic.csv", out)
    for k in list(out[0])[1:]:
        print(k, sum(v[k] for v in out))


if __name__ == "__main__":
    {"prepare": prepare, "score": score}[sys.argv[1]](*map(Path, sys.argv[2:]))
