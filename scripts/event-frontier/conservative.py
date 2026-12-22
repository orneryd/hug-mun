"""An ERG reading can qualify an action projection, never authorize a fact."""

from grammar_vote import events


def assess(text, readings):
    if not readings:
        return "no_reading"
    forms = []
    for frames in readings:
        if not frames:
            return "no_event"
        if any(f[-1] for f in frames):
            return "cue"
        row = tuple(sorted(events(text, "source", frames)))
        if any(not (e.actor and e.lemma and e.patient) for e in row):
            return "open"
        forms.append(row)
    return "agreed" if all(r == forms[0] for r in forms) else "disagreement"


def prefer(lexical, sides, flags, mode):
    # Preserve all lower ranks when isolating the grammar decision.
    limit = len(lexical) if mode == "whole_list" else 4
    group = lexical[:limit]

    def order(k):
        left, right = sides[k]
        extra = right.body > right.peak or left.body > left.peak
        gated = mode in ("passage", "exchange_raw")
        if not extra or (gated and flags[k][int(mode == "exchange_raw")]):
            return (1, 0, 0)
        return (0, -right.body, -left.body)

    return sorted(group, key=order) + lexical[limit:]
