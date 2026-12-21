"""Assign an address, relation and assertion status to each source time independently."""

import json
import re
import sys
from pathlib import Path

REQUEST = re.compile(
    r"[,;:—]\s*(?:(?:and|so|but)\s+)?(?=(?:what|why|when|how|where|should|could|can|do|did|would|is|are|will|which)\b)",
    re.IGNORECASE,
)
QUESTION = re.compile(
    r"^(?:what|why|when|how|where|should|could|can|do|did|would|is|are|will|which|was|were|has|have|had|does)\b",
    re.IGNORECASE,
)
NEG = re.compile(
    r"\b(?:no|never|not|neither|without|cancelled|canceled|didn['’]t|\w+n['’]t)\b",
    re.IGNORECASE,
)
HYP = re.compile(
    r"\b(?:if|unless|assuming|suppose|hypothetical|imagining|would|could|might|possibly|perhaps|maybe)\b",
    re.IGNORECASE,
)
REVIEW = re.compile(
    r"\b(?:correction|incorrect|wrong|mistaken|actually meant|rather than|instead|retracted|unsure|allegedly|reportedly|according to|claims?|said|or)\b|[“”\"]",
    re.IGNORECASE,
)
LIMIT = re.compile(
    r"\b(before|after|by|until|since|from|through|prior to|as of)\s*$", re.IGNORECASE
)
SCHEDULE = re.compile(
    r"\b(?:scheduled|rescheduled|booked|set|planned|expected|intended|arranged|slated) (?:to \w+ )?for\s*$",
    re.IGNORECASE,
)
DEADLINE = re.compile(
    r"\b(?:deadline|cutoff|due)(?: was| is)?(?: on| by| of| for)?\s*$", re.IGNORECASE
)
RELATIVE = re.compile(
    r"\b(?:that|which|who|where|when|after|since|before|while|during|given|because|considering)\b",
    re.IGNORECASE,
)
CLOCK = re.compile(
    r"\b(?:\d{1,2}:\d{2}(?:\s*[AP]M)?|(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten) minutes? (?:ago|back))\b",
    re.IGNORECASE,
)
END = {"finish", "complete", "end", "conclude", "finalize", "wrap"}
PLAN = {
    "schedule",
    "reschedule",
    "book",
    "plan",
    "intend",
    "expect",
    "propose",
    "hope",
    "aim",
    "want",
    "anticipate",
    "arrange",
}
DECIDE = {"decide", "choose", "cancel", "reschedule", "schedule", "book"}
AUX = {"be", "have", "do", "get"}


def attachment(tokens, start, end):
    """Follow the syntactic governor of this span. Never borrow the other date."""
    hits = [i for i, (x, w, *_) in enumerate(tokens) if start <= x < end]
    if not hits:
        return None, None
    roots = [i for i in hits if tokens[i][-1] not in hits]
    i = (roots or hits)[0]
    nominal = None
    seen = set()
    while i not in seen:
        seen.add(i)
        _x, _w, _lemma, tag, dep, parent = tokens[i]
        if i not in hits:
            if tag.startswith("NN") and nominal is None:
                nominal = i
            if tag.startswith("VB"):
                return i, nominal
            if dep in ("conj", "parataxis", "advcl"):
                break
        i = parent
    return None, nominal


def read(row, tokens):
    _, _, _, old, issue, _, text, start, end = row
    v, n = attachment(tokens, start, end)
    prefix = text[:start]
    head = tokens[v] if v is not None else None
    noun = tokens[n] if n is not None else None
    # A dated object under "can you find..." is not a dated request to find it.
    verb = head[2].casefold() if head else ""
    past = bool(head and head[3] in ("VBD", "VBN"))
    aux = [t[2].casefold() for t in tokens if t[5] == v and t[4] in ("aux", "auxpass")]
    verb_before = bool(head and head[0] < start)
    window = text[:end]
    tail = REQUEST.search(text, end)
    part = text[: tail.start()] if tail else text
    interrogative = bool(QUESTION.match(part.strip()) or "?" in part)
    if issue == "report_clock":
        mode = "metadata"
    elif NEG.search(part):
        mode = "negative_or_cancelled"
    elif REVIEW.search(part):
        mode = "review"
    elif (
        HYP.search(part)
        or any(
            t[1].lower() == "may"
            and t[3] == "MD"
            and t[0] < len(part)
            and not start <= t[0] < end
            for t in tokens
        )
    ) and not interrogative:
        mode = "conditional"
    elif interrogative:
        mode = (
            "presupposed"
            if RELATIVE.search(window) and verb_before and past
            else "question"
        )
    elif head and (head[4] in ("relcl", "acl", "advcl") or RELATIVE.search(prefix)):
        mode = "embedded"
    elif head and past and any(t[4].startswith("nsubj") and t[5] == v for t in tokens):
        mode = "statement"
    else:
        mode = "mention"
    if issue == "report_clock":
        role = "unknown"
    elif DEADLINE.search(prefix):
        role = "deadline"
    elif SCHEDULE.search(prefix):
        role = "scheduled"
    elif LIMIT.search(prefix):
        role = "by_bound"
    elif old != "unknown":
        role = old
    elif noun and noun[2].lower() in ("deadline", "cutoff"):
        role = "deadline"
    elif verb in DECIDE and past and re.search(r"\bon\s*$", prefix, re.IGNORECASE):
        role = "decision"
    elif verb in PLAN or set(aux) & {"will", "shall", "would", "might", "may"}:
        role = "scheduled"
    elif verb in END and (not noun or noun[4] in ("dobj", "nsubjpass")):
        role = "completed"
    elif (
        head
        and (past or "do" in aux)
        and verb not in AUX
        or head
        and verb == "do"
        and past
        and head[4] == "relcl"
    ):
        role = "occurred"
    else:
        role = "unknown"
    if (
        role in ("scheduled", "deadline", "by_bound", "unknown", "decision")
        and mode == "statement"
    ):
        mode = "constraint_or_other"

    def address(t):
        return [t[0], t[0] + len(t[1]), t[2]] if t else None

    args = {
        k: [address(t) for t in tokens if t[5] == v and t[4] in ds]
        for k, ds in [
            ("subjects", ("nsubj", "nsubjpass")),
            ("objects", ("dobj", "attr", "oprd")),
        ]
    }
    return dict(
        role=role,
        mode=mode,
        predicate=address(head),
        nominal=address(noun),
        **args,
        span=[start, end],
        source_issue=issue,
        needs=["bind_event", "check_evidence"],
        value=None,
    )


def ingest(prior, out):
    traces = dict(map(json.loads, (out / "tokens.jsonl").read_text().splitlines()))
    (out / "typed").mkdir()
    (out / "frames").mkdir()
    for path in sorted((prior / "typed").glob("*.json")):
        rows = json.loads(path.read_text())
        frames = {}
        for i, r in enumerate(rows):
            if r[1] != "date":
                continue
            f = read(r, traces[r[6]])
            frames[i] = f
            r[3:5] = [f["role"], f["mode"]]
        (out / "typed" / path.name).write_text(json.dumps(rows))
        (out / "frames" / path.name).write_text(json.dumps(frames))
    (out / "plans.json").write_bytes((prior / "plans.json").read_bytes())


if __name__ == "__main__":
    ingest(*map(Path, sys.argv[1:]))
