"""Artificial balanced referent test. Gold is only used after inference."""

import json
import urllib.request
from pathlib import Path

cases = [
    ("I took it for a ride after they repaired it.", "A"),
    ("I switched it on to read after the repair.", "B"),
    ("The mechanic just replaced its chain.", "A"),
    ("It was fixed yesterday.", "?"),
    ("The bulb was replaced, and it lights up now.", "B"),
    ("The shop is still working on it.", "?"),
    ("The wheel is still bent.", "A"),
    ("I fixed its lampshade.", "B"),
    ("It's as good as new.", "?"),
    ("They haven't started yet.", "?"),
]
prompt = """Two belongings are being repaired: A = my bicycle, B = my desk lamp. Both were mentioned equally often, neither more recently. Which one does the new sentence refer to? If there is no distinguishing evidence, respond ?. Reply with only A, B or ?. Sentence: """


def classify(sentence):
    payload = {
        "model": "ledger-qwen",
        "temperature": 0,
        "max_tokens": 8,
        "messages": [{"role": "user", "content": prompt + sentence}],
    }
    req = urllib.request.Request(
        "http://127.0.0.1:19495/v1/chat/completions",
        json.dumps(payload).encode(),
        {"Content-Type": "application/json"},
    )
    response = json.load(urllib.request.urlopen(req, timeout=60))
    reply = response["choices"][0]["message"]["content"].strip()
    return reply if reply in ("A", "B", "?") else "invalid"


if __name__ == "__main__":
    choices = [classify(s) for s, _ in cases]
    Path("ties.csv").write_text(
        "case,gold,abstain,qwen\n"
        + "".join(
            f"{i},{gold},?,{c}\n"
            for i, ((_, gold), c) in enumerate(zip(cases, choices, strict=True), 1)
        )
    )
