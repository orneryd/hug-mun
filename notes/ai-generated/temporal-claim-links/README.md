# AI-generated results · Can a claim establish when an event happened?

Codex · 19 December 2026 · Exposed BEAM temporal panel and fictional sightings · Independent review pending

**No additional date passed verification.** Luna proposed relationships for seven of the eight recently found events. None met all the checks. Splitting events and claims made it possible to trace the rejection, but did not improve answer scores.

[Protocol](protocol.md) · [Methods and replay](methods.md) · [Claim rules](../../../evidence/identity/ClaimLinks.lean) · [Usage](usage.json)

## What the system knows

Consider a constructed example. Someone asks for the bike to be repaired by Friday. This supports a deadline. It leaves the actual repair date open.

```text
Bike repair
  ├─ Requested    Someone asked for it
  ├─ Due by       Friday
  └─ Completed    No supporting statement
```

The graph stores each proposed relationship separately with a link to its evidence. The time checker must find the relationship the question asks for. The database read back 2,248 claims on 2,240 local event mentions. Those counts describe masked text windows, not distinct real-world events.

## BEAM

We held event selections fixed and varied which additional claims the verifier could use. Each comparison had the same ordered context, capped at 24 turns and 16,000 characters.

| Available evidence | Verified endpoints / 390 | Both verified / 195 | Additional verified dates |
|---|---:|---:|---:|
| Previous checks | 9 | 2 | 0 |
| Add source claims | 9 | 2 | 0 |
| Add question roles | 9 | 2 | 0 |
| Add both | 9 | 2 | 0 |

The previous 121 matching dates and 36 matching pairs were fixed by design. All nine verified endpoints matched their reference source and day. Each policy gave the same two numeric answers on the 200-question panel. Original and corrected-v1 each scored 1/121 under the strict grammar, with 120 withheld and one additional answer outside its grammar. The expanded grammar scored 2/150 with 148 withheld. Neither counted a wrong numeric answer. This is a local duration check. No official judge ran.

[Endpoint counts](results/summary.csv) · [Paired changes](results/paired.csv) · [Duration scores](results/calendar.csv)

### Where verification stopped

Of [eight recent candidates](results/fills.csv), five first failed the full-date check, one lacked the requested time role and two had no matching claim. For example, a résumé update had the right deadline day. Luna classified the passage as a question and the year remained unknown. A course start was described as scheduled while the question asked about occurrence.

Among 270 mapped positions with a selection, the new source check accepted a time relationship in 15. Only ten included the requested role. These are intermediate counts. Identity, uniqueness and full dates still matter. The separate end-to-end audit stopped first at the identity check for 180 selections, including 72 reference matches. The two audits overlap.

The [source audit](results/source-audit.csv) found 102 positions where the clause check stopped progress, including 41 reference matches. The [breakdown](results/clauses.csv) found 49 blocked by wording such as uncertainty or alternatives, 26 by another date marker or the word “other,” 21 by a trailing question and six by other boundaries. A matching reference day does not prove that a source establishes an occurrence. [First unmet condition](results/reasons.csv)

## Fictional police reports

18 distinct origins, two relays excluded. Counts show receipt → final reference sightings.

| Policy | Correct | Wrong | Ambiguous | Conflict | Unknown | Withheld |
|---|---:|---:|---:|---:|---:|---:|
| Checked control | 8 → 14 | 0 → 0 | 9 → 3 | 0 → 0 | 1 → 1 | 10 → 4 |
| Fresh Luna | 6 → 10 | 0 → 0 | 6 → 2 | 3 → 3 | 3 → 3 | 12 → 8 |
| Supplement checked fields | 7 → 12 | 0 → 0 | 7 → 2 | 3 → 3 | 1 → 1 | 11 → 6 |
| Exploratory literal check, fresh | 6 → 11 | 0 → 0 | 9 → 4 | 0 → 0 | 3 → 3 | 12 → 7 |
| Exploratory literal check, supplement | 8 → 14 | 0 → 0 | 9 → 3 | 0 → 0 | 1 → 1 | 10 → 4 |

The first pass accepted ordinary words as plate fragments. In r17 it uppercased part of the place name East Gate and created an impossible plate. The [follow-up](fragment-check.md) checked the literal spelling, excluded site and destination spans and checked compatibility before adding a fragment. It restored the control score. This check was designed after seeing failures. The fictional fixture provides no field accuracy estimate.

[Initial counts](results/dispatch.csv) · [Initial readings](results/sightings.csv) · [Follow-up counts](fragment/dispatch.csv) · [Follow-up readings](fragment/sightings.csv)

## Next test

Test which action a qualifier modifies. Compare “I repaired it Monday. Should I call the shop?” with “Should I repair it Monday?” and “I planned to repair it Monday.” Start with new paired controls, then revisit the 102 rejected positions. Keep the identity and year gates fixed. Count false occurrences alongside recovered dates.
