"""Request parts and possible responses with source-local code-point offsets."""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from dialogue_pack import chats
from inventory import addresses
from measure import save
from pack_source import dump
from page import Reader
from read_slot import words
from span_index import boundaries

VERB = r"(?:add|check|compare|create|describe|design|develop|draft|explain|find|give|help|identify|include|list|make|outline|plan|provide|recommend|review|share|show|suggest|summari[sz]e|tell|update|write)"
ASK = re.compile(
    r"^[\W\d]*(?:(?:please|also)\s+)?(?:"
    + VERB
    + r"\b|(?:can|will|would|could) you\b|(?:how|when|who|which|where|what|why)\b|i (?:need|want|would like)\b)",
    re.IGNORECASE,
)
BREAK = re.compile(
    r";\s+|\s+(?:and|then)\s+(?=(?:please\s+)?(?:"
    + VERB
    + r"|how|when|who|which|where|what|why)\b)",
    re.IGNORECASE,
)


def portions(text):
    for lo, hi in boundaries(text):
        for m in BREAK.finditer(text, lo, hi):
            if lo < m.start():
                yield lo, m.start()
            lo = m.end()
        if lo < hi:
            yield lo, hi


POLITE = re.compile(r"^[\W\d]*please\b[\s,]+\w", re.IGNORECASE)


def parts(text, request, *, polite=True):
    for l, r in portions(text):
        piece = text[l:r].strip()
        if not piece:
            continue
        if request:
            if not (
                piece.endswith("?")
                or ASK.match(piece)
                or (polite and POLITE.match(piece))
            ):
                continue
        elif piece.endswith("?"):
            continue
        terms = words(piece)
        if terms:
            yield l, r, terms


def align(requests, answers, remote):
    """Keep ties up to two leads per request. No truth or uniqueness inference."""
    for user, lo, hi, terms in requests:
        matches = []
        for l, r, span in answers:
            overlap = terms & span
            if len(overlap) < (2 if remote else 1) or not (span - terms):
                continue
            matches.append((-len(overlap), len(span), l, r, sorted(overlap)))
        for _, _, l, r, common in sorted(matches)[:2]:
            yield [user, lo, hi, l, r, common, remote]


def earlier(reader, index, u, i, positions):
    if not i:
        return []
    peers = {
        reader.keys[i - 1],
        *index["paths"].get(u, ()),
        *index["challenges"].get(u, ()),
    }
    return sorted(
        (
            k
            for k in peers
            if positions[k] < i and reader.episode[k] == reader.episode[u]
        ),
        key=positions.get,
        reverse=True,
    )


def build(s, main, out, *, polite=False):
    dest = out / "proposals"
    dest.mkdir(parents=True)
    counts = Counter()
    for scope, turns, _ in chats(s, False):
        name = scope + ".json"
        r = Reader(s / "chain-reader-v1/final/chains", scope)
        idx = json.loads((main / "index" / name).read_text())
        _, docs = addresses(turns)
        pos = {k: i for i, k in enumerate(r.keys)}
        requested = {}
        links = {}
        for i, (u, a) in enumerate(zip(r.keys, r.replies, strict=True)):
            requested[u] = [
                (u, l, h, t)
                for l, h, t in parts(docs[u]["content"], True, polite=polite)
            ]
            counts.update(
                user=1, with_request=int(bool(requested[u])), requests=len(requested[u])
            )
            if not a:
                continue
            reply = list(parts(docs[a]["content"], False))
            direct = list(align(requested[u], reply, False))
            other = [item for k in earlier(r, idx, u, i, pos) for item in requested[k]]
            remote = list(align(other, reply, True))
            links[a] = direct + remote
            counts.update(
                replies=1,
                reply_parts=len(reply),
                direct=len(direct),
                remote=len(remote),
                unlinked=int(not links[a]),
                only_remote=int(bool(remote) and not direct),
            )
        records = {
            u: [[l, h, sorted(t)] for _, l, h, t in items]
            for u, items in requested.items()
            if items
        }
        (dest / name).write_text(dump({"requests": records, "links": links}))
        print(scope, flush=True)
    save(out / "ingest.csv", [dict(counts)])


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
