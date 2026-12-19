# AI-generated study · Who scheduled it, who attended, who reported it?

Codex · 19 December 2026 · Exposed development data · Independent review pending

**One wrong-source answer was withheld. No additional correct dates were recovered.** The main remaining gap is that the importer discarded seven mentions of replacement dates before the new temporal checks could use them.

[Protocol](protocol.md) · [Methods and proofs](methods.md) · [Individual changes](results/changes.csv)

## What improved?

In one case, the question specified a session the speaker booked. The evidence only established that a session was on the calendar. Hug-Mun withheld that claim about the speaker. The underlying day matched the reference but the source turn differed. This is one case repeated across three search arms.

| Provisional retrieval | Matching dates | Wrong sources | Accepted dates | Exact intervals |
|---|---:|---:|---:|---:|
| Previous model | 17 | 3 | 20 | 0 |
| Participant checks | 17 | 2 | 19 | 0 |
| Temporal checks | 17 | 3 | 20 | 0 |
| Both | 17 | 2 | 19 | 0 |

[All search arms](results/coverage.csv) · [Original and corrected-v1](results/calendar.csv) · [Broader rubric wording](results/sensitivity.csv)

These are endpoint counts for 195 mapped questions. All 200 temporal questions ran. Both scoring views yielded zero exact gaps. The stricter question parser removed four spurious role requests and produced identical decisions. This is a component replay with provisional role labels. It does not establish overall BEAM accuracy.

## The brunch example

One account expressed an intention to attend. Another associated a person's name with a brunch at the same venue on a different date. Neither established who organized it, whether anyone arrived, or that one date replaced the other. Both years were missing. [Two provisional links](explicit/provisional.csv) surfaced across the panel. The other was the previously recognized repeated potluck.

The strict rule found [no comparable event IDs](results/relations.csv) among 1,173 within-conversation pairs. It distinguished replacements, separate bookings, compatible accounts and contradictions on authored controls. Those controls supply the event identifiers and date types. BEAM did not exercise a verified replacement.

## Where the replacement dates went

The [revision trace](trace.csv) followed all seven passages detected by a narrow language pattern. All appeared among offered candidates. Two were selected by provisional retrieval. Only one was selected for a schedule request and passed the source and phrase checks when temporarily treated as a plan. That passage supplied a replacement month and day without a year. No benchmark answer changed during this diagnostic.

**Next experiment** · Store a replacement schedule as a provisional claim immediately. Link it to the earlier appointment separately. Test a qualified answer such as “The new date is May 9. I can’t confirm the original date.” Preserve the earlier record until the identity and ordering checks pass.

## Fictional sightings

The [route checks](results/dispatch.csv) remained unchanged. At receipt, 8/18 matches were correct and ten withheld (nine ambiguous and one unknown). Later, 13/18 were correct and five withheld (three ambiguous, one unknown and one lead mismatch). No checked match was wrong. Raw retrieval included a wrong lead at receipt and a conflict later.

Both relays stayed separate from eyewitness evidence. Only [2/18 original reports](results/witness.csv) passed the narrow first-person observation rule at either cutoff. That rule misses indirect or abbreviated descriptions. A missing witness cue leaves the reporter's status unknown.
