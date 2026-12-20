# AI-generated methods · Activity, action and field attention

Codex · 19 December 2026 · Exposed development data · Independent review pending

[Primary plan](protocol.md) ff4ce5f and [matrix addendum](vector-plan.md) 73bd624. The [implementation and two prediction seals](https://github.com/orneryd/hug-mun/commit/0b3745c0b1d75fd0caf1ad35c59a2b52ee67bf29) preceded reference scoring. The [overlap analysis](../../../scripts/ledger-first/activity_overlap.py) followed scoring. Prior outcomes were known.

## Source checks

Accessed 19 December 2026. See the [catalog](../literature-20261219/catalog.csv) for versions and checksums of the first two works.

- Zhiyi Song et al., [Event Nugget and Event Coreference Annotation, 2016, PDF p. 4](https://aclanthology.org/W16-1005.pdf#page=4). Mentions of one event can differ in factual status. This motivates separating lookup from assertion checks.
- Zhenke Duan et al., [Plasmod, v1, §3.1 and PDF p. 11](https://arxiv.org/pdf/2612.07772v1#page=4). Separate typed event state and retrieval projections. Our study uses source windows as local units. It does not establish globally stable event IDs.
- Ashish Vaswani et al., [Attention Is All You Need, v7, §3.2.1, equation 1](https://arxiv.org/pdf/1706.03762v7#page=4). Borrow the scaled dot product, row softmax and weighted combination. This pilot has no supervised training, learned projection matrices, attention heads or positional encoding.

## Data and decision paths

Reuse the [earlier study](../temporal-stage-owner/methods.md), [BEAM source, license, hashes](../beam-full/methods.md), [three-edit sensitivity view](../temporal-coverage/README.md), [protected contexts](../temporal-requery/protected/retrieval.csv) and [archived Luna readings](../temporal-precision/methods.md). BEAM annotations remain CC BY-SA 4.0. No new generative inference or paid judging. The upstream retrieval determined which source windows were available. The per-source field computation sees no questions, but the window inventory comes from a query-selected sample.

The [trial](../../../scripts/ledger-first/activity_trial.py) reuses the [embedded NornicDB harness](../../../scripts/ledger-first/claim_links_trial.py). It restores 2,240 event mentions and 2,248 claims, then adds 2,414 window-level activity mentions with an action, backup action and agent on a separate node. These are candidate representations even when fields are empty. The [frame code](../../../scripts/ledger-first/activity_action.py) checks exact database readback. Each source is keyed by its masked window digest. Question frames are built separately. Activity overlap uses the earlier [field comparison](../../../scripts/ledger-first/comparable.py) independent of verb equality. The topic string is checked on readback. The match uses the full signature from the same pointers. Ranking and matching run in Python. Historical date queries run in the embedded probe. No change to NornicDB.

A broad activity requires a shared identifying field with no explicit conflict. The fine action uses the [existing lexical normalization](../../../scripts/ledger-first/binding_rules.py) before the [broader phase map](../../../scripts/ledger-first/stage_rules.py). It still groups some synonyms. A backup is the sole distinct usable action from the separate claim pass within the same masked source span or endpoint. Both passes used Luna, so model errors may be correlated. The strict arm also requires equality of any requested actor strings and coverage of requested theme, person and ordinal terms. These are lexical approximations. The data cannot establish that the participants are identical.

Baseline verification is retained. The baseline diagnostic uses the [previous stage-only policy](../temporal-stage-owner/results/scopes.csv), checked for all 400 slots. The new admission route requires exactly one direct claim of the requested stage on a matching action, and a single eligible mention equal to the fixed selection. Existing date, revision and safety checks also apply. The stricter route adds a claim-to-verb check and a uniqueness check over directly supported candidates. That changes more than verb normalization for final answers. The earlier identity comparison isolates the verb change before those gates. The [identity table](results/identity.csv) counts old_identity and old_direct as compatibility audits of the nine retained dates. They are not newly verified facts.

## Vector comparison

The [field cache](../../../scripts/ledger-first/activity_fields.py) used the [local BGE-M3 setup](../literature-20261219/library.md), 1,024 dimensions, batches of four, 2,102 distinct case-normalized field strings including question and synthetic inputs. Cache keys use the complete string. The frozen vector manifest hash is in the [seal](results/vector-seal.csv). Text and float32 vectors stay private.

The [ranker](../../../scripts/ledger-first/activity_vectors.py) normalizes each nonempty field to unit length in float64. Each window has rows for action, theme and actor. Pooling normalizes the sum of rows. Separate scoring computes the average dot product across nonempty question fields with empty source matches worth zero. The attention arm keeps those same queries and scores but updates the source once before comparison. For a source matrix X, remove empty rows and compute:

```text
S = sqrt(d) X Xᵀ          d = 1024
S[i,i] = −∞
A = softmax_by_row(S)
Y = normalize_rows(X + A X)
```

This scaling corresponds to query and key norms of √d before division by √d. A single row stays unchanged. With two rows the off-diagonal weight is necessarily one, so each output is the same normalized sum. Only three nonempty rows allow a choice of neighbors. Sources with no fields are omitted. Ties within 1e−9 and empty questions abstain. Scoring uses source turn and compatible month/day, requiring agreement when both years are explicit. It cannot verify the predicate, infer missing years or produce durations. Both rubric views have the same queries and retrieval targets. Duration scoring is separate. [Paired intervals](../../../scripts/ledger-first/competing_audit.py) resample conversations 10,000 times with seed 20261218.

The fictional vehicle comparison reuses [range constraints and selective independent peer links](../../../scripts/ledger-first/origin_early.py). The exact variant requires the same maneuver for motion-only links, retaining the unique plate route. The decoupled policy uses the original vehicle results and independent literal action tests. A shared lexical detector admits unqualified movement phrases, then the matcher or vector ranker distinguishes the three action labels. Unknown motion remains withheld at both cutoffs. The hand-listed synthetic key was visible during design and the labels closely resemble the phrases. This is a wiring check with four positives. The report wording does not change between cutoffs.

## Reproduction

Apple silicon macOS, Python 3.12.16, NumPy 2.5.5, Lean 4.23.0, Go 1.27.4 in the evidence module. Point SCRATCH_ROOT at the private input cache and CACHE at the directory containing vectors.csv and vectors/. Use the [offline wrapper](../../../scripts/ledger-first/replay-activity-action.sh).

```bash
bash scripts/ledger-first/replay-activity-action.sh "$(mktemp -d)/study" "$CACHE"
```

An optional third argument reuses a checked origin-intersection build. For a separate fresh embedding study, use an empty private directory with an approved PAPER_EMBED_URL and run `python3 scripts/ledger-first/activity_fields.py "$SCRATCH_ROOT" notes/ai-generated "$CACHE"`. A different manifest is a new run. Do not overwrite the original seal.

The [scorer](../../../scripts/ledger-first/activity_score.py) checks both manifests before opening labels. The first run rebuilt the prerequisite chain and embedded probe. The linker warned about duplicate -lobjc. The second run reused the validated prerequisites and private vectors. All 27 tables matched byte for byte. Three focused tests passed. The Lean executable agreed on 1,244 trial comparisons and 1,600 fixed choices, plus 60 control comparisons and five choice tests. See the [theorems](../../../evidence/identity/ActivityAction.lean). They assume correctly encoded inputs. They do not certify extraction, cosine rankings or factual truth.

To reproduce the exploratory count of nonempty fields, use [activity_fields.fields](../../../scripts/ledger-first/activity_fields.py) on the same cache and notes paths, keep keys whose first element is source, then count nonempty strings per tuple. Unchanged regression tables remain in the [prior study](../temporal-origin-intersection/results/) and its [selective comparison](../temporal-origin-intersection/early/distinct.csv).
