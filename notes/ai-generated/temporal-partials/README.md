# AI-generated study · Can we fill in one fact at a time?

Codex · 18 December 2026 · Exposed BEAM temporal development panel and authored controls · Independent review pending

**Yes on the controls. On BEAM, the largest loss happened before the model saw the evidence.** Luna tied the earlier detail rule. Adding the next clause changed no first choices. A separate exploratory check found many more candidate turns by keeping dates even when we could not identify the action yet.

[Methods and replay](methods.md) · [Earlier study](../temporal-frames/README.md)

## What changed

* [Missing years](dates.csv) · Luna kept all 314 distinct month/day spellings yearless. Local Qwen 3.5 9B added a year to 39. Those spellings account for 162 of 1,008 occurrences. A literal parser handled the same restricted forms by construction. Use it to check either model.
* [Incomplete reports](neighbors.csv) · The 35 prelinked two-clause examples started with no action and date together. After both clauses, all 35 had an action and calendar day. Two still lacked a year. Each pair came from one report.
* [Verification](field-history.txt) · Two eligible origins can agree on one field while another stays unknown. The real panel provided no trusted cross-report event bindings. No field earned independent verification there.

## Did it find the right source?

| [Method](scores.csv) | First source correct / 390 | Both first / 195 |
|---|---:|---:|
| Hybrid | 188 | 60 |
| Previous detail rule | 191 | 61 |
| Qwen whole → partial | 189 → 189 | 60 → 60 |
| Luna whole → partial | 190 → 191 | 61 → 61 |

Luna picked a unique partial match eight times. Seven matched the reference. The three changes to hybrid were all correct. The same three changes came from the earlier detail rule. The second clause and provisional cross-turn matches contributed zero additional wins. Luna met the planned threshold by tying the previous best.

[Answer replay](answer-replay.csv) stayed at **133/200 original and 133.5/200 corrected-v1**. The reader saw exactly the same evidence. These are reused local mock grades for one ability. They cannot establish whether fresh answers would improve.

## What got lost

[Only 46 of 390 reference positions](audit.csv) had even one candidate assertion from a cited turn anywhere in the original pool. With the same top 24, only 38 remained. In [100K-08-2 A](decisions.csv), turn 87 describes an April 10 submission. The reference uses the April 23 submission and a scheduled May 8 follow-up in turn 107. The importer kept the first submission. A unique search hit can still be the wrong event. The scheduled visit also needs separate evidence of occurrence.

[Exploratory check](retention.csv) · Retaining unassigned calendar days brought cited-turn coverage from **38 to 267 of 390** inside the fixed lists. In 261 positions a day was visible in a cited excerpt. Candidate turn appearances grew from 286 to 2,975. A date somewhere in a cited turn can belong to a different action.

**Next test** · Keep each date with its own clause and offsets. Ask Luna which action, if any, the date modifies and whether it is planned, due or observed. Allow several submissions of the same kind. Test whether the second endpoint distinguishes them before promoting an answer. Measure wrong links alongside coverage.
