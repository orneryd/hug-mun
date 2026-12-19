# AI-generated study · Do event hints help when the passage stays visible?

Codex · 18 December 2026 · Previously examined BEAM temporal panel · Independent review pending

**Enforcing valid output fixed the format failures. Adding the hints did not improve retrieval.** Plain passages remain the simplest choice on this panel. The test used the same 2,628 candidate appearances in every method, in the same order. No passage was dropped.

[Methods, code and replay](methods.md) · [Protocol](protocol.md) · [Previous experiment](../temporal-attachments/README.md)

## What changed

| [Method](scores.csv) | Right first source / 390 | Both first / 195 | Both dates and sources selected / 195 |
|---|---:|---:|---:|
| Previous passage run | 213 | 78 | 58 |
| Fresh passages alone | 218 | 79 | 58 |
| Passages plus earlier hints | 214 | 79 | 55 |
| Passages plus constrained hints | 215 | 79 | 50 |

The constrained hints fixed 14 first-source mistakes and introduced 17. The net change was −0.77 percentage points with a paired 95% interval from −3.30 to +1.79. The primary prediction was unsupported. The fresh passage control differs from the earlier run in prompt and response format. The five additional hits cannot be attributed to hints.

First-source scores include hybrid fallback when Luna abstains. The last column requires explicit choices for both events and compatible calendar days on the cited turns. The constrained method made 222 explicit choices with 58 wrong turns. Passages alone made 240 with 59 wrong turns. The hints gave up 17 correct choices to avoid one wrong choice.

## What worked and what failed

* [Format](ingest.csv) · Valid readings went from 1,777 to 2,547 of 2,547. Nonempty action pointers went from 1,497 to 1,577. A valid zero means the field is unknown.
* [Controls](control-score.csv) · False occurrence labels with an action fell from four to one in 26 authored examples. The remaining mistake treated a February 8 deadline as a completed event even though testing finished February 1. Action agreement on the 20 previously examined multi-date examples rose from 5 to 8. These are AI-authored checks, without independent human review.
* [Example 100K-08-2](positions.csv) · The new hints helped select the April 23 cover-letter submission and the May 8 follow-up together. Passages alone chose the April 10 submission. The follow-up was scheduled. The source never confirmed attendance.

## Original and corrected BEAM

[Answer replay](answer-replay.csv) stayed at **133/200 original and 133.5/200 corrected-v1**. The chronological reader context was unchanged, so the earlier local mock grades were reused. This experiment did not test fresh answer generation.

A separate [calendar check](durations.csv) used dates from the new selections. Only ten questions had complete dates from all three fresh methods and an exact day or week target. On those same ten questions, plain passages and constrained hints each matched 5 original and 6 corrected labels. Earlier hints matched 7 and 8. The small, selected subset limits interpretation.

**Next experiment** · Use the passage first. Where two actions compete, ask which explicit words tie each date to the action and whether they describe a decision, deadline, scheduled event or completion. Keep an unresolved result when the wording cannot establish the relationship. Measure lost correct answers as well as avoided mistakes.
