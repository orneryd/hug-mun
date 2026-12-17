"""Prepare keyword variants from the question and pre-existing vector hits only."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"events"))
from prepare import normalize
from experiment import previous

ARMS = ("base", "short", "stop", "all", "strip", "focus", "expand", "focus_expand")
NUMBERS = "zero one two three four five six seven eight nine ten eleven twelve".split()
COUNT = re.compile(r"\s*(?:\(\s*(?:mention\s+)?|mention\s+only\s+and\s+only\s+)"
                   r"(\d+|"+"|".join(NUMBERS)+r")\s+items(?:\s+in\s+(?:order|total))?\)?[?.!]*\s*$", re.I)


def strip_format(question):
    m = COUNT.search(question)
    if not m:
        return question, None
    number = m.group(1).lower()
    return question[:m.start()], int(number) if number.isdigit() else NUMBERS.index(number)


def filtered(question, stop, short=False, restore=False):
    return " ".join(w for w in re.findall(r"\b\w+\b", question.lower())
                    if (short or len(w) >= 3) and (restore or w not in stop))


def expand(docs, hits, excluded):
    if len(hits) != len(set(hits)) or any(i < 0 or i >= len(docs) for i in hits):
        raise ValueError("invalid vector hits")
    support = Counter(w for i in hits[:5] for w in docs[i] if len(w) >= 3 and w not in excluded)
    freq = Counter(w for doc in docs for w in doc if w in support)
    weights = {w: n*math.log((1+len(docs))/(1+freq[w])) for w, n in support.items() if n >= 2}
    return sorted(weights, key=lambda w: (-weights[w], w))[:5]


def generate(queries, stop, corpora, vectors):
    stripped = [strip_format(q["question"]) for q in queries]
    raw = [q["question"] for q in queries]
    strings = [[filtered(text, stop, short, restore) for text in raw]
               for short, restore in [(False,False),(True,False),(False,True),(True,True)]]
    assert strings[0] == [q["kw"] for q in queries]
    strings.append([filtered(text, stop) for text, _ in stripped])
    groups = [[s.split() for s in normalize(column)] for column in strings]
    freq = Counter(w for words in groups[4] for w in set(words))
    frequent = {w for w, n in freq.items() if 5*n >= len(queries)}
    denied = set(normalize([" ".join(sorted(stop))])[0].split()) | frequent
    for i, (q, hits) in enumerate(zip(queries, vectors, strict=True)):
        base, short, stops, all_terms, core = [col[i] for col in groups]
        focus = [w for w in core if w not in frequent] or core or base
        extra = expand(corpora[q["conv"]], hits, denied | set(all_terms))
        arms = [base, short, stops, all_terms, core, focus, base+extra, focus+extra]
        yield stripped[i][1], arms, extra


def prepare(work, old, event, stop_file):
    load = lambda p: json.loads(p.read_text())
    queries = load(old/"input.json")["queries"]
    data = load(event/"request.json")
    parts = load(old/"sections.json")
    lookup = {v["id"]: v for v in data["items"]}
    docs = {scope: [set(lookup[k]["text"].split()) for k in sum(sections, [])]
            for scope, sections in parts.items()}
    vectors = [f["raw"][0][2] for f in previous(work.name)]
    metadata, requests = [], []
    for i, (count, arms, extra) in enumerate(generate(queries, set(load(stop_file)), docs, vectors)):
        scope = queries[i]["conv"]
        assert " ".join(arms[0]) == data["queries"][i]["kw"]
        assert scope == data["queries"][i]["scope"] and all(arms)
        metadata.append(dict(count=count, arms=arms, extra=extra))
        for j in range(len(ARMS)):
            query = " ".join(arms[(i+j) % len(ARMS)])
            requests.append(dict(scope=scope, kw=query, stem=query, depth=40))
    assert len(requests) == 560
    (work/"queries.json").write_text(json.dumps(metadata))
    (work/"request.json").write_text(json.dumps(dict(
        items=[dict(v, stem=v["text"]) for v in data["items"]], queries=requests)))
    print(len(requests), len(lookup), Counter(m["count"] for m in metadata))


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
