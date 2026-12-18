# AI-generated study · Which bike did you mean?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Use the earlier conversation to interpret “it.” Keep weak clues searchable even when they cannot establish identity.** In a small controlled test, an exact name was enough. On BEAM, requiring Qwen to confirm the identity of earlier mentions cost seven cited groups. We did not grade answers in this run.

[Protocol](protocol.md) · [Follow-up protocol](questions.md) · [Methods, code and sources](methods.md) · [Previous baseline](../entity-first/README.md)

## A question with a missing name

We asked “When did I get it back?” after naming one of two objects, both objects or neither. Four pairs included a red and a blue bike. The earlier sentence was the only clue. We added two distinct return days to a test database for each pair.

| Input | Qwen with a name check | Name check alone |
|---|---:|---:|
| One object named, correct day returned | 7/8 | 8/8 |
| Both named, unanswered | 4/4 | 4/4 |
| No earlier message, unanswered | 12/12 | 12/12 |

Qwen declined the brass key. It never chose a wrong object here. The literal comparison was added after seeing that miss. The [24 calls](references.csv) reuse four object pairs. Several no-context prompts are identical. These [database checks](bindings.csv) say little about paraphrases, negation or conversations with several active topics.

## What changed on BEAM?

| Same evidence budget | Cited groups found out of 2,590 | All update numbers visible out of 164 |
|---|---:|---:|
| Previous hybrid search plus earlier mentions | 1,016 | 146 |
| Require Qwen agreement on sampled links | 1,009 | 146 |
| Also require shared terms or an identifier | 1,009 | 146 |

Six questions lost coverage and none gained. The [paired change](intervals.json) was −0.27 percentage points, with a descriptive 95% interval from −0.53 to −0.07. The 368-question primary subset moved from 949 to 942 of 2,311 groups, holding at 135 of 151 updates. The [32 tighter budgets](capped.csv) held at 66 groups and ten updates. The dated route alone stayed at 950 groups and 144 updates across the full comparison. [All variants](coverage.csv)

**Why a worse score can be informative.** Every [lost group](loss.csv) had a cited turn reached by a removed path. One path connected worry about a cover letter with worry about relationships. Another joined feedback from different people on different occasions. A useful passage can come through a bad link. The metric gives credit for reaching a cited turn even if the selected clause is irrelevant. We need human identity labels before claiming cleaner links.

## Can a question become a query?

A simple word rule [flagged 201 of 2,000 questions](route-check.csv), including all 200 labeled ordering questions. BEAM repeats distinctive question forms. Finding the operation is easier than identifying the right events. **Zero raw questions matched the seven exact forms.** A separate replay retrieved 78,284 candidate rows in the expected order. These are possible clues, not 2,000 answers.

Lean checked the rules for accepting a link and selecting a query. It cannot establish that the story is true, that a pronoun refers to a particular object or that all events were recorded.

**Next experiment.** Keep a broad search index alongside the confirmed timeline. Let the model propose a rewrite with the exact earlier passage. Compare that with literal matching on paraphrases, corrections, two objects with the same name and topic switches. Score wrong links and unnecessary clarification separately, then test answer quality at the same budget.
