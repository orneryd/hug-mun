"""Request a particular detail, preserving source-role and challenge pointers."""

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import snowballstemmer
from activity import family
from build_links import SKIP
from dialogue_pack import chats
from measured_spans import tokenize
from page import Reader
from requests_follow import parts

ARMS = ("subject", "exchange", "user", "local")
CAPS = (96, 120)
STEM = snowballstemmer.stemmer("english")
WORD = re.compile(r"[^\W_]+")
BREAK = re.compile(r"(?<=[.!?;])(?=\s)|\n+|\b(?:whereas|but)\b", re.IGNORECASE)
HEDGE = re.compile(
    r"\b(?:if|could|should|may|might|would|probably|possibly|perhaps|suppose|assume|expect|plan|scheduled|will|allegedly|reported)\b",
    re.IGNORECASE,
)
DENY = re.compile(
    r"\b(?:no|none|never|not|unknown|unavailable|unspecified|unclear|missing|cannot|unconfirmed)\b|n['’]t\b",
    re.IGNORECASE,
)
KIND = {
    "money": r"\b(?:price|costs?|costing|paid|pay|spend|spent|budget|dollars?|fee|expenses?|salary)\b|[$€£]",
    "ratio": r"\b(?:percent(?:age)?|proportion|fraction)\b|%",
    "duration": r"\b(?:how long|duration|elapsed|how many (?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)|response time|latency)\b",
    "bytes": r"\b(?:memory usage|storage space|file size|bytes?|kb|mb|gb|tb)\b",
    "when": r"\b(?:when|deadline|due date|date|what time|which time|time of day)\b",
    "count": r"\b(?:how many|number of|count of)\b",
    "identifier": r"\b(?:serial number|identifier|license plate|registration number|tracking number)\b",
    "reason": r"\b(?:why|rationale|reason|motivation|justify|justification)\b",
}
KIND = {k: re.compile(v, re.IGNORECASE) for k, v in KIND.items()}
REASONS = re.compile(
    r"\b(?:because|since|due to|in order to|so that|reason|motivation|rationale|therefore|as a result of)\b",
    re.IGNORECASE,
)
WEAK = {
    "exact",
    "specific",
    "particular",
    "detail",
    "details",
    "full",
    "name",
    "given",
    "relevant",
    "actual",
    "initial",
    "mention",
    "mentioned",
    "tell",
    "remind",
    "say",
    "said",
    "explain",
    "provide",
    "give",
    "show",
    "share",
    "know",
    "remember",
    "use",
    "ask",
    "previously",
    "discuss",
    "discussed",
    "conversation",
    "question",
    "answer",
    "thing",
    "something",
    "project",
    "user",
    "information",
    "talk",
    "describe",
    "need",
    "want",
    "handle",
    "help",
    "understand",
    "include",
    "learn",
}


@lru_cache(maxsize=120000)
def stem(w):
    return STEM.stemWord(w.casefold())


def words(text):
    return frozenset(
        stem(w)
        for w in WORD.findall(text.casefold())
        if w not in SKIP and (len(w) > 2 or w.isdigit())
    )


def compile_request(text, ts):
    allowed = {t for check in parts(text, ts) for _, _, t in check}
    content = []
    for j, (p, n, lemma, pos, dep, head, _) in enumerate(ts):
        raw = text[p : p + n].casefold()
        if raw in allowed and lemma.casefold() not in WEAK and raw not in WEAK:
            content.append((j, stem(raw), pos, p, n))
    kind = next((k for k, v in KIND.items() if v.search(text)), None)
    if kind:
        spans = [x.span() for x in KIND[kind].finditer(text)]
        target = {w for j, w, pos, p, n in content if any(a <= p < b for a, b in spans)}
    else:
        # A wh-determiner's head outranks the first following noun.
        prompts = [
            i for i, t in enumerate(ts) if t[2].casefold() in ("what", "which", "whose")
        ]
        nouns = [(j, w) for j, w, pos, p, n in content if pos == "NOUN"]
        pick = next((w for j, w in nouns if any(ts[i][5] == j for i in prompts)), None)
        if not pick:
            pick = next((w for j, w in nouns if any(i < j for i in prompts)), None)
        target = {pick} if pick else set()
        kind = "attribute" if target else "unknown"
    focus = {w for _, w, _, _, _ in content} - target
    named = {w for _, w, pos, _, _ in content if pos == "PROPN"} - target
    return {
        "kind": kind,
        "target": sorted(target),
        "focus": sorted(focus),
        "names": sorted(named),
        "all_terms": sorted(words(text)),
        "supplied": sorted({(u, v) for _, _, u, v, _ in tokenize(text)}),
    }


PROMPT = re.compile(
    r"\b(?:what|which|whose|why|how many|how much|how long|when|describe|give me|provide|tell me about|share|explain)\b",
    re.IGNORECASE,
)
BROAD = re.compile(
    r"\b(?:summari[zs]e|summary|recap|chronological|sequence|order in which|timeline|overview)\b",
    re.IGNORECASE,
)


def compile_focus(text, ts):
    plan = compile_request(text, ts)
    content = set(plan["focus"]) | set(plan["target"])
    named = {
        stem(text[p : p + n]) for p, n, _, pos, *_ in ts if pos == "PROPN"
    } & content

    def assign(kind="unknown", target=()):
        plan.update(
            kind=kind,
            target=sorted(target),
            focus=sorted(content - set(target)),
            names=sorted(named - set(target)),
        )
        return plan

    if BROAD.search(text):
        return assign()
    m = PROMPT.search(text)
    if not m:
        return assign()
    cue = m[0].lower()
    if (
        cue == "when"
        and text[: m.start()].strip()
        and not re.search(
            r"\b(?:know|me|remember|recall|exactly|roughly|and)\s*$",
            text[: m.start()],
            re.IGNORECASE,
        )
    ):
        return assign()
    if cue in ("why", "when", "how long", "how many", "how much"):
        kind = {
            "when": "when",
            "why": "reason",
            "how long": "duration",
            "how many": "count",
            "how much": "unknown",
        }[cue]
        if cue == "how many" and KIND["duration"].match(text, m.start()):
            kind = "duration"
        if cue == "how much":
            kind = next(
                (
                    k
                    for k in ("money", "bytes", "duration", "ratio")
                    if KIND[k].search(text[m.end() :])
                ),
                kind,
            )
        target = {w for w in content if w in words(cue)}
        return assign(kind, target)
    for p, n, lemma, pos, dep, *_ in ts:
        if p < m.end():
            continue
        if pos == "VERB" and dep in ("nsubj", "nsubjpass"):
            pos = "NOUN"
        if pos in ("SCONJ", "ADP", "VERB") and lemma not in WEAK:
            break
        if pos != "NOUN" or dep == "compound" or lemma.lower() in WEAK:
            continue
        phrase = text[m.end() : p + n]
        kind = next(
            (
                k
                for k in (
                    "identifier",
                    "duration",
                    "bytes",
                    "when",
                    "money",
                    "ratio",
                    "reason",
                )
                if KIND[k].search(phrase)
            ),
            None,
        )
        if lemma.lower() == "date":
            kind = "when"
        if lemma.lower() in ("number", "count"):
            kind = kind or "count"
        word = stem(text[p : p + n])
        return assign(kind or "attribute", {word})
    return assign()


def applies(p, terms):
    # Sharing a word is a lead, never a canonical identity.
    return len(terms.intersection(p["focus"])) >= min(2, len(p["focus"])) and (
        not p["names"] or bool(terms.intersection(p["names"]))
    )


def units(text):
    start = 0
    for m in BREAK.finditer(text):
        if m.start() > start:
            yield start, m.start()
        start = m.end()
    if start < len(text):
        yield start, len(text)


def unit_type(u):
    return "count" if u.startswith("count-") else family(u)


def segments(text):
    result = []
    for a, b in units(text):
        piece = text[a:b]
        if not piece.strip():
            continue
        tags = tuple(
            k for k, m in (("qualified", HEDGE), ("negative", DENY)) if m.search(piece)
        )
        question = "?" in piece
        result.append((a, b, words(piece), tags, question))
    return result


def inspect(p, text, spans, src):
    target = p["target"]
    supplied = set(map(tuple, p["supplied"]))
    for a, b, vocab, tags, question in spans:
        if question:
            continue
        piece = text[a:b]
        if p["kind"] == "attribute":
            if not vocab.intersection(target) or not vocab.difference(p["all_terms"]):
                continue
            x = next((m for m in WORD.finditer(piece) if stem(m[0]) in target), None)
            if not x:
                continue
            candidates = [(x.start(), x.end(), "attribute", None)]
        elif p["kind"] == "reason":
            candidates = [
                (m.start(), m.end(), "reason", None) for m in REASONS.finditer(piece)
            ]
        else:
            if not any(ch.isdigit() for ch in piece):
                continue
            candidates = [
                (lo, hi, u, v)
                for lo, hi, u, v, _ in tokenize(piece)
                if unit_type(u) == p["kind"] and (u, v) not in supplied
            ]
        for lo, hi, u, v in candidates:
            left, right = max(a, a + lo - 120), min(b, a + hi + 120)
            around = words(text[left : a + lo] + " " + text[a + hi : right])
            if p["kind"] == "count":
                around = around | words(piece[lo:hi])
            local = applies(p, around)
            yield [src, a + lo, a + hi, left, right, u, v, list(tags), local]


def read(p, pairs, docs, get_spans, challenged):
    trace = {"subjects": [], "evidence": [], "decision": None}
    if not p["focus"] or p["kind"] == "unknown":
        trace["unsupported"] = True
        return trace
    for j, (uid, reply) in enumerate(pairs):
        keys = [x for x in (uid, reply) if x]
        scope = frozenset().union(*(docs[x][1] for x in keys))
        if not applies(p, scope):
            continue
        trace["subjects"].append(j)
        for x in keys:
            text = docs[x][0]
            for lead in inspect(p, text, get_spans(x), x):
                assert text[lead[1] : lead[2]]
                trace["evidence"].append([j, lead, x == uid, uid in challenged])
    return trace


def state(trace, arm, cap):
    if trace.get("unsupported"):
        return "unparsed", []
    if not any(j < cap for j in trace["subjects"]):
        return "no_subject", []
    if arm == "subject":
        return "subject", []
    leads = [
        i
        for i, (j, lead, user, _) in enumerate(trace["evidence"])
        if j < cap and (arm == "exchange" or (lead[-1] and (arm == "local" or user)))
    ]
    return ("candidate" if leads else "no_detail"), leads


def history(s, base, dest, syntax, k, ts, compiler):
    file = k + ".json"
    questions = json.loads((base / "input" / file).read_text())["questions"]
    with np.load(base / "orders" / (k + ".npz")) as f:
        m = f["mention"]
    r = Reader(s / "chain-reader-v1/final/chains", k)
    ids = {t["role"][0] + str(i): t["content"] for i, t in enumerate(ts, 1)}
    pages = [[(r.keys[i], r.replies[i]) for i in order[: max(CAPS)]] for order in m]
    docs = {
        x: (ids[x], words(ids[x]))
        for x in sorted({x for page in pages for pair in page for x in pair if x})
    }

    @lru_cache(maxsize=600)
    def get_spans(uid):
        return segments(docs[uid][0])

    results = []
    for i, (q, page) in enumerate(zip(questions, pages, strict=True)):
        plan = compiler(q["text"], syntax.pop((k, i)))
        result = read(plan, page, docs, get_spans, r.challenges)
        result["request"] = plan
        results.append(result)
    get_spans.cache_clear()
    assert len(results) == 20
    (dest / file).write_text(json.dumps(results, sort_keys=True, separators=(",", ":")))


def run(s, out, compiler):
    base = s / "distinct-evidence-v1/replay"
    syntax = {
        (k, i): ts
        for k, i, ts in json.loads(
            (s / "bound-reader-v1/parsed/requests.json").read_text()
        )
    }
    dest = out / "requests"
    dest.mkdir(parents=True)
    for k, ts, _ in chats(s, False):
        history(s, base, dest, syntax, k, ts, compiler)
        print(k, flush=True)
    assert not syntax


if __name__ == "__main__":
    run(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        {"base": compile_request, "focus": compile_focus}[sys.argv[3]],
    )
