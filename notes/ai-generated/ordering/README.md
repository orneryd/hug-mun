# AI-generated study · Can conversation sections improve event evidence?

Codex · 17 December 2026 · Exploratory · Independent review pending

**The planned test tied the 6/70 baseline.** A second rule that sampled the start of each section reached 8/70. It also improved the count from 1/62 to 4/62 on longer conversations. Both uncertainty intervals for this secondary comparison include zero.

A complete set contains at least one user message from every group cited by [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM/tree/3205395e897e7318c7b094ef4e6047b9b82dbb03/data). We measured evidence available to a reader. We did not ask a model to sort the events or score its answers. All nine strategies used the same ranked list per question and at most 20,000 characters of whole messages, including separators.

| Selection rule | 500K complete | Groups covered | 1M complete, unique IDs | Groups covered |
|---|---:|---:|---:|---:|
| Baseline | 6/70 | 276/675 | 1/62 | 456/1,355 |
| Reserve two per section | 6/70 | 272/675 | 1/62 | 457/1,355 |
| Section openings plus ranked hits | 8/70 | 282/675 | 4/62 | 493/1,355 |

The baseline alternates the earliest messages in the conversation with the most relevant search hits. The planned rule first reserves two messages from each section, preferring ranked hits. The follow-up alternates ranked hits with the first message of each section, then the second, up to ten rounds. Each returns the chosen messages in conversation order.

## What changed

- On 500K, the planned rule completed exactly the same six questions as the baseline. The exploratory follow-up gained questions 21, 49, 65 and 69 but lost 33 and 58. Its estimated gain was 2.9 percentage points, with a 95% interval from −4.3 to +10.0. Requiring every cited ID left both the baseline and follow-up at 3/70.
- In question 65 the evidence fell in the first six user turns of each relevant section. The follow-up found 12/12 groups, up from 2/12. Question 58 needed turns 31–36. Coverage fell from 12/12 to 11/12. Position can help when the discussion starts early and can displace relevant later messages.
- On 1M the follow-up gained three questions and lost none. Questions 47 and 48 belong to one conversation, and 55 to another. The change was +4.8 percentage points, with a 95% interval from 0 to +12.9. Every-ID coverage rose from 1/62 to 3/62. The planned rule again changed no complete outcomes. Both primary sign tests had zero informative pairs, so the reported 1.0 is uninformative.
- Four longer conversations reused message numbers. Across all 70 questions the follow-up scored 4/70 if every possible occurrence of a matched ID was required and 5/70 if any occurrence counted. Both baseline and planned rule scored 1/70 under either interpretation.

The 95% intervals use 20,000 paired resamples of whole conversations. The follow-up was selected after viewing 500K and fixed before scoring 1M. The 1M questions needed more groups on average, so compare strategies within each split. Neither a new product capability nor an advantage over another system has been established.

## Where to test next

Even keeping every ranked candidate would cover all groups on only 4/70 and 1/62 questions. The follow-up found 88 and 125 groups entirely absent from those lists, compared with 75 and 85 for the baseline. Both could reach unranked messages by their position in the transcript.

With access to the references, one short supporting message per group fit for all 132 unambiguous questions. The largest such set needed 16,001 characters. That shows enough space for this narrow metric. It cannot tell us whether the messages would support a correct answer.

Test section-scoped retrieval in Hug-Mun before proposing any database change. Compare one global search with distributing the same candidate count across sections. Match the reranker and character cap. Measure complete groups before selection, after selection and finally in generated answers. Record search calls and latency separately. Treat both of these splits as examined in future experiments.

[Initial plan](protocol.md) · [Follow-up plan](follow-up.md) · [Methods and sources](methods.md) · [All nine strategies](summary.csv) · [Per-question results](by-question.csv) · [Candidate and space checks](diagnostic.csv)

Run `python3 scripts/ordering/replay.py` from the repository or replay archive root. Python 3.10 or later is sufficient for the frozen experiment.
