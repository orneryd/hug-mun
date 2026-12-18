# AI-generated study · Can repeated reads make a fact?

Codex · 17 December 2026 · Exploratory · Independent review pending

**Use reads to schedule a review. Require separate evidence to approve the claim.** At 100 reads the candidate still had one source. A second, separately supplied witness changed eligibility. A contradiction suspended it. This is a controlled application test, separate from BEAM.

[Protocol](access-protocol.md) 704d8aa · [Measurements](access.csv) · [Database probe](../../../evidence/accessprobe/main.go) · [Application test](../../../scripts/ledger-first/semantic_access.py)

## What the database did

The [pinned NornicDB release](https://github.com/orneryd/NornicDB/tree/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5) ran four Cypher policy statements on an isolated in-memory Badger store. We inserted a provisional repair report with one source and verified set to false. The [policy](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/docs/skills/promotion-policies.skill.md#L50) updated access metadata. We called [Flush](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/pkg/knowledgepolicy/access_flusher.go#L194) after each query and evaluated [ScoreNodeWithProperties](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/pkg/knowledgepolicy/scorer.go#L63) at a fixed age of one half-life.

```cypher
CREATE PROMOTION POLICY review_candidates FOR (n:Candidate) APPLY {
  ON ACCESS { SET n.accessCount = coalesce(n.accessCount, 0) + 1 }
  WHEN n.accessCount >= 3 APPLY PROFILE 'review_tier'
}
```

The [profile](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/docs/skills/knowledge-policies.skill.md#L165) used multiplier 1.5 and cap 1 with a separate exponential decay binding. Returning the text scalar left the counter at zero. Whole-node reads 1 and 2 scored 0.50. Reads 3 and 100 scored 0.75. The node properties were unchanged throughout. The [release regression test](https://github.com/orneryd/NornicDB/blob/164e2057b8ca4a3f3b9f1d22ad592ac0366278e5/pkg/cypher/knowledgepolicy_on_access_e2e_test.go#L378) also distinguishes scalar projections. Do not assume every compact query produces an access signal. The source passages above were checked locally on 17 December 2026.

## What Hug-Mun did

The [Lean gate](../../../evidence/identity/Tiers.lean) emits two independent decisions. The first requests review for a hot profile at or above the threshold if this revision has not been reviewed. The second applies the previous [promotion rules](../promotion/methods.md) regardless of heat. The [five theorems](tiers-axioms.txt) include invariance under any counter, profile and checked flag, the need for distinct sources and the inability of popularity to override a live conflict. They assume accurate metadata and complete conflict sets. The checked flag is a fixture input. No persistent queue, lock or automatic background worker was installed.

For the scheduling exercise, the measured counter and profile were replayed with synthetic signed-off identity, effective day and claim meaning. Reusing one report twice failed. With a second differently worded source, the same counter permitted verification. The cold control with both sources was also eligible. A conflicting report suspended eligibility. Hug-Mun projected the approved interval into a **second** isolated database. Three as-of reads returned unknown, fixed, unknown. The application supplied the evidence and issued the write.

## Recommendation

Track review by conversation, entity, property, effective day and evidence revision. Deduplicate retries and repeated reads of the same revision. Prioritize popular pending claims, but recheck corrections immediately even for rarely accessed records. Keep the review queue outside scoring and write the supporting source references and half-open validity interval only after verification. A scalar-only application needs a separate, explicit review signal if these reads should count.

## Would the trigger reach many claims?

In a separate [simulation](exposure.csv), each distinct BEAM prompt containing an observation counted as one access. A three-prompt threshold flagged 22/1,053 observations under the previous policy and 23/1,053 with the combined policy. In both, only six flagged observations were classified as exact. These represent demand for a passage, with no estimate of truth. Based on only four prompts per conversation, the simulation cannot choose a production threshold.
