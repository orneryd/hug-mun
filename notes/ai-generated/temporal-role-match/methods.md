# AI-generated methods · Event roles and conditional identity

Codex · 20 December 2026 · Reused BEAM and synthetic cases · Independent review pending

[Plan](plan.md) b76de3d · [Contrast key](contrast-key.csv) 10446a4 · [Scoring rules](protocol.md) 4d3f8c5 · [First lock](seal.csv) 0a0912d · [Exploratory extension](follow-up.md) 75dd24b · [Second lock](extra-seal.csv) aae9b62 · [Information audit](audit-plan.md) e62a2b6 · [Implementation](https://github.com/orneryd/hug-mun/tree/0b0979ec0171b24880babcce95683bfe9b9dd144/scripts/ledger-first)

## Research context

Zhiyi Song et al., [Event Nugget and Event Coreference Annotation](https://aclanthology.org/W16-1005.pdf#page=3), ACL 2016 workshop proceedings, pp. 39–40, describe grouping mentions despite differences in arguments, specificity and modality. This motivated evaluating loose retrieval separately from strict acceptance. Their annotation policy supplies no proof of identity.

Ali Rahbar, [My Mom Is Not Your Mom](https://arxiv.org/pdf/2612.25673v1#page=3), arXiv 2612.25673v1, Table 1, distinguishes speakers, relational references and roles over time. This prompted the speaker-swapped controls. Our fixture supplies speaker scope and cannot evaluate automatic resolution of that scope. Both originals accessed 20 December 2026. A second library search on trajectory ambiguity produced no additional work used here.

## Inputs

Start at [Hug-Mun 6d90413](https://github.com/orneryd/hug-mun/tree/6d90413229a49dc056da943f94dd02d03f723264/notes/ai-generated/temporal-selective-open). Reuse [data, rights and checksums](../beam-full/methods.md), [prior model settings, prompts and pair evaluator](../temporal-joint-assignment/methods.md), [locked evidence budgets](../temporal-selective-open/methods.md) and [fictional reports](../temporal-agreement/routes-plan.md). Original and corrected v1 have identical questions. The three rubric edits leave ordering targets unchanged. There are no new paid calls, generative answers or judge calls. The parser runs are fresh. BGE-M3 search, Luna drafts, earlier Qwen decisions and local Gemma comparisons are cached.

The [input builder](../../../scripts/ledger-first/role_match_inputs.py) verifies sealed packets, user graphs and draft hashes. The initial trial used archived graphs. We independently rebuilt the report chains and packet inputs, reran the parser and verified all selected decisions. Each width is a separate alternative with 16,000 evidence characters per pass including addresses and separators. The hybrid order is cached from the original search over full messages, giving the follow-up access to an additional signal. No extra text enters a packet.

## Algorithm

The [offline parser](../../../scripts/ledger-first/role_match_parse.py) uses spaCy 3.8.7 and en_core_web_sm 3.8.0 without NER on 527,934 distinct visible texts, questions, drafts and controls. Each verb gets its own overt subject and direct object, with passive roles reversed where available. Simple aliases and qualifiers are heuristics. For example, treating a visit and seeing someone as related can overmatch. Question marks and uncertainty can suppress valid candidates. The code never rewrites a source. Shared first-person scope is assumed within each BEAM user stream. Neither noun equality nor shared scope proves real identity.

The [graph](../../../scripts/ledger-first/role_match_graph.py) materializes relevant shared actions as provisional frames keyed by report, offsets and verb ordinal. NornicDB enforces an epoch constraint. Reads at half the last visible report number and the final cutoff check the returned frames before [ranking](../../../scripts/ledger-first/role_match.py). This verifies availability, not the historical predictability of the draft. The [small bonuses](../../../scripts/ledger-first/role_match_boost.py) use the same parsed fields and user-report order. The near variant adds both the small role and proximity bonuses to the prior-rank arm. It cannot isolate proximity on its own. The hybrid-only arm compares turns for questions, with no event-level assertion claim.

For [fictional retrieval](../../../scripts/ledger-first/role_match_reports.py), enumerate the [previous travel constraints](../../../scripts/ledger-first/action_windows_tracks.py) at each receipt and final cutoff with zero unmasked plate mismatches. Keep every feasible path. [Cypher](../../../scripts/ledger-first/pair-alignment.cypher) compares placements across paths. Require identical vehicle assignments for the pair in all paths. The direct method picks the earliest listed alternative satisfying this requirement. Filtered methods scan up to three ranked alternatives. The first receipt has no other candidate. [Version checks](../../../scripts/ledger-first/pair_alignment_graph.py) include an overlap rejection, historical reads and a recorded-time asOf replay. The 20 fictional texts fit in full. [History counts](history.csv)

## Measurement and proof limits

[Offline scoring](../../../scripts/ledger-first/role_match_score.py) opens keys after selection. The [ordering rows](ordering.csv) reproduce every original lexical choice and prior witness score. The primary measure counts agreement with the fixed judge pairing, cited turn and two shared reference terms within a selected excerpt. Equal list lengths do not ensure that source positions correspond. Pooled maximum matching ignores which line supplied a candidate. Negative controls rotate references by two questions across conversations. The [fields audit](fields.csv) tests support on all required occurrences within one cited option. It uses keys only for diagnosis.

The question-only comparison counts three different turns, or fewer on abstention, against 6,389 clear citations. [Per-question status](coverage.csv) excludes 209 absent, 16 empty, one missing, 41 ambiguous and 289 non-user sets from this measure. Paired percentile intervals resample whole conversations 10,000 times using seed 20261218. No multiple-comparison correction. Treat follow-ups as exploratory. The synthetic controls are authored examples, not validation on unseen data.

[Nine Lean theorems](../../../evidence/identity/RoleMatch.lean) cover required fields, scope, role reversal, uniqueness, nonempty unanimous histories and a bound on one-report observations. The [runner](../../../evidence/identity/RoleMatchMain.lean) checks counts for the single-choice rule and history comparisons. The [audit](../../../scripts/ledger-first/role_match_audit.py) enumerates every pair of surviving vehicle assignments and constructs lists of differing reports and reports distinguished by the proposed tests. Lean checks the upper and lower certificates. The proof assumes complete and accurate lists. Parsing, feasibility enumeration, offset integrity and real-world semantics are outside Lean. The [time-only bound](information.csv) groups paths by their entire vector of exact times.

## Replay

Python 3.12.16, [parser dependencies](../../../scripts/ledger-first/line-evidence-requirements.txt), macOS arm64, Lean 4.23.0, integrated NornicDB 5a7aa4515ecc3bbd43dce1528bb808593ad642ab. Use the [previous study’s replay prerequisites](../temporal-selective-open/methods.md) and the action windows index. The executable expects absolute paths. The optional final argument `--verify-existing` checks frozen outputs after the parser and graph stages have been run separately.

```sh
export SCRATCH_ROOT NLP_PYTHON
bash scripts/ledger-first/replay-role-match.sh "$BASE" "$AXES" "$PACKETS" "$WINDOWS" "$NEW"
```

The clean run parsed all texts again and matched the first parse byte for byte. Graph reconstruction and the bonus run used the same commands separately, followed by the verification option. All 27 tests and 18 generated CSV comparisons passed. Lean checked 7,498 selection counts, 1,428 pair comparisons across cutoffs and 66 assignment pairs. Initial formatting and lint findings were fixed. No failed inputs were excluded.
