"""Development probe of flag scope. Run with the same parser as parse.py."""
import csv
import sys

from parse import en_core_web_sm, frames, spacy


def run():
    nlp = en_core_web_sm.load(disable=["ner"])
    assert spacy.__version__ == "3.7.5" and nlp.meta["version"] == "3.7.1"
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(["statement", "head", "actor", "object", "flags"])
    for subject, verb, obj in [
        ("Mara", "rescheduled", "the appointment"),
        ("I", "corrected", "the address"),
        ("The mechanic", "postponed", "the repair"),
    ]:
        claim = f"{subject} {verb} {obj}"
        for text in [
            claim + ".",
            claim + ". Does that work?",
            claim + ", does that work?",
            "Is it true that " + claim + "?",
        ]:
            spans = [f for f in frames(nlp(text)) if text[f[2]:f[3]] == verb]
            if not spans:
                output.writerow([text, "", "", "", "missing"])
            for _, _, _, _, lemma, actor, obj_head, flags in spans:
                output.writerow([text, lemma, text[slice(*actor)] if actor else "",
                                 text[slice(*obj_head)] if obj_head else "", " ".join(flags)])


if __name__ == "__main__":
    run()
