"""Experimental rendering of shared grammatical subjects from a single sentence."""

import hashlib
import itertools
import json
import sys
from pathlib import Path

from line_evidence_parse import BLOCK, boundaries


def repair(doc):
    cuts = boundaries(doc)
    rendered = [doc.text[a:b].strip() for a, b in itertools.pairwise(cuts)] or [""]
    changes = []
    for t in doc:
        if t.dep_ != "conj" or t.pos_ != "VERB" or t.head.dep_ != "ROOT":
            continue
        lo = t.left_edge.idx
        if lo not in cuts or lo == 0 or t.left_edge.i == 0:
            continue
        link = doc[t.left_edge.i - 1]
        if link.lower_ not in ("and", "but", "then"):
            continue
        j = cuts.index(lo)
        if not rendered[j - 1].lower().endswith(" " + link.lower_):
            continue
        explicit = [
            x for x in t.children if x.dep_ in ("nsubj", "nsubjpass", "csubj", "expl")
        ]
        sub = ""
        start = end = 0
        if not explicit:
            if BLOCK.search(t.sent.text) or any(c in t.sent.text for c in '"“”'):
                continue
            if t.left_edge != t or t.head.tag_ not in {"VBD", "VBZ", "VBP"}:
                continue
            if t.tag_ != t.head.tag_ and not (
                t.head.tag_ == "VBD"
                and t.tag_ == "VBN"
                and not any(c.dep_ == "agent" for c in t.children)
            ):
                continue
            if any(
                x.dep_
                in {
                    "neg",
                    "mark",
                    "aux",
                    "auxpass",
                    "advcl",
                    "ccomp",
                    "xcomp",
                    "relcl",
                    "parataxis",
                    "nsubjpass",
                }
                for x in t.sent
            ):
                continue
            subjects = [x for x in t.head.children if x.dep_ == "nsubj"]
            if len(subjects) != 1:
                continue
            s = subjects[0]
            if s.pos_ not in {"NOUN", "PROPN"} or s.i >= t.head.i:
                continue
            if any(
                x != s and x.dep_ not in {"compound", "det", "amod", "poss", "case"}
                for x in s.subtree
            ):
                continue
            if any(x.pos_ == "PRON" for x in s.subtree):
                continue
            start = s.left_edge.idx
            end = s.right_edge.idx + len(s.right_edge)
            if start < cuts[j - 1] or end > t.head.idx:
                continue
            sub = doc.text[start:end]
            rendered[j] = sub + " " + rendered[j]
        rendered[j - 1] = rendered[j - 1][: -len(link.text)].rstrip()
        changes.append([j, start, end, link.idx, lo])
    return rendered, changes


def run(lab):
    import spacy

    nlp = spacy.load("en_core_web_sm")
    assert spacy.__version__ == "3.8.7" and nlp.meta["version"] == "3.8.0"
    for phrase, expected in [
        (
            "Mara arrived and paid for the bike.",
            ["Mara arrived", "Mara paid for the bike."],
        ),
        (
            "Mara arrived and Sasha paid for the bike.",
            ["Mara arrived", "Sasha paid for the bike."],
        ),
        (
            "Mara did not arrive and pay for the bike.",
            ["Mara did not arrive and pay for the bike."],
        ),
        (
            "Mara and Jane arrived. She collected the bicycle.",
            ["Mara and Jane arrived.", "She collected the bicycle."],
        ),
    ]:
        assert repair(nlp(phrase))[0] == expected
    for text in (
        "She arrived and paid.",
        "Mara and Jane arrived and paid.",
        "Mara planned to arrive and pay.",
        "Mara might have arrived and paid.",
    ):
        assert not any(z[2] for z in repair(nlp(text))[1])
    records = json.loads((lab / "records.json").read_text())
    cases = json.loads((lab / "views.json").read_text())
    groups = {}
    rows = []
    for r, doc in zip(
        records, nlp.pipe((x["line"] for x in records), batch_size=64), strict=True
    ):
        updated, edits = repair(doc)
        name = r["name"]
        groups.setdefault(name, []).extend(updated)
        for j, start, end, link, lo in edits:
            assert link < lo and start <= end <= link
            if end:
                assert updated[j].startswith(r["line"][start:end] + " ")
        rows.append(
            [name, r["slot"], len(edits), sum(bool(x[2]) for x in edits), edits]
        )
    for name, x in cases.items():
        assert (
            len(x["split"]) == len(groups[name])
            and len("\n".join(groups[name])) <= 16000
        )
    (lab / "subjects.json").write_text(json.dumps([groups, rows]))
    checksum = hashlib.sha256((lab / "subjects.json").read_bytes()).hexdigest()
    (lab / "subject-seal.csv").write_text(f"file,sha256\nsubjects.json,{checksum}\n")
    print("changes, copies", sum(x[2] for x in rows), sum(x[3] for x in rows))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
