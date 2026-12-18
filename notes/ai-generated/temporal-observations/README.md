# AI-generated study · When can we count backward from a date?

Codex · 18 December 2026 · Exploratory · Independent review pending

**The rule recovered 8 of 8 explicit intervals and invented none on 16 negative controls. On BEAM, it established zero new intervals.** The deterministic rule alone already achieved the same control result. The examples were written to test the rule and cannot establish general language accuracy.

[Protocol](protocol.md) · [Additional exposure check](exposure.md) · [Methods, sources and proof limits](methods.md)

## A day can make a difference

Two weeks ending at the start of March 1, 2024 began February 16. Two weeks through March 1 inclusive began February 17. A measurement on March 1 after a training period gives us a measurement date. Without more evidence we leave the training dates unresolved.

| Method on [24 synthetic cases](controls.csv) | Both boundaries correct / 8 | Unjustified starts / 16 |
|---|---:|---:|
| Subtract from every marked day | 4 | 16 |
| Subtract when Qwen predicts an end | 4 | 7 |
| Require explicit source wording and counting convention | 8 | 0 |
| Require that evidence and Qwen agreement | 8 | 0 |

[Lean](observation-axioms.txt), Python and [NornicDB Cypher](../../../evidence/epoch/observation_test.go) agreed on all 182 typed decisions. These include 113 BEAM candidates, 26 earlier controls, 24 new examples and 19 boundary and history probes. The nine proofs assume that the extracted fields describe the right activity. They do not establish that Qwen understands the report.

## Why it rarely applied

- The [full user-turn scan](support.csv) found 4,266 turns with a recognized full date among 163,559 turns. Only 71 also had a recognized day or week duration. No such turn contained a counting cue from our list. Other ways of expressing time may be present.
- Across those 71 turns and 42 adjacent pairs, [Qwen proposed](decisions-ingest.csv) nine ends, three observations and one milestone. The gate accepted none as a precise end. These are abstentions. We lack human interval labels for the 113 candidates.
- In 1M-28, turns 909 and 911 refer to the same measurement date and length of training. Qwen called the first an observation and the second a possible start. Keeping speculative dates out of the verified timeline prevented an unsupported write. The reader still saw both tentative labels.
- Of 195 questions with usable source mappings, [20 had a cited turn with a recognized duration](relevance.csv). Of eight displayed end, observation or milestone hints, two shared a turn with a reference citation and one had all its turns cited. Citation overlap is an imperfect relevance check.

## Answer quality under 16,000 characters

| [Local mock grades](grades.csv) | Prior copied quotes | Neutral hints | Date-role hints |
|---|---:|---:|---:|
| Original | 12.5/22 | 12.5/22 | 11.5/22 |
| Corrected v1 | 13/22 | 13/22 | 12/22 |

The [paired difference](comparisons.csv) was −4.55 percentage points in both versions. One question lost credit. The descriptive 95% conversation bootstrap interval was −13.64 to 0 points. Source coverage remained 169/195 and all parsed dates remained visible in 36/59 questions.

The [packets](decisions.csv) showed 47 hints across 33 of 200 questions. Seven of the fixed 22 showed nine hints in total, all classified as possible starts, plans or unknowns. None showed an end, observation or milestone. In the [separate exploratory subset](exposed.csv) that did show those roles, neutral and labelled hints both scored 7/7 on both versions. These were the same seven questions under unchanged rubrics. This ceiling gives no evidence of an improvement. Neither comparison tested the benefit of an actual inferred start on BEAM.

## Why one grade fell

For [1M-02-2](grades.csv), the [original BEAM data](../beam-full/methods.md) cites source IDs 1572 and 1580, mapped to user turns 1573 and 1581. Both report 94% sprint completion and a four-day delay to another task. They establish the size of the delay. Neither states how long after the sprint milestone the delay occurred. The question asks for the second quantity while the rubric awards the first. Flag for independent review. Both rubric versions remain unchanged.

The only hint on that question concerned turn 987, outside both citations. The neutral answer foregrounded four days and qualified the gap. The labelled answer foregrounded the missing gap and also mentioned four days. Gemma awarded 1 and 0 respectively. This single pair cannot distinguish sensitivity to wording from an actual reasoning error.

## Next test

At ingestion, distinguish the duration of an activity, lateness against a planned date, and elapsed time between two events. Give each quantity its own endpoints and source. Require a question about elapsed time to match those endpoints before using the number. Test with paired stories where the lateness stays at four days but the gap changes or is unstated. Keep official references and independent human adjudication separate.
