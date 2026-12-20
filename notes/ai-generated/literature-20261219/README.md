# AI-generated review · Can a plan help find a completed event?

Codex · 19 December 2026 · Targeted literature review · Independent review pending

**Keep the original passages and link related mentions. Require direct support for each answer field.** An appointment can point to the right repair. The appointment alone cannot establish that the repair happened. The strongest alternative worth testing is to defer some interpretation until the question is known.

[Search the sources](library.md) · [Versioned catalog](catalog.csv) · [Previous experiment](../temporal-clarification/README.md)

## What the original paper got right

TJ Sweet’s [May draft, §§1, 4 and 8](../../../archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/paper.md) separates storage rules from the decision to accept a claim. Our [55 related pairs](../temporal-clarification/results/proposals.csv) illustrate the distinction. Only 13 shared compatible calendar days, and none supported the requested relationship on both sides of such a pair. This gives us little reason to require two statements to prove the same stage. It also leaves the false-merge rate unknown.

| Original reference | What to build on | Boundary |
|---|---|---|
| [1] Han et al., [TG-RAG, pp. 1–2](https://arxiv.org/pdf/2510.13590v1#page=2) | Search within a time window for specific facts. Use time summaries to cover longer spans. | Its links between times and relations motivate an experiment. They do not show that native edge-to-edge storage is necessary. |
| [2] Srinivasan, [Stateless Decision Memory, pp. 1–2](https://arxiv.org/pdf/2604.20158v1) | Rebuild the view from the original log when the question arrives. | Ten cases. The paper reports residual model variability even at temperature zero. Save the model output if exact replay matters. |
| [3] Roynard, [April version](https://arxiv.org/pdf/2604.11364v1) and [June revision, pp. 1–2](https://arxiv.org/pdf/2604.11364v2#page=2) | Frequency of access affects visibility. It cannot make a statement more true. | The critique describes an earlier NornicDB design. The two revisions count as one source. |
| [4, 8, 9] [MemGPT, pp. 1–2](https://arxiv.org/pdf/2310.08560v2), [CoALA, pp. 4–5](https://arxiv.org/pdf/2309.02427v3#page=4), [LeCun, pp. 6–8](https://www.infinityexplorers.com/wp-content/uploads/2022/10/a_path_towards_autonomous_mach.pdf#page=6) | Keep context management, factual memory, experience and predicted states distinguishable. | These are architectural precedents. None establishes Hug-Mun’s accuracy. |
| [5, 6] Companion papers for [Mem0, §2](https://arxiv.org/pdf/2504.19413v1#page=4) and [Zep, §2.2.3](https://arxiv.org/pdf/2501.13956v1#page=3) | Compare candidate updates with existing facts and preserve both event time and recording time. | A later report can concern a different occurrence. Compare a newest-report rule against explicit correction links. |

## Prior work closest to the next experiment

1. **Linking across different truth claims has precedent.** Song et al. [§3.3, pp. 39–40](https://aclanthology.org/W16-1005.pdf#page=3) grouped an unconfirmed trip with a report of the trip occurring. Their event groups permit different levels of detail and factual status. Saurí and Pustejovsky [p. 8 of the PDF](https://aclanthology.org/J12-2002.pdf#page=8) and Yao et al. [pp. 1–2](https://aclanthology.org/2021.acl-long.122.pdf) motivate preserving who made each assertion and how certain they were. A witness, a person quoted by the witness and the event participant can be three different people.
2. **Retrieval can reopen the source.** Lu et al. [SEEM, §3.4.2](https://arxiv.org/pdf/2601.06411v2#page=4) follow a passage to an event and back to its supporting passages. Ahuja et al. [DISCERN, pp. 1–2](https://arxiv.org/pdf/2611.15729v1) retain competing versions and defer resolution. Jing Yu et al. [LazyMem, p. 1](https://arxiv.org/pdf/2607.22690v2) and Kuai Yu and Liang [Build on Recall, p. 1](https://arxiv.org/pdf/2612.21580v1) give concrete alternatives to doing all extraction up front. Compare these policies at equal total evidence cost, including intermediate reads.
3. **One change can silently remove another fact.** In Negi et al. [LangState, Tables 1–2](https://arxiv.org/pdf/2612.21429v1#page=4), two systems got 48/48 corrected facts right. One retained the unchanged answer detail in only 37/48. Ten omissions arose in extraction and one in replacement. These are version-specific automated results. Check the original write, each revision, the evidence returned and the answer.
4. **Small models merit a controlled test.** Pengfeng Song et al. [TEM, Tables 1 and 4](https://arxiv.org/pdf/2610.21900v1#page=7) held facts and order constant. Qwen3.5-9B went from 313 to 385 key-entity hits in 420 questions with historical labels. This measured presence of an entity string. It cannot establish correct explanations, transfer to BEAM or a general advantage over larger models.
5. **Test who supplied the evidence.** Yufeng Li et al. [Memory Echo, p. 3](https://arxiv.org/pdf/2610.17763v1#page=3) trace retrieved paraphrases to the parent source. Xiaoyang Li et al. [Appendix S, p. 34](https://arxiv.org/pdf/2609.30813v1#page=34) explicitly leave correction untested in that comparison. Islam et al. [LEDGER, Table I](https://arxiv.org/pdf/2611.20927v1#page=2) give concrete checks for restatement, deletion, supersession and historical answers. Test whether a conclusion survives withdrawal only when separate evidence still supports it.

## What changes for the paper

Duan et al. [Plasmod, pp. 2, 4 and 9](https://arxiv.org/pdf/2612.07772v1#page=4) is a direct database comparison. It derives canonical state from events, treats retrieval indexes as rebuildable views and resolves candidates back to authoritative records. Its materialization starts from normalized inputs. A broad claim that event-derived database memory is new would be difficult to defend.

A narrower research question is whether declarative constraints can keep **disputed reports available while preventing incompatible accepted versions**, with predictable overhead under concurrent writes. Compare application checks and database enforcement on identical histories. Record invalid commits, lost valid writes, historical answers, deterministic replay, latency and memory. Keep that evaluation separate from natural language extraction, consistent with the draft’s [evaluation plan](../../../archive/nornicdb/docs/research/papers/persistence-semantics-nornicdb/eval-plan.md). This is a proposed comparison. No superiority claim follows from the literature.

## Two experiments to run next

**First, change only which statement needs to establish occurrence.** Use a provisional event group for lookup. Preserve the participant, action, object, time role, date precision, speaker and source span per mention. Let one unambiguous assertion support an answer without requiring a second witness. Never transfer a deadline into an occurrence. Flag incompatible reports. Only an authorized correction to the same field can retire its earlier value.

| Same opening message | Follow-up | Expected answer about completion |
|---|---|---|
| Bike A booked for Friday | It was repaired Thursday | Thursday if the referent is unique |
| Bike A booked for Friday | The appointment was cancelled | Completion unknown |
| Bike A booked for Friday | Bike B was repaired Thursday | Completion of A unknown |
| Bike A booked for Friday | No further report | Completion unknown |

Add reschedules, later corrections and unchanged fields. Adapt [DC-Bench’s paired scoring, p. 1](https://arxiv.org/pdf/2612.01503v1) so both branches must be right. Compare fixed passages alone, current strict grouping, stage-specific evidence and interpretation at read time. Measure correct dates, false completions, cross-event transfers, unchanged fields and abstentions. Keep both BEAM rubric views and the 24-turn, 16,000-character limit. Replay fictional reports at receipt and final availability separately. Add unseen histories with independent review before generalizing.

**Second, test coverage before adding more reasoning steps.** [Hug-Mun’s hybrid run](../beam-m3/README.md) covered every cited event group in only 4/200 ordering questions. At least 34 required more than 24 distinct messages for full annotated coverage. [BEAM, p. 6](https://arxiv.org/pdf/2510.27246v2#page=6) scores presence and sequence together. Also measure them separately. Compare the current hybrid ranking with reserving space across conversation sections, then filling gaps from event links. Count every admitted message and character. Report the coverage ceiling separately.

Zhao et al. [SeaMem, Table D.9](https://arxiv.org/pdf/2612.13756v1#page=20) reported higher ordering scores with the planner removed at 100K, 500K and 1M. At 1M the score rose from 0.56 to 0.61. The comparison used one run per system, GPT-5-mini, and omitted 10M. It suggests a simpler control for our iterative retrieval. It cannot be ranked against [Hug-Mun’s 62.43% full-suite mean](../beam-m3/README.md).

## Scope

Targeted search of the draft bibliography, ACL Anthology, arXiv, full-text literature search and public paper copies through 19 December 2026. Search terms covered temporal retrieval, BEAM event ordering, event coreference, factuality, source dependence and agent memory corrections. The [catalog](catalog.csv) gives authors, versions, page counts, source links and hashes. These works vary in review status, tasks and evaluation settings. This is a selective review. No new BEAM or fictional trials ran.
