"""Parse a list of (source position, text) tuples. This module has no question input."""

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

SUBJECT = {"nsubj", "nsubjpass", "csubj"}
TARGET = {"dobj", "pobj", "attr", "oprd", "dative", "acomp"}
SPLIT = {"conj", "parataxis", "advcl", "ccomp"}
NEG = {"not", "never", "no", "n't", "cannot"}
MODAL = {
    "plan",
    "intend",
    "want",
    "hope",
    "consider",
    "might",
    "may",
    "could",
    "would",
    "should",
    "will",
    "wish",
    "try",
    "need",
}


def short(tokens, n=72):
    return " ".join(t.text for t in tokens if not t.is_space)[:n].strip()


def phrase(t, doc):
    if t is None:
        return ""
    lo = t.i
    while (
        lo > t.sent.start
        and lo > t.i - 6
        and doc[lo - 1].dep_
        in {"compound", "amod", "nummod", "poss", "flat", "quantmod"}
    ):
        lo -= 1
    return short(doc[lo : t.i + 1])


def extract(pos, doc):
    for sent in doc.sents:
        cuts = [sent.start]
        for t in sent:
            if t.pos_ == "VERB" and t.dep_ in SPLIT and t.i > sent.start:
                first = min(
                    [t.i]
                    + [
                        c.left_edge.i
                        for c in t.children
                        if c.dep_ in SUBJECT | {"aux", "auxpass", "neg"}
                    ]
                )
                if first > cuts[-1]:
                    cuts.append(first)
        for lo, hi in zip(cuts, cuts[1:] + [sent.end], strict=True):
            span = doc[lo:hi]
            if not span.text.strip():
                continue
            actor = next((t for t in span if t.dep_ in SUBJECT), None)
            verb = next((t for t in span if t.pos_ == "VERB"), None)
            if verb is None:
                verb = next((t for t in span if t.pos_ == "AUX"), None)
            obj = next((t for t in span if t.dep_ in TARGET), None)
            words = [
                t.lemma_.lower() for t in span if not t.is_punct and not t.is_space
            ]
            if not words:
                continue
            mode = (
                "question"
                if sent.text.rstrip().endswith("?")
                else "negative"
                if NEG.intersection(words)
                else "modal"
                if MODAL.intersection(words)
                else "report"
            )
            tags = " ".join(
                dict.fromkeys(
                    t.lemma_.lower()
                    for t in span
                    if t.pos_ in {"NOUN", "PROPN", "ADJ", "VERB", "NUM"}
                    and not t.is_stop
                )
            )
            # These are mentions, never authoritative changes. Keep offsets into the original text.
            yield {
                "key": str(pos) + "." + str(span.start_char),
                "src": pos,
                "start": span.start_char,
                "stop": span.end_char,
                "mode": mode,
                "actor": phrase(actor, doc),
                "action": verb.lemma_.lower() if verb is not None else "",
                "target": phrase(obj, doc),
                "terms": tags[:300],
                "detail": re.sub(r"\s+", " ", span.text).strip()[:144],
            }


def init():
    global nlp
    import spacy

    nlp = spacy.load("en_core_web_sm", exclude=["ner"])
    assert nlp.meta["version"] == "3.8.0"


def parse(pair):
    path, folder = pair
    rows = json.loads(path.read_text())
    dest = folder / path.with_suffix(".jsonl").name
    if dest.exists():
        return path.stem, len(rows), "cached"
    count = 0
    with dest.with_suffix(".tmp").open("w") as out:
        for (pos, text), doc in zip(
            rows, nlp.pipe((x[1] for x in rows), batch_size=96), strict=True
        ):
            assert text == doc.text
            for entry in extract(pos, doc):
                print(
                    json.dumps(entry, ensure_ascii=False, separators=(",", ":")),
                    file=out,
                )
                count += 1
    dest.with_suffix(".tmp").replace(dest)
    return path.stem, len(rows), count


if __name__ == "__main__":
    from concurrent.futures import as_completed

    paths = sorted(Path(sys.argv[1]).glob("*.json"), key=lambda p: p.stat().st_size)
    with ProcessPoolExecutor(max_workers=4, initializer=init) as pool:
        jobs = [pool.submit(parse, (path, Path(sys.argv[2]))) for path in paths]
        for f in as_completed(jobs):
            print(*f.result(), flush=True)
