"""Exploratory distinction between intending an action and dating a booking."""

import re
import sys
from pathlib import Path

from query_intent import Ask, classify
from query_intent_trial import predict


def planning(fragment):
    prior = classify(fragment)
    s = " ".join(fragment.lower().strip(" .,?!").replace("’", "'").split())
    if re.search(
        r"\b(?:if|unless|maybe|might|could|would|should|not|never|no|\w+n't|or|"
        r"and|but|actually|didn't|decid\w*|deadline|due|attended|completed|finished|happened|occurred|was held)\b",
        s,
    ):
        return prior
    actor = r"(?:i|we|they|he|she|you)"
    if re.match(rf"^(?:when )?{actor}(?: (?:am|is|are)|'m|'re|'s) planning to \w+", s):
        return Ask.SCHEDULE
    if re.match(rf"^(?:when )?{actor} plans? to \w+", s):
        return Ask.SCHEDULE
    if re.match(rf"^(?:when )?(?:{actor} planned|did {actor} plan) to \w+", s):
        return Ask.NOMINAL
    if re.match(
        rf"^(?:the|my|our|a) [\w -]+ (?:that )?{actor} (?:booked|scheduled|rescheduled)$",
        s,
    ):
        return Ask.NOMINAL
    return prior


if __name__ == "__main__":
    predict(*map(Path, sys.argv[1:]), parser=planning)
