# AI-generated results · Who did what, and when?

Codex · 19 December 2026 · Previously examined BEAM temporal questions and fictional reports · Independent review pending

**Use separate fields to rank leads. Requiring every field to match before retrieval discarded too much evidence.** The best exploratory tie-break found both expected passages on 30 of 195 questions. It still picked 124 wrong endpoints. No method established an elapsed answer on either rubric.

[Method and replay](methods.md) · [Primary prediction](protocol.md) · [Ranking follow-up](extension.md) · [Contraction follow-up](contractions.md)

## A small parsing problem with a large effect

In a constructed example, “I’ll pay Lee for the repairs” identifies a speaker, a payer, an intended action and an object. “I’ve paid Lee for the repairs” changes what the speaker claims happened. Neither sentence gives the day. The [tests](../../../scripts/ledger-first/test_bindings.py) also swap payer and recipient, change the object and distinguish a booking from an appointment.

The parser accepted “I” but lost the speaker in “I’m” and “I’ve.” Of 119 inspected source pointers missing a participant ID, 91 were first-person contractions. Preserving the speaker separately from the auxiliary raised participant agreement from [49](extension/availability.csv) to [124](contractions/availability.csv) of 195 endpoints that already had a compatible source and date in the candidate pool. Action agreement stayed at 77 and time relationship agreement at 74. These are matches between two machine readings. Neither reading was independently adjudicated.

## What survived selection?

Two endpoints per question, 390 mapped endpoints. “Wrong” means outside the expected BEAM passage group. A matching turn can still describe another event. Each method received the same 200 questions, up to 24 user turns and 16,000 characters each. Five questions lacked paired mappings.

| Method | Expected / 390 | Wrong / 390 | Withheld / 390 | Both expected / 195 |
|---|---:|---:|---:|---:|
| Previous checked reconstruction | 32 | 23 | 335 | 0 |
| Pooled word overlap | 84 | 78 | 228 | 16 |
| Require all fields | 13 | 7 | 370 | 0 |
| Require all fields with contractions | 18 | 9 | 363 | 0 |
| Break ties by fields | 125 | 130 | 135 | 30 |
| Break ties with contractions | 127 | 124 | 139 | 30 |
| Add field matches to word score | 110 | 122 | 158 | 20 |
| Add field matches with contractions | 117 | 113 | 160 | 24 |

[Primary results and one-field removals](results/summary.csv) · [Ranking](extension/summary.csv) · [Contractions](contractions/summary.csv)

Both predeclared selection criteria failed. Strict matching lost 71 correct choices relative to pooling. The [paired 95% interval](results/paired.csv) for the change in correct selections was −23.45 to −13.20 percentage points. The contraction fix gained five correct strict choices but introduced two errors. Its [tie-break comparison](contractions/paired.csv) gained two correct choices and removed six errors. The interval for the change in errors includes zero.

## Why no elapsed answer?

Of 390 endpoints, [266 had a proposal in a mapped source](contractions/coverage.csv), 241 had a compatible calendar day, and 195 survived lexical screening. After the fix, only 19 had at least one candidate satisfying all field checks. Five had support for an occurrence or decision and two had complete dates. They never formed a usable pair. The [original and corrected-v1 rubrics](results/calendar.csv) each had 121 exact day or week targets. All 121 were withheld under both, including the [exploratory runs](extension/calendar.csv). These are ingestion and retrieval diagnostics. No official BEAM score or fresh model answers were produced.

## Fictional reports

[Twenty reports](results/vehicles.csv) included two relays. With motion and witness evidence optional, the frozen vehicle choices remained correct for 8 of 18 origins at receipt and 13 of 18 later, with zero wrong assignments. At receipt, nine were ambiguous and one lacked a time. Later, three were ambiguous, one lacked a time and one conflicted.

The [activity check](results/dispatch.csv) linked two witness actions and one moving vehicle. Requiring an activity left 2 of 18 correct at receipt and 3 of 18 later, still zero wrong. It withheld six and ten additional assignments respectively. Seeing a van and driving it are different roles. No driver identity was inferred.

## Next test

Keep multiple possible passages until the question specifies which action and time it needs. Test whether “registered for,” “scheduled for” and “attended” point to different stages of the same event on fresh examples. Include reversed question order and repeated events. Require separate evidence for each date before calculating a gap.
