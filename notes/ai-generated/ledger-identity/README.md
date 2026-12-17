# AI-generated study · What can we prove about importing messy conversations?

Codex · 17 December 2026 · Exploratory · Independent review pending

**A model can suggest links without acquiring permission to rewrite history.** Lean checked 16 theorems about the policy that ran in this experiment. The policy assumes the application supplies reliable identifiers, evidence references and approvals. Two people calling something “my bike” provides no such guarantee.

[Explore 24 examples](index.html) · [Read the proofs](../../../evidence/identity/Admission.lean) · [Methods and commands](methods.md) · [Results](summary.json)

## The bug we found

A correction reached the importer before the original report. The first pass accepted only the original. Repeating exactly the same batch then admitted the correction. **One claim became two on retry.** The single-change replay proof was true and missed this failure.

The importer now tries a second pass in memory. If that would change the result, it holds the entire batch for review. The [regression](../../../scripts/ledger-first/test_identity.py) now gives zero changes on both attempts. Submitting the original first admits both approved changes. The theorem `batchReplay` covers any fixed batch and authorization list.

## What Lean checks

- Two distinct known object IDs cannot be linked. A tentative link cannot authorize a state change.
- Every new history entry must have exact approval. Existing history stays intact. If IDs were unique before an import, they stay unique.
- Within one scope, owner, subject, field and effective start, a correction must name the latest version and have a strictly later recording time.
- A batch made entirely of unverified or unauthorized changes leaves trusted history unchanged.

[19 controlled checks](history.csv) exercised the policy. In the [database readback](reads.json), removing approval for the day 4 correction and rebuilding changed the day 5 answer back from “under repair” to “fixed.” The separate day 7 repair still stood. The proofs cover the Lean policy. The parser, approval source, adapter, Cypher and database are outside the formal guarantee.

## Can a model help decide?

The [synthetic test](synthetic.csv) gave local Qwen 35B a vote on 24 pairs. The application retained control of object IDs, ownership and approvals. Results count tentative links.

| Fixture | Rules alone | Rules with Qwen |
|---|---:|---:|
| Same object | 8/8 | 8/8 |
| Different objects | 2/8 | 0/8 |
| Insufficient information | 5/8 | 5/8 |

Qwen caught the two false suggestions. It chose “same” or “different” on all eight ambiguous pairs. Neither condition produced a verified link. These are small constructed examples with hand-marked mentions. The results support testing a model as a second check on a proposed link.

## Did retrieval improve?

For [100 BEAM conversations](stores.csv), the policy evaluated 10,048 proposed links. It allowed 2,686 tentative links and deferred 7,362 for review. No model decided these links. The [paired audit](coverage.csv) reproduced all 400 earlier evidence hashes before adding the extra neighbors.

| Ordering evidence | Earlier chain | With tentative links |
|---|---:|---:|
| Primary subset, 175 eligible questions | 842/2,311 | 844/2,311 |
| All 191 eligible questions | 907/2,590 | 909/2,590 |
| Questions with every cited group | 15/191 | 15/191 |
| Updates with all checked numbers | 143/164 | 143/164 |

The primary gain was 0.09 percentage points. Its paired 95% interval was 0 to 0.22 points. Evidence changed on 76 of 400 questions. Only two gained an ordering group. These are coverage checks, with no new answer grades or official BEAM score.

**Keep the earlier retrieval baseline.** Next, label a small sample of deferred links with a second reviewer. Separate cases missing a reliable owner from those missing a distinctive identifier. Measure false joins before giving a model more discretion.
