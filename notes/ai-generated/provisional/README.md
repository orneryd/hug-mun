# AI-generated study · Can we change our mind about an identity?

Codex · 17 December 2026 · Exploratory · Independent review pending

**We can separate two objects and still recover what we used to believe.** We have no evidence that the current grouping rule improves answers on BEAM. The rule misses most of the reports that would help.

[Protocol](protocol.md) · [Methods and reproduction](methods.md) · [Lean rules](../../../evidence/identity/Provisional.lean) · [Proof checks](axioms.txt)

## Two bikes

Suppose “my bike” and “my mountain bike” seem to refer to one bike. Later the owner supplies two serial numbers. We keep the original words and record a new decision. We can now ask about the same date using either the old or the new information.

| What was known at the time of the query? | First mention | Second mention |
|---|---|---|
| Only the conversation | Tentative group | Same tentative group |
| Both records independently identify A | A | A |
| A correction identifies B for that period | A | B |
| A later correction restores A | A | A |

This is an illustration. [19 Lean checks](axioms.txt) cover the revision rules, including preservation of earlier views, scoped corrections, replay and the need for individual evidence before naming an object. A reliable host still has to provide the evidence. A model can misunderstand the speaker and a host can attest the wrong ID.

## What happened on BEAM?

- **History worked under controlled changes.** We added synthetic evidence to two actual mentions in each of 92 eligible conversations. All 92 passed resolution, separation, restoration and earlier-view checks. Eight conversations had no eligible pair. These were [mechanical checks](synthetic.csv). BEAM supplied **zero** verified object IDs to this experiment.
- **Retrieval stayed flat.** Across [100 conversations](stores.csv) the importer tentatively reassigned 1,336 memberships, including 148 split decisions in 44 conversations. It changed 42 of 400 evidence packets. No cited ordering group was gained or lost.
- **The local reader lost half a point.** Six of 32 prompts changed, all for updates. On one question Qwen mentioned both the requested module’s 78% and a broader 85%. Only the earlier answer qualified the scope difference. Gemma gave half credit and zero respectively. The added clause carried no measurement. One machine grade is weak evidence of harm.

| Measure | Previous alias union | Split-aware graph |
|---|---:|---:|
| [Ordering groups, primary subset](summary.json) | 844 / 2,311 | 844 / 2,311 |
| [Ordering groups, all eligible questions](coverage.csv) | 909 / 2,590 | 909 / 2,590 |
| Update questions with required numbers visible | 143 / 164 | 143 / 164 |
| [Local ordering credit](mock.csv) | 2 / 16 | 2 / 16 |
| Local update credit | 11 / 16 | 10.5 / 16 |

The [paired mock](mock.json) had 31 ties, one loss and no wins. The estimated change was −1.56 percentage points, with a descriptive 95% interval of −3.12 to 0. The 16 ordering prompts were identical. This trial cannot establish an effect on ordering answers. It used eight previously studied conversations and local whole-answer grading. It is not an official BEAM score.

## Where the chain stops

Of 1,681 missing ordering groups, only **123** had any cited report containing a tracked mention. Only **one** had a cited report in a provisional group touched by the original search. [This post hoc count](opportunity.csv) gives an optimistic ceiling for walking farther **only within those groups**. A cited report can discuss several unrelated things.

**Next experiment.** Keep the query budget fixed. During ingestion separately record the event, participants, measured property, subject and scope, with a source span for each. Allow candidates beyond explicit “my …” phrases. Test whether more missing groups become reachable and manually review wrong joins before using any inferred link to update state.
