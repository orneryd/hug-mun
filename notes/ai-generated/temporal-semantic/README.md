# AI-generated study · Can Luna identify the same event in different words?

Codex · 18 December 2026 · Exploratory on previously inspected BEAM conversations · Independent review pending

**Keep Luna advisory.** It proposed 19 links among 2,042 candidate pairs. None passed deterministic verification. None reached the reader, even as tentative hints. BEAM therefore gives no estimate of how a genuine promotion would affect answers.

## Results

[Mock answer credit](reader.csv) out of 200 temporal questions in 100 conversations. Each condition kept the 16,000-character evidence ceiling. The same answers were checked against the original and [local corrected-v1](../temporal-coverage/README.md) rubrics. All reader and local Gemma judgments were exact cache reuses. No official BEAM submission.

| Condition | Original | Corrected v1 |
|---|---:|---:|
| Combined search | 130 | 130.5 |
| Strict fields | 129 | 129.5 |
| Previous report/request split | 133 | 133.5 |
| Visible associations only | 133 | 133.5 |
| Deterministic promotion | 133 | 133.5 |
| Luna plus deterministic promotion | 133 | 133.5 |

The final three conditions had the same reader inputs as the split baseline. [Broad candidate lists](search.csv) still included the cited pair first on 59/195 questions and in the top three on 75/195. Keeping those lists was a design choice. They are separate from displayed evidence.

## Where verification failed

Of Luna's 19 proposals, [15 matched the action, seven also matched the short object and zero matched the entire normalized complement](funnel.csv). A full complement includes all the words that qualify the object, including its purpose or destination. Some details were essential. Other differences could have been harmless.

In conversation 10M-04 the splitter stopped at a comma. Two study plans for chapter 15 became identical to Luna, even though one mentioned section 15.2 and the other 15.3. Both were compared with a report about 15.2. The two [candidate pairs](proposed.csv) with premise IDs 982 and 993 share one [model input hash](links.csv). Restoring the missing sections reveals a disagreement. Matching sections alone would still leave the week unresolved.

## Positive controls

[Twenty synthetic cases](fixtures-results.csv) used eight intended matches and twelve cases where support should be withheld. Counts use one decision per case, including extraction misses.

| Stage | Intended matches found | Incorrect acceptances |
|---|---:|---:|
| Candidate generation | 7/8 | 7/12 candidates only |
| Luna proposal | 4/8 | 1/12 |
| Deterministic verification alone | 6/8 | 0/12 |
| Require both | 3/8 | 0/12 |

These examples informed the alias list and have no independent review. The joint rule can only narrow the deterministic set. In this small check it removed three correct acceptances and added no protection over the deterministic rule. Luna did identify a paraphrase outside the aliases, involving taking a picture. The verifier could not use it.

## Decision

Keep tentative associations searchable. Next, preserve the complete source span and compare structured qualifiers separately, such as chapter, section, object, quantity, units and the week being discussed. Test which details can be absent and which must match, with independently labeled examples before scoring again. The current evidence supports further work in Hug-Mun ingestion. No database change follows from this trial.

[Methods, costs, prompt sensitivity and Lean proofs](methods.md) · [Frozen protocol](protocol.md) · [Coverage extension](extension.md) · [Diagnostic](diagnostic.md)
