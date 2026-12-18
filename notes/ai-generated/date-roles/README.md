# AI-generated study · Should Qwen classify one event at a time?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Use one event per request for now.** On 39 clear BEAM examples, individual classifications agreed with the blinded Codex review 23 times, compared with 11 in batches. This measures one reviewer's judgment of date roles. It cannot tell us whether Qwen attended to the wrong words.

[Protocol](protocol.md) · [Methods and sources](methods.md) · [Lean rules](../../../evidence/identity/Roles.lean) · [Previous results](../two-clocks/README.md)

## What changed with one event per request?

Every request paired a candidate event with a passage highlighting a date. The same Qwen4 35B model classified all 1,311 candidates both ways. The [original batch](protocol.md) normally held six items and requested a string of letters. The individual replay contained one pair, had no prior conversation and required one letter.

| Check | Batched | Individual |
|---|---:|---:|
| [Synthetic controls](synthetic.csv) | 7/12 | 10/12 |
| [Clear cases in the label-independent sample](agreement.csv) | 11/39 | 23/39 |
| Including nine ambiguous cases, allowing either reviewed label | 17/48 | 32/48 |
| [Supported placements after evidence checks](admissions.csv), clear cases | 3 of 8 admitted | 7 of 10 admitted |

The [blinded review](review.csv) was frozen before scoring. On the clear cases across 22 conversations, 13 changed in the intended direction and one changed the other way. The improvement was 30.8 percentage points, with a paired 95% resampling interval from 15.38 to 45.45 points. That interval omits reviewer uncertainty. Only seven clear examples in this sample warranted an occurrence or start. All seven entered the individual checked projection, along with three unsupported placements. A second, overlapping [batch-label sample](agreement.csv) showed a similar direction. Neither sample has independent human labels.

Across all candidates, [636 labels changed](transitions.csv). Only 170 changed the checked role before same-day conflicts. Most role disagreements still left both versions outside the timeline. The [full decisions](decisions.csv) distinguish role exclusions from historical conflicts.

## Why the output format matters

In a separate [synthetic check](batching.md) each of 12 examples occupied every response position. The six-item prompts with a string of letters got **25/72** placements right. Asking for numbered responses got **66/72** on the same rotations. All 12 cases changed labels at least once in the first condition, versus two with numbers. At the original ordering, the comparison was 7/12 versus 11/12.

These are [repeated observations](rotation.csv) on a small control set. Changing numbering also changed the prompt, grammar and output allowance. A plausible explanation is that the model sometimes lost track of which label went with which item. This experiment cannot isolate the internal mechanism. No numbered batch was used to ingest BEAM in the individual run.

## Where errors remain

The checked individual run rejected all six links previously judged wrong and retained one of four unresolved links in the [earlier review](reviewed-links.csv). That surviving link involves two different starts for the same study topic. We still cannot distinguish a restart from a correction.

Three unsupported admissions in the first review sample illustrate different problems. The course start was attached to a later hoped-for benefit (00be91). A report date became an occurrence (053f80). The end of a date range became the day of an event (0575bb). The codes are prefixes of [observation digests](predictions.csv). Other errors survived because two observations shared generic wording. A temporal rule cannot infer identity from the dates alone.

The [ten new proofs](axioms.txt) check which roles may enter the earlier two-clock model. The [six projections](inventory.csv) passed 3,714 NornicDB read comparisons against Python and Lean, including shared cases. No BEAM correction passed the guard. A separate synthetic fixture checked an explicit revision, a start track and an occurrence track.

## Did BEAM retrieval improve?

**No.** The individual checked version produced eight PRECEDES links across five conversations, compared with one batched link. None of the 200 ordering questions matched an endpoint clause among the 96 initial hits. Three hit another clause from the same turn. Only one of 200 updates matched an endpoint. Its additional neighbor did not change the selected packet.

| Approach | PRECEDES | Cited ordering groups | Updates with all required numbers |
|---|---:|---:|---:|
| Previous date in the clause | 21 | 947/2,590 | 144/164 |
| Previous same-turn dates | 132 | 947/2,590 | 144/164 |
| Batched, starts separate | 18 | 947/2,590 | 144/164 |
| Individual, starts separate | 19 | 947/2,590 | 144/164 |
| Batched with additional checks | 1 | 947/2,590 | 144/164 |
| Individual with additional checks | 8 | 947/2,590 | 144/164 |

The [400-question comparison](coverage.csv) matched all 36 prior arms field for field. The six combined date-role variants yielded identical packets to the [older four-relation baseline](../relations/README.md). Relative to the previous same-turn dates, [three update packets changed](coverage-changes.csv) without any visibility gain or loss. All [32 capped packets](capped.csv) matched. The [primary subset](intervals.json) remained at 879/2,311 and 134/151. No answer generation or official scoring was performed.

[Graph counts](graph-reach.csv) · [Stored edges](links.csv) · [Ordering reach](event_ordering-reach.csv) · [Update reach](knowledge_update-reach.csv)

**Next test.** Keep individual ingestion. Have the model identify the action the date modifies and quote the supporting words. Require the parser to bind that action to the candidate, rejecting unrelated dates and uncertain ranges. Separately measure whether following a verified participant from a matched turn reaches more relevant evidence than requiring an exact endpoint hit. Hold the evidence budget fixed. That separates a date attachment error from a search miss.
