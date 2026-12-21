"""Operation transfer. Training reads abstract prompts only."""

import json
import sys
import hashlib
from pathlib import Path
from collections import Counter
import numpy as np

PLUGIN = Path(__file__).resolve().parents[2] / "evidence" / "heimdall-assistant"
sys.path.insert(0, str(PLUGIN))
import train

base = train.samples
# Use different people, registers, grammar and actions. No stored subject strings.
PARAPHRASES = {
    "now": """Does [term] still work|Is [term] currently in use|Is [term] still out of service|Has [term] come back online yet|Is [term] operational again|Can [term] be used now|Does [term] remain disabled|Is [term] ready yet|Is [term] still down|What status does [term] have at present|Tell me whether [term] is still running|Is [term] in working order|Has [term] returned to action|Is [term] available right now|Is [term] still offline|Where does [term] stand today|How are things with [term] these days|Is [term] still waiting|Is [term] still in action|What is happening with [term] now""",
    "history": """Trace the evolution of [term]|Walk me through how [term] changed|How did [term] get here|Tell me the story of [term] in order|What became of [term] over time|Describe the successive phases of [term]|Reconstruct the path of [term]|List milestones for [term] chronologically|How did [term] progress|Take me through each stage of [term]|What led up to the current state of [term]|Explain the progression of [term]|Show the steps in the lifecycle of [term]|Follow [term] from start to finish|Which steps did [term] go through|Describe what happened to [term] in sequence|Walk through the transitions for [term]|Can I review earlier conditions of [term]|Review [term] one step at a time|Trace what happened with [term] since the beginning""",
    "evidence": """Give me an excerpt for [term]|Which source confirms [term]|Where did the news about [term] come from|I need a supporting quotation for [term]|What proof backs [term]|What is the basis for your assertion about [term]|Which citation supports [term]|What excerpt establishes the state of [term]|Where is the original report on [term]|Cite your evidence about [term]|Which statement confirms the update to [term]|Which source verifies the status of [term]|Quote the original text for [term]|Where is the passage on [term]|How do you know about [term]|I want the citation behind the claim for [term]|Show an excerpt of the latest news on [term]|Which evidence corroborates your answer on [term]|What report can I check for [term]|Read out the excerpt about [term]""",
    "recall": """Give me the node for [term] in full|Read every stored attribute on [term]|List the properties of [term]|Return the whole entry for [term]|Show the entire row for [term]|What is in the complete record for [term]|Export all of the fields on [term]|What is recorded on [term] field by field|Show all the key value pairs on [term]|Open the full database record for [term]|I want every saved field on [term]|Return the node properties of [term]|Retrieve every attribute stored against [term]|Print [term] in its entirety|What properties belong to [term]|Display the full contents of [term]|Fetch the raw record of [term]|Copy the whole entry of [term]|Read the saved attributes for [term]|Which fields are on the record for [term]""",
}


def curriculum():
    rows = list(base())
    for op, phrases in PARAPHRASES.items():
        for q in phrases.split("|"):
            for frame in ("{}?", "Can you help me? {}.", "Regarding [term], {}?"):
                rows.append(
                    (
                        frame.format(
                            q.replace("[term]", "it")
                            if frame.startswith("Regarding")
                            else q
                        ),
                        op,
                    )
                )
    return list(dict.fromkeys(rows))


def fusion(out):
    # Estimate the class distribution conditional on a feature being present.
    # Center it at the corpus prior, then add a bounded logit correction before quantization.
    m = json.loads((out / "router-8.json").read_text())
    rows = curriculum()
    counts = {k: np.zeros(len(train.OPS)) for k in m["rows"]}
    totals = np.zeros(len(train.OPS))
    for q, op in rows:
        i = train.OPS.index(op)
        totals[i] += 1
        for key in train.signals(q):
            counts[key][i] += 1
    for key, v in m["rows"].items():
        hits = counts[key]
        rates = hits / totals
        lift = (rates / (rates.sum() + 0.01) - totals / totals.sum()) * min(
            1, hits.sum() / 3
        )
        w = np.array(v[1:]) * v[0] + lift * (0.6 if key.startswith("~") else 1.6)
        scale = max(np.max(abs(w)) / 127, 1e-8)
        m["rows"][key] = [float(scale), *np.rint(w / scale).astype(int).tolist()]
    (out / "fused.json").write_text(json.dumps(m, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    out = Path(sys.argv[1])
    train.samples = curriculum
    train.fit(out)
    fusion(out)
    print(Counter(o for _, o in curriculum()))
    print(hashlib.sha256(json.dumps(curriculum()).encode()).hexdigest())
