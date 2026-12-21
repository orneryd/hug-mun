"""Index grammatical leads. All spans are absolute Unicode offsets in one source."""

import math
import re
from collections import defaultdict

from activity import family, roles
from measured_spans import topics

GROUPS = {
    "deadline": {"deadline", "due", "cutoff"},
    "scheduled": {
        "plan",
        "arrange",
        "schedule",
        "reschedule",
        "expect",
        "intend",
        "propose",
        "book",
    },
    "completed": {"complete", "finish", "end", "conclude", "finalize"},
    "started": {"start", "begin", "launch"},
    "deviation": {"delay", "late", "early", "postpone", "behind", "ahead"},
    "duration": {"long", "last", "take", "duration", "spend", "elapsed"},
}
IGNORED = {
    "have",
    "get",
    "be",
    "do",
    "tell",
    "say",
    "mention",
    "ask",
    "give",
    "show",
    "know",
    "list",
}
ARG = {
    "nsubj": "actor",
    "csubj": "actor",
    "nsubjpass": "object",
    "dobj": "object",
    "obj": "object",
    "attr": "object",
    "dative": "recipient",
    "iobj": "recipient",
}


def relation_words(words):
    return sorted(k for k, v in GROUPS.items() if set(words) & v)


def path(tokens, lo, hi):
    hit = {i for i, t in enumerate(tokens) if t[0] < hi and lo < t[0] + t[1]}
    roots = [i for i in sorted(hit) if tokens[i][5] not in hit or tokens[i][5] == i]
    if not roots:
        return []
    i = roots[0]
    seen = []
    while i not in seen:
        seen.append(i)
        if tokens[i][3] in ("VERB", "AUX"):
            break
        i = tokens[i][5]
    return seen


def frame(tokens, root, base):
    def address(i):
        a, n, lemma, *_ = tokens[i]
        return [base + a, base + a + n, lemma.casefold()]

    args = defaultdict(list)
    args["action"].append(address(root))
    for i, t in enumerate(tokens):
        dep = t[4]
        if t[5] != root or i == root:
            continue
        if dep in ARG:
            args[ARG[dep]].append(address(i))
        if dep in ("agent", "prep", "dative"):
            label = (
                "actor"
                if dep == "agent"
                else "recipient"
                if t[2].casefold() == "to"
                else None
            )
            if label:
                args[label].extend(
                    address(j)
                    for j, v in enumerate(tokens)
                    if v[5] == i and v[4] == "pobj"
                )
        if dep == "neg" or t[6] == "MD":
            args["qualification"].append(address(i))
    return dict(args)


def bind(x, ts, text):
    src, lo, hi, unit, _, _, qual, _, base, end, quote = x
    assert base <= lo < hi <= end and text[lo:hi] == quote
    route = path(ts, lo - base, hi - base)
    root = route[-1] if route and ts[route[-1]][3] in {"VERB", "AUX"} else None
    args = frame(ts, root, base) if root is not None else {}
    words = {ts[i][2].casefold() for i in route}
    if root is not None:
        words.update(
            t[2].casefold()
            for t in ts
            if t[5] == root and t[4] in ("advmod", "acomp", "attr", "nsubj", "aux")
        )
    cues = relation_words(words)
    prefix = text[base:lo]
    if re.search(
        r"\b(?:deadline|due|cutoff)(?:\s+(?:is|was|by|on|for)){0,2}\s*$",
        prefix,
        re.IGNORECASE,
    ):
        cues = ["deadline"]
    elif re.search(r"\bby\s*$", prefix, re.IGNORECASE):
        cues = ["by_bound"]
    elif re.search(r"\b(?:before|after|since|until)\s*$", prefix, re.IGNORECASE):
        cues = [prefix.split()[-1].casefold()]
    flags = []
    warnings = []
    if root is not None:
        owner = root
        owners = [root]
        for _ in range(3):
            if ts[owner][4] not in ("xcomp", "ccomp"):
                break
            owner = ts[owner][5]
            if owner in owners:
                break
            owners.append(owner)
        for i, t in enumerate(ts):
            lemma = t[2].casefold()
            mode = None
            if i in owners:
                if lemma in GROUPS["scheduled"]:
                    mode = "planned"
                elif lemma in ("cancel", "abandon", "retract", "deny"):
                    mode = "cancel_or_deny"
                elif lemma in GROUPS["completed"] and i != root:
                    mode = "completion_context"
            if t[5] in owners and t[4] == "neg":
                mode = "negative"
            if t[5] in owners and t[6] == "MD":
                mode = "modal"
            if mode:
                flags.append(mode)
                warnings.append([mode, base + t[0], base + t[0] + t[1]])

    if qual:
        flags.append("source_cue")
    if "qualification" in args:
        flags.append("predicate_cue")
    if "?" in text[base:end]:
        flags.append("interrogative")
    if not args:
        flags.append("no_predicate")
    if unit == "calendar" and x[4].startswith("?"):
        flags.append("year_open")
    if re.search(r"\btime anchor(?: of)?\s*$", prefix, re.IGNORECASE):
        flags.append("metadata")
    return {
        "source": src,
        "span": [lo, hi],
        "clause": [base, end],
        "roles": args,
        "temporal": cues,
        "flags": flags,
        "warnings": warnings,
    }


def plan(text, ts):
    actions = [frame(ts, i, 0) for i, t in enumerate(ts) if t[3] == "VERB"]
    words = {t[2].casefold() for t in ts}
    return {
        "terms": sorted(topics(text)),
        "units": sorted(roles(text)),
        "actions": actions,
        "temporal": relation_words(words)
        + sorted(words & {"before", "after", "since", "until"}),
    }


def aligned(request, args):
    def terms(f, k):
        return {
            v[2]
            for v in f.get(k, [])
            if v[2] not in IGNORED
            and v[2]
            not in (
                "it",
                "he",
                "she",
                "they",
                "them",
                "him",
                "her",
                "who",
                "what",
                "which",
                "you",
                "we",
                "i",
            )
        }

    best = 0
    for f in request:
        if not terms(f, "action") & terms(args, "action"):
            continue
        matched = sum(
            bool(terms(f, k) & terms(args, k)) for k in ("actor", "object", "recipient")
        )
        best = max(best, 1 + matched)
    return best


def features(q, x, binding):
    # Each positive term changes priority only. Missing fields remain addressable.
    return [
        min(4, len(set(x[5]) & set(q["terms"]))),
        int(family(x[3]) in q["units"]),
        aligned(q["actions"], binding["roles"]),
        int(bool(set(q["temporal"]) & set(binding["temporal"]))),
    ]


def scores(rank, features):
    local, kind, act, when = features
    prior = -math.log2(1 + rank)
    lex = prior + local
    typed = lex + 2 * kind
    return [prior, lex, prior + 2 * kind, typed, typed + act + 2 * when]
