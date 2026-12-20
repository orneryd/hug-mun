# AI-generated methods · Finding an earlier account

Codex · 20 December 2026 · Local development runs · Independent review pending

[Results](README.md) · [BEAM protocol](plan.md) · [Later-neighbor protocol](dual/plan.md) · [Amendment protocol](amendments.md)

## Sources and scope

Use the data revision, license and split hashes in [BEAM provenance](../beam-full/methods.md), the [BGE-M3 cache](../beam-m3/methods.md), [span inventory](../temporal-event-spans/graphs.csv) and [dated user packets](../temporal-intact/methods.md). The 100 conversations span 100K through 10M, with 20 questions each. These data have been used repeatedly. Nothing here is held out.

Pengfeng Song, Yunkai Zhuang and Liye Shi, [TEM: Temporal State Tracking Memory for Large Language Model Agents](https://arxiv.org/pdf/2610.21900v1#page=5), v1, Algorithm 1 on page 5 and Figure 2 on page 6, accessed 20 December 2026. We borrowed the distinction between retaining versions with evidence and ordering candidate evidence by session. Our similarity links lack a confirmed subject and relation. We do not reproduce TEM or compare its scores.

NornicDB [guided retrieval](https://github.com/orneryd/NornicDB/pull/2437) at 0a3ac8c898bf44101937263479975e502bdafe1d and [projected relationship links](https://github.com/orneryd/NornicDB/pull/2440) at 945b20ea038443bd62f28c40326e2897bf10c70a share [base 9316f3b](https://github.com/orneryd/NornicDB/tree/9316f3b31ab06a44600d2f1a4da838d139b8c112). The integrated source tree was 2f65906839744b682cc6ef7d367f91dc072b2788. Use the pinned Badger replacement in the [replay script](../../../scripts/find-prior/replay.sh). AttentionIndex and the field vote stayed off. All stores were isolated. No paid requests.

## Controlled admission

[Input cases](../../../scripts/find-prior/amend.py) · [Persistent probe](../../../scripts/find-prior/repair/main.go) · [Review prompt and decoding](../../../scripts/constraint-ingest/trial.py)

One synthetic timeline per case covers a single subject and property. Two periods of testing touch on January 4. The second ends January 8. All periods exclude the end. Another property and another bike serve as distractors. The ambiguous case adds a second supporting report to the same period. There is no prior ID in the incoming message. Fields are supplied by the fixture. It is an assumption that a single matching source is required even if two sources agree.

```cypher
CREATE CONSTRAINT one_current FOR ()-[r:CURRENT]->() REQUIRE MAX COUNT 1
```

```cypher
CREATE CONSTRAINT valid FOR ()-[r:STATE]-()
REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.version
```

The active pointer runs from a slot to a timeline version. STATE runs from that version to its source report. Version names are local to one isolated slot. Production use would require a distinct key for each slot and version. A temporal or cardinality error must leave no attempted edge. Save the exact error and attempted claim. The local reviewer receives the violation class, a proposed prior text and the incoming text. Review also runs when no target qualifies. In that case the broad search result is context only.

A CHALLENGES link runs between two CLAIMS relationships. Require the incoming report first and check the returned pair against stored link IDs. Initial eligibility checks use the fixture's full set of reports, independent of retrieval rank. A trusted change requires a positive vote, explicit intent, permission, a changed value, one matching source, the same retrieved source and a historical state containing the full period. Ranking cannot settle an ambiguity. We used three-dimensional synthetic vectors and hybrid retrieval to exercise the procedure. No representation quality claim follows from these vectors.

Copy unaffected periods into a second version. Split the affected period into up to three nonempty spans. Verify every day before moving CURRENT. Retain the first version and attach CORRECTS between the exact claim edges. Check both histories, original texts, current pointer, rejection, review and correction link after reopening. Separate writes in this fixture have no crash-atomicity guarantee. The model has no database write interface. We did not implement a background review service or retry queue. Late, nonconflicting additions were tested separately in the [previous study](../constraint-ingest/README.md).

The local binary review used the [previous model and decoding settings](../constraint-ingest/README.md) with Qwen3 0.6B GGUF SHA-256 ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a. Quantization provenance remains unverified. Fresh inference used llama.cpp build 11669, CPU, two threads, one request at a time, greedy Yes or No, seed 20261220 and 2,048 tokens of context. Twelve calls used one server. Forced votes were offline. The binary question concerns explicit correction language. The counts in the main table measure application decisions, not reviewer accuracy.

[Six Lean statements](../../../evidence/identity/FindPrior.lean) use ordered natural numbers, a nonempty contained correction and an abstract eligibility predicate. They establish interval coverage and exclusivity, exact change when values differ throughout, preservation of later times, rejection of ambiguous targets and the need for permission. [Axiom inventory](../../../evidence/identity/CheckFindPrior.lean) checked with Lean 4.23.0. The proofs do not establish extraction quality, database behavior or equivalence between Go and Lean.

## Finding candidates in BEAM

[Discover](../../../scripts/find-prior/discover.py) · [NornicDB probe](../../../scripts/find-prior/main.go) · [Pack](../../../scripts/find-prior/packet.py) · [Score](../../../scripts/find-prior/prior_score.py)

1. Verify cached 1,024-dimensional BGE-M3 inputs and hashes. Each document embeds the first 2,200 user characters plus up to 240 reply characters. Begin from the saved porter-hybrid-24 order. No category, rubric, citation or reference answer enters retrieval.
2. For each distinct seed, take the 32 nearest earlier exchanges by cosine. Add the Dice overlap of stemmed user terms longer than two characters. Require a shared alphabetic term. Retain two candidates, favoring a later index on exact reranking ties. This approximates ingestion lazily for seed reports. The exploratory index uses one earlier and one later candidate at the final cutoff. Both links point back in report order. A later neighbor is unavailable until received.
3. Use an in-memory store per question. The union has at most 72 reports. ASSERTS joins each report to its source. CANDIDATE connects the two ASSERTS edges via the PR projection. ADJACENT instead joins the seed to the nearest earlier pooled report. The synthetic clock advances one second per turn. Each projected link is valid from the later report until one tick after the cutoff. These times encode report order only.
4. Run CALL db.retrieve with the question vector and report text. Use a limit and pool of 100, width 32 and minimum RRF score zero. Compare ordinary ranking, joint path scoring, destination scoring and adjacent joint scoring. Validate every returned leading guided pair through the edge-link reader. Each graph produced 6,000 checked pairs across 2,000 questions and three guided methods. No empty path required the planned ordinary-search fallback. Sorting only the ordinary first two by descending source turn was a later diagnostic.
5. Seal each [rank file](seal.csv) and [packet change](changes.csv) before applying the scorer. For source coverage, start from the same saved 32,000-character two-page user evidence, including handles and newlines. Try absent reports from the first two, then in a separate analysis up to 24. Require a complete assertion with query overlap. Evict the least overlapping redundant excerpts, preserving at least one per existing source. The [wide backward control](wide/suite.csv) separates width from [changing directions](dual/suite.csv). Both use the same ceiling. A retained source can still lose useful words.

## Scoring and exclusions

[All questions](paths.csv) · [Pairs](pairs.csv) · [Per-question coverage](coverage.csv) · [Categories](suite.csv) · [Two-sided pairs](dual/pairs.csv)

For pairs, require nonempty, disjoint original and update citation sets resolving uniquely to user turns. Among 200 updates, 1 lacked citations, 9 had empty groups, 1 had ambiguous IDs and 9 further cases failed the distinct-pair requirement. The 180 eligible pairs span 99 conversations. Count at least one source on each side. The primary ordinary comparison gained 9 and lost 14 under joint ranking. The exploratory two-sided comparison against its own ordinary pool gained 4 and lost 13. At six results the ordinary and joint methods tied at 124 in the primary run and 127 in the exploratory run. The original seed reached 128. Intervals use the [paired conversation bootstrap](../../../scripts/ledger-first/intact_score.py) within length, 10,000 draws, seed 20261220. They are descriptive, with repeated use and no multiplicity correction.

Complete packet coverage requires all cited sources. Across 2,000 questions exclude 209 absent, 16 empty, 1 missing, 41 ambiguous and 289 with non-user citations. All 2,000 citation lists agreed across rubric versions. Three rubrics changed. On 1,356 measurable cases compare the share of distinct reference terms absent from the question and present in cited user text that survive in excerpts from those sources. Results were identical across rubric versions. Primary guided packets averaged 78.456%, unchanged. The wider backward pass improved one question and worsened one. The two-sided wide pass worsened one and improved none. The measure cannot verify entailment.

## Fictional reports

[Witness probe](../../../scripts/find-prior/witness.py) · [Route design](../temporal-agreement/routes-plan.md) · [Earlier comparison](../temporal-answer-spans/police/choices.csv) · [Per-report output](witness.csv)

Use the saved report proposals and incident windows, initial anchors only, 18 independent reports and no relays. All reports fit the 16,000-character ceiling. Use the earlier Cypher travel checks and enumerate feasible assignments with zero known plate mismatches. At each arrival, link the new claim to each earlier claim whose feasible vehicle set strictly shrinks. Actual receipt order determines visibility. For retrieval use the exact earlier text as query and 256-bin normalized hashed term vectors. A hit returns the report with a contributor among the first two. Count empty paths as misses here. Joint search had 15 empty paths on receipt and one at final cutoff. The other returned paths sometimes concerned unrelated reports. Only the four affected queries had an eligible contributor at final cutoff. The narrowing rule was computed before consulting the key. The solver determines identity independently of retrieval.

## Replay

macOS 26.5.1 arm64, Go 1.27.4, Python 3.12.16, NumPy 2.5.5, PyArrow 26.0.1, HTTPX 0.29.0 and Lean 4.23.0. Use the earlier [research environment](../temporal-intact/methods.md) and both PR commits in a local clone. The first command rebuilds the stores with recorded votes. The optional third argument adds the research data runs, requiring the private scratch layout and prior caches. Choose fresh absolute output paths.

```sh
bash scripts/find-prior/replay.sh "$NORNIC_CLONE" "$NEW_OUTPUT"
bash scripts/find-prior/replay.sh "$NORNIC_CLONE" "$ANOTHER_OUTPUT" "$SCRATCH_ROOT"
```

An initial Go build used the wrong BulkCreateNodes return count. An initial packing command lacked the ledger-first import path. A test import collided with a prior scorer and the first scoring script reused a key for two different update counts. We corrected the calls, renamed the scorer and split the counters, then reran affected checks. The original packet coverage table did not change. The broad forced-approval pilot is retained as a failed comparison. The local model votes were recorded once. No official grading was attempted.

The clean-source replay reproduced four amendment tables across 48 stores from recorded decisions and all three fictional-report tables. A separate spot check regenerated all 80 rankings for the first two 100K conversations in both graph variants. The full BEAM retrieval run was performed once per variant. We did not repeat all 4,000 rankings. Four Python checks and the two focused Go race tests passed, including 1,600 eligibility combinations. The evidence module passed its pinned dependency, test, race and vet checks independently of the integrated probes.
