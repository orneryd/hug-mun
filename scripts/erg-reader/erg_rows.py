"""Translate each MRS reading independently into the existing provisional frame shape."""

import json
import re
import sys
from pathlib import Path

from delphin import predicate
from delphin.codecs import simplemrs
from delphin.mrs import MRSSyntaxError


def frames(text, line):
    graph = simplemrs.decode(line)
    names = {}
    verbs = []
    flags = []
    if "?" in text or graph.variables.get(graph.index, {}).get("SF") == "ques":
        flags.append("question")
    for ep in graph.rels:
        lemma, pos, sense = predicate.split(ep.predicate)
        if ep.predicate == "neg":
            flags.append("negative_cue")
        if sense == "modal" or (
            pos == "v"
            and lemma
            in {"plan", "expect", "hope", "intend", "want", "schedule", "propose"}
        ):
            flags.append("modal_cue")
        if ep.cfrom < 0 or ep.cto > len(text) or ep.cto <= ep.cfrom:
            continue
        if ep.iv and ep.iv.startswith("x") and (pos == "n" or ep.predicate == "named"):
            names.setdefault(ep.iv, set()).add((ep.cfrom, ep.cto))
        if pos == "v" and sense != "modal" and ep.predicate.startswith("_"):
            verbs.append((ep, lemma))

    def role(v):
        options = names.get(v, set())
        return list(next(iter(options))) if len(options) == 1 else []

    for ep, lemma in verbs:
        cues = sorted(set(flags))
        if ep.iv != graph.index:
            cues.append("embedded")
        yield [
            0,
            len(text),
            ep.cfrom,
            ep.cto,
            re.sub(r"\+", " ", lemma),
            role(ep.args.get("ARG1")),
            role(ep.args.get("ARG2")),
            cues,
        ]


def run(out, name):
    units = json.loads((out / "units.json").read_text())
    raw = json.loads((out / (name + ".json")).read_text())
    rows = []
    rejected = []
    for j, (s, analyses) in enumerate(zip(units, raw, strict=True)):
        try:
            rows.append([list(frames(s, line)) for line in analyses])
        except (MRSSyntaxError, predicate.PredicateError):
            # Drop the entire unit so a missing alternative cannot imply agreement.
            rows.append([])
            rejected.append(j)
    (out / (name + "-rejected.json")).write_text(json.dumps(rejected))
    print(name, len(rejected), "units rejected by decoder")
    (out / (name + "-frames.json")).write_text(json.dumps(rows))


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2])
