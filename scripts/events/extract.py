"""Create source-linked event cues without reading queries or gold annotations."""
from pathlib import Path
import json
import sys
import time

ROLES = {"nsubj": "subject", "nsubjpass": "subject", "dobj": "object",
         "pobj": "object", "attr": "object", "dative": "object", "oprd": "object",
         "aux": "modifier", "auxpass": "modifier", "neg": "modifier", "prt": "modifier"}
ENTITIES = {"DATE": "when", "TIME": "when", "GPE": "where", "LOC": "where", "FAC": "where"}


def extract(doc):
    """Return sentence-level cues. A grammatical subject need not be an agent."""
    sentences = []
    for sent in doc.sents:
        verbs = [t for t in sent if t.pos_ == "VERB" or (t.pos_ == "AUX" and t.dep_ == "ROOT")]
        if not verbs:
            continue
        fields = {}
        for token in sent:
            if token.is_space or token.is_punct:
                continue
            role = ENTITIES.get(token.ent_type_)
            if role is None:
                if token in verbs:
                    role = "action"
                elif token.dep_ in ROLES:
                    role = ROLES[token.dep_]
                elif token.pos_ in ("PROPN", "NOUN", "NUM", "ADJ"):
                    role = "detail"
            if role:
                fields[token.i] = (token.idx, token.idx + len(token), role)
        labels = {v[2] for v in fields.values()}
        weight = (3 * ("when" in labels) + 2 * ("where" in labels)
                  + 2 * any(v.tag_ in ("VBD", "VBN") for v in verbs)
                  + ("subject" in labels))
        sentences.append((weight, sent.start_char, sent.end_char, fields))
    if not sentences:
        return {"sentences": [], "spans": [], "text": doc.text}
    chosen = sorted(sentences, key=lambda s: (-s[0], s[1]))[:2]
    fields = {i: v for _, _, _, tags in chosen for i, v in tags.items()}
    priority = {"modifier": 0, "action": 1, "when": 2, "where": 2, "subject": 3,
                "object": 4, "detail": 5}
    keep = sorted(fields, key=lambda i: (priority[fields[i][2]], i))[:40]
    spans = [fields[i] for i in sorted(keep)]
    text = " ".join(doc.text[a:b] for a, b, _ in spans)
    return dict(sentences=sorted((a, b) for _, a, b, _ in chosen), spans=spans, text=text)


def main(source, dest):
    import spacy
    t0 = time.perf_counter()
    nlp = spacy.load("en_core_web_sm")
    assert nlp.meta["version"] == "3.8.0"
    turns = json.loads(source.read_text())["turns"]
    assert all(v["role"] == "user" for v in turns.values())
    stream = (v["text"] for v in turns.values())
    started = time.perf_counter()
    with dest.open("x") as out:
        for i, (key, doc) in enumerate(zip(turns, nlp.pipe(stream, batch_size=64), strict=True), 1):
            assert doc.text == turns[key]["text"]
            out.write(json.dumps(dict(id=key, **extract(doc)), separators=(",", ":")) + "\n")
            if i % 2000 == 0:
                print(i, round(time.perf_counter()-started, 2), flush=True)
    print("setup_s", round(started-t0, 3), "extract_s", round(time.perf_counter()-started, 3),
          "messages", i, flush=True)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
