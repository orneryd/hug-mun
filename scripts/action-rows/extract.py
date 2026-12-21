"""Convert reports to provisional predicate spans. All offsets are Unicode offsets."""

import json
import sys
from pathlib import Path

import en_core_web_sm
import spacy


def span(t):
    return [t.idx, t.idx + len(t)] if t is not None else []


def frames(doc):
    for sent in doc.sents:
        heads = [t for t in sent if t.pos_ == "VERB"]
        for h in heads:
            kids = list(h.children)
            who = next((t for t in kids if t.dep_ in {"nsubj", "csubj"}), None)
            what = next(
                (t for t in kids if t.dep_ in {"dobj", "obj", "nsubjpass", "attr"}),
                None,
            )
            for agent in kids:
                if agent.dep_ == "agent":
                    who = next((t for t in agent.children if t.dep_ == "pobj"), who)
            # Contiguous quote around this predicate. Keep governing context separate.
            tokens = [h]
            for child in kids:
                if child.dep_ not in {
                    "conj",
                    "advcl",
                    "ccomp",
                    "relcl",
                    "parataxis",
                    "xcomp",
                }:
                    tokens.extend(child.subtree)
            lo = max(sent.start_char, min(t.idx for t in tokens))
            hi = min(sent.end_char, max(t.idx + len(t) for t in tokens))
            chain = [h, *h.ancestors]
            flags = []
            if "?" in sent.text:
                flags.append("question")
            if any(t.dep_ == "neg" for v in chain for t in v.children):
                flags.append("negative_cue")
            if any(
                v.lemma_.casefold()
                in {"plan", "expect", "hope", "intend", "want", "schedule", "propose"}
                or any(t.tag_ == "MD" for t in v.children)
                for v in chain
            ):
                flags.append("modal_cue")
            if h.dep_ not in {"ROOT", "conj"}:
                flags.append("embedded")
            yield [lo, hi, *span(h), h.lemma_, span(who), span(what), flags]


def run(src, out, shard, n):
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    paths = sorted(src.glob("*.json"), key=lambda p: (-p.stat().st_size, p.name))
    assert len(paths) == 100
    for path in paths[shard::n]:
        target = out / path.name
        if target.exists():
            continue
        reports = json.loads(path.read_text())["reports"]
        texts = [r["text"] for r in reports]
        data = {}
        for r, doc in zip(reports, nlp.pipe(texts, batch_size=32), strict=True):
            assert doc.text == r["text"]
            data[r["id"]] = list(frames(doc))
        scratch = target.with_suffix(".part")
        scratch.write_text(json.dumps(data, separators=(",", ":")))
        scratch.rename(target)
        print(path.stem, len(reports), sum(map(len, data.values())), flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
