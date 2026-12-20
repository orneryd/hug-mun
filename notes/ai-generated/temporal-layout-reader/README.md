# AI-generated study · Can one statement support each event?

Codex · 20 December 2026 · Reused BEAM conversations and fictional reports · Independent review pending

**Qwen recovered seven supported choices and lost five.** For most events it never saw a supporting option. Keep the three candidates available and check the draft against the source before asking a model to choose. The [historical full-suite mean](../beam-m3/README.md) remains 62.43%. The answer comparison below is a separate local pilot.

## What did Qwen see?

The importer split each user message into assertions while retaining the original text and location. We rebuilt the graph in NornicDB, then sent Qwen one draft line at a time with its question and up to three statements in shuffled order. No examples. It could choose one or abstain. The graph stored suggestions separately from the time of any actual event.

| Stage | Expected events left | What prevented the others advancing? |
| --- | ---: | --- |
| All 200 ordering questions | 1,536 | Same ordering targets in both BEAM versions |
| A prior automated comparison paired a draft line | 621 | 915 lacked a pairing |
| Event count and citation group count agreed | 310 | 311 had no comparable mapping under this rule |
| Supporting words at a cited user statement | 264 | 46 lacked the required overlap |
| A supporting statement in the three options | 73 | 183 missed the message and eight showed a different statement from it |
| Qwen selected one | **51** | 22 chose a different statement |

These are [source diagnostics](loss.csv). The test requires a matching cited source and two shared reference terms. It can miss paraphrases and accept unrelated statements. The 915 unpaired items can reflect draft omissions or failures of the earlier matcher. A citation-count mismatch is a measurement limitation. [The earlier analysis](../temporal-timeline-axes/README.md) explains why matching a line and grading a whole answer can disagree.

The first-ranked statement supported 49 events. Qwen supported 51. Six questions improved, five worsened and 189 tied. The mean change in the fraction supported per question was **+0.13 percentage points** (paired 95% interval −0.46 to +0.72). Restoring the first choice on abstention did not change that count. When any line could supply support, the count fell from 163 to 151 and unrelated matches rose from four to six. [Totals](ordering-total.csv) · [Paired changes](ordering-delta.csv)

The router selected 234 questions. For 1,530 draft lines on all 200 ordering questions, 12 had no options and Qwen abstained 115 times. The other 34 questions produced 191 lines with 76 empty lists and 20 abstentions. In total Qwen received 1,633 separate requests and chose 1,498 statements. [Routing](routed.csv) · [Choices](selections.csv) · [Discussion order](discussion.csv)

**Would searching the surrounding message help?** In a follow-up, we ranked the full message before selecting its strongest statement. Three more expected events had support in the top three but five others lost it. Both variants fell from 73 to 71, −0.10 points (−0.55 to +0.33). Neither improved mean first-choice support. [Results](parent-results.csv) · [Events changed](parent-changes.csv)

## Did longer statements improve answers?

We separately ran Qwen on 40 paired questions from 40 different conversations across all ten abilities. Each layout had two 16,000-character evidence allowances. The earlier first pass stayed fixed. Gemma graded the answers locally using the upstream BEAM scoring functions. This comparison changed excerpt length and order. It did not use the new Qwen selections.

| Comparison | Earlier layout | Cost-aware expansion |
| --- | ---: | ---: |
| Pilot, original and corrected | 71.09% | 72.22% |
| Four ordering questions only | 31.81% | 25.57% |
| Three additional edited cases, original | 58.33% | 58.33% |
| Same three cases, corrected | 50.00% | 75.00% |

Eight pilot answers improved, 26 tied and six worsened. The mean difference of **+1.14 points** has a 95% interval from −2.34 to +5.02. Seven answers reached the 1,100-token cap and stayed in the analysis. On 27 questions with measurable reference terms, five retained more terms, six retained fewer and 16 tied. Of those five, two improved and three tied. The pilot contained none of the three edited questions. We kept them separate because they were deliberately selected. Regrading the same responses changed which layout led on one of the three. [Scores](answer-summary.csv) · [Paired results](answer-pairs.csv) · [Grades](grades.csv)

## Fictional police reports

Two of 20 reports were relays. At receipt only 15 direct reports had another available account of the same vehicle. At final review all 18 did. Entries show **correct / wrong / withheld** out of 18 direct reports.

| Link rule | Receipt | Final review |
| --- | ---: | ---: |
| Qwen, report text alone | 12 / 2 / 4 | 15 / 3 / 0 |
| Require every feasible trip to agree with Qwen | 6 / 0 / 12 | 12 / 0 / 6 |
| Allow the graph to supply a unanimous alternative | 10 / 0 / 8 | 15 / 0 / 3 |
| Graph alone | 10 / 0 / 8 | 15 / 0 / 3 |

Vehicle identity was separately ambiguous for seven reports at receipt and three at the end. No identity was wrong or conflicted across all feasible trips. Two final Qwen choices contradicted every feasible trip and four were possible in only some trips. The graph had additional map and checkpoint data. Ranking whole reports first led to ten right and eight wrong at final review, versus nine and nine with isolated statements. [Report links](reports-run.csv) · [Counts](reports.csv) · [Message comparison](parent-score.csv)

**Simulated follow-up.** The 180 feasible final trips represent 12 distinct assignments of vehicles. Reports r06, r19 and r20 could each be resolved by checking the third plate character. Two independent readings per report, plus one more on disagreement, resolved all three in 12 clean and 168 single-error scenarios. One reading per report gave a wrong identity in 48 single-error scenarios. Missing, late, withdrawn or conflicting duplicate readings left one identity unresolved in each of 144 cases. Two agreeing errors caused one wrong conclusion in each of 36 counterexamples. No observations were added to the benchmark. [Simulation](simulated.csv) · [Methods and proof limits](methods.md)

**Next test.** Audit the 915 unpaired events with independent review of a blinded sample. Compare a source-first event list with the current answer-first draft under the same budget. Distinguish omitted events, paraphrases and lines combining several events before changing retrieval.
