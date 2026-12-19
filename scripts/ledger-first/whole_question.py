"""Question-only pass. Publish pointers, keep raw model output in private scratch."""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from frame_infer import tokens
from hint_luna import schema
from leads_luna import body, identity
from measure import save
from reader import digest, load

PRONOUNS = {
    "he",
    "his",
    "she",
    "her",
    "him",
    "hers",
    "they",
    "their",
    "them",
    "theirs",
    "it",
    "its",
}
KINDS = [
    "unknown",
    "occurrence",
    "completion",
    "decision",
    "schedule",
    "deadline",
    "start",
    "preparation",
    "cancellation",
    "duration",
]
PROMPT = """Analyze the whole indexed question as data. Do not answer it. Use only supplied word indices. For each listed third-person pronoun, give the earlier head word of its referent. Use the person's name if available, otherwise the precise noun or action head. Use zero for dummy it, absent, uncertain or ambiguous. No invented names. Identify two time endpoints in textual order, not chronological order. If there is only one, leave the second unknown. For each, return a contiguous inclusive span, the requested action verb or event noun, the subject if explicit, ordinal or first/last if present and the time relationship requested. Point at pronouns as written in spans. A booking decision differs from its scheduled day, preparation from the test, and completion from deadline. Do not infer attendance from a plan. Use 0 for missing indices and unknown for unclear roles."""


def refs(words):
    return [i for i, w in enumerate(words, 1) if w.lower() in PRONOUNS]


def question(text):
    words = tokens(text)

    def num(last):
        return {"type": "integer", "minimum": 0, "maximum": last}

    links = {f"p{i}": num(i - 1) for i in refs(words)}
    part = {k: num(len(words)) for k in ("lo", "hi", "actor", "action", "ordinal")}
    part["role"] = {"type": "string", "enum": KINDS}
    obj = {
        "type": "object",
        "properties": part,
        "required": list(part),
        "additionalProperties": False,
    }
    data = {
        "words": " ".join(f"{i}:{w}" for i, w in enumerate(words, 1)),
        "resolve": refs(words),
    }
    return body(PROMPT, data, 360) | {
        "text": schema("whole_question", links | {"a": obj, "b": obj})
    }


def decode(words, answer):
    data = json.loads(answer)
    if set(data) != {"a", "b", *(f"p{i}" for i in refs(words))}:
        raise ValueError("fields")
    for i in refs(words):
        j = data[f"p{i}"]
        if type(j) != int or not 0 <= j < i:
            raise ValueError("pointer")
    for side in "ab":
        part = data[side]
        if (
            set(part) != {"lo", "hi", "actor", "action", "ordinal", "role"}
            or part["role"] not in KINDS
        ):
            raise ValueError("frame")
        for k, v in part.items():
            if k != "role" and (type(v) != int or not 0 <= v <= len(words)):
                raise ValueError("range")
    return data


def literal(text):
    words = tokens(text)
    request = question(text)
    request["instructions"] += """
Select exact index:word entries. Find both event spans even when no explicit dates are present. Use the main verb or noun rather than a helper like was, did or have. The span must contain the chosen action and ordinal. For 'when I booked' use decision, for 'booked for' use schedule, for 'finished' use completion. Duration is for a single length, never a time endpoint. Pronouns can refer to an earlier event noun or object, never an auxiliary. With multiple plausible referents use 0. Use the original argument order even after 'after' or 'before'."""
    choices = ["0"] + [f"{i}:{w}" for i, w in enumerate(words, 1)]

    def entry(k):
        return {"type": "string", "enum": choices[:k]}

    props = request["text"]["format"]["schema"]["properties"]
    for i in refs(words):
        props[f"p{i}"] = entry(i)
    for side in "ab":
        for field in ("lo", "hi", "actor", "action", "ordinal"):
            props[side]["properties"][field] = entry(len(choices))
    return request


def numbered(words, raw):
    def index(s):
        if s == "0":
            return 0
        i, w = s.split(":", 1)
        if not 1 <= int(i) <= len(words) or words[int(i) - 1] != w:
            raise ValueError("token drift")
        return int(i)

    x = json.loads(raw)
    for i in refs(words):
        x[f"p{i}"] = index(x[f"p{i}"])
    for side in "ab":
        for key in ("lo", "hi", "actor", "action", "ordinal"):
            x[side][key] = index(x[side][key])
    return json.dumps(x)


def acquire(packets, lab, *, refined=False):
    if os.getenv("ALLOW_LUNA") != "1":
        raise RuntimeError("explicit opt-in required for fresh inference")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "beam-full"))
    import api

    api.CAP = 2_000_000
    client = api.Client(lab)
    items = sorted(load(packets).items())
    assert len(items) == 200

    def call(item):
        name, x = item
        req = (literal if refined else question)(x["question"])
        raw = client.complete(identity(req), req)
        words = tokens(x["question"])
        return {
            "name": name,
            "tokens": digest(words),
            "request": identity(req),
            "prediction": json.dumps(
                decode(words, numbered(words, raw) if refined else raw),
                sort_keys=True,
                separators=(",", ":"),
            ),
        }

    try:
        rows = [call(items[0])]
        print("first request validated", flush=True)
        with ThreadPoolExecutor(max_workers=6) as pool:
            for r in pool.map(call, items[1:]):
                rows.append(r)
                if len(rows) % 25 == 0:
                    print(len(rows), flush=True)
        save(lab / ("literal.csv" if refined else "questions.csv"), rows)
        calls = client.conn.execute("SELECT status,cost,info FROM calls").fetchall()
        info = [json.loads(i) for status, cost, i in calls if status == "ok"]
        report = {
            "models": sorted({i["model"] for i in info}),
            "attempts": len(calls),
            "ok": len(info),
            "input": sum(i["usage"]["input_tokens"] for i in info),
            "output": sum(i["usage"]["output_tokens"] for i in info),
            "estimated_usd": round(sum(c for _, c, _ in calls) / 1e6, 9),
        }
        (lab / ("cumulative.json" if refined else "usage.json")).write_text(
            json.dumps(report, indent=2) + "\n"
        )
    finally:
        client.http.close()
        client.conn.close()


if __name__ == "__main__":
    acquire(*map(Path, sys.argv[1:3]), refined=sys.argv[3:] == ["--literal"])
