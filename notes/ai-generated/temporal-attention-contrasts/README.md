# AI-generated study · Can training on lookalikes recover more events?

Codex · 19 December 2026 · Exploratory replay · Independent review pending

**No gain.** Both training variants selected exactly the same first choices on 390 mapped BEAM events. The best previous selector still wins on this panel. These are source and day matches. They do not measure answer quality.

## Where evidence drops out

| Stage | Events / 390 | Both events / 195 |
| --- | ---: | ---: |
| A compatible choice exists in the extracted window | 288 | 126 |
| A compatible choice survives native top five | 211 | 71 |
| Lookalike training with attention | 99 | 18 |
| Lookalike training with attention switched off | 115 | 26 |

The first two rows are [retrospective ceilings](results/roles.csv) using the labels. Each side of the question was checked independently. A single coherent answer may require more evidence. Of 195 questions, 69 lacked a pair in the extracted data, 55 more lost one or both matches at shortlisting, and the attention ranker missed 53 of the 71 available pairs. The existing [selector](../temporal-attention-dials/README.md) got 36 pairs using its own choices.

The time test rarely had a chance to work. Of 390 endpoints, 301 had a requested role. Seven had both a matching and a different unconditioned time role somewhere in the extracted window. Zero retained both among the top five. These counts use machine-assigned roles. Even those seven may involve unrelated events. The diagnostic was added after the plan. It cannot distinguish an extraction failure from genuinely absent evidence.

**Next test** — keep five slots. Compare native fusion against keeping one candidate for each distinct, supported time role for the same actor and action. Measure lost matches as well as recovered pairs, with separate counts before and after shortlisting. Test role extraction on independently annotated contrasts first.

## Controlled comparison

The [plan](plan.md) at 1d582a8 precedes the [prediction hashes](results/seal.csv) at 64cbda7. Each synthetic list includes a wrong time role. In the lookalike arm that competitor inherits the target's actor, action and object similarity values. The other fields stay fixed, including the simulated fusion score. This is a feature intervention. The auxiliary training ran offline on a copy of the plugin fit. No LLM read the reports again.

| Training after import | Attention | Synthetic / 512 | Source and day / 390 | Pairs / 195 |
| --- | --- | ---: | ---: | ---: |
| None | On | 257 | 103 | 21 |
| None | Off | 279 | 118 | 29 |
| Random competitor | On | 365 | 99 | 18 |
| Random competitor | Off | 304 | 115 | 26 |
| Lookalike competitor | On | 365 | 99 | 18 |
| Lookalike competitor | Off | 304 | 115 | 26 |

[Simulated histories](results/simulation.csv) · [Choices](results/choices.csv) · [Hits](results/hits.csv) · [Scores](results/scores.csv) · [Paired changes](results/paired.csv)

With attention on, lookalikes versus random competitors gave zero wins and zero losses. The 95% conversation bootstrap interval collapses to zero on these data. This does not establish equivalence elsewhere. Within the lookalike fit, enabling attention gained 18 matches and lost 34 (−4.10 points, exploratory 95% interval −7.73 to −0.26). All six arms had 38 missing choices. The 512 new simulations test a generator with known roles. They cannot establish transfer to conversation.

## Answers and fictional reports

The original and corrected-v1 views use identical retrieval labels. The [existing duration checks](../temporal-activity-action/results/calendar.csv) remain fixed in each view at 2/150 correct, 148 withheld, zero wrong, or 1/121 correct and 120 withheld under strict scoring. No suggestion became a fact. No new full-suite score or proof of extraction accuracy follows.

[Movement decisions](results/motion.csv) at receipt and final used the same report alone. Both new fits with attention selected all four explicit movements correctly, with 16 withheld including two relays. Both new fits without attention called [r01](../temporal-agreement/reports.csv) weaving instead of drifting, leaving three right, one wrong and 16 withheld at each cut. Both original controls were correct on all four. The small panel and shared movement detector limit interpretation. The fixed [vehicle policy](../temporal-activity-action/results/reports.csv) on 18 independent reports went from 5 to 10 correct, 11 to 6 ambiguous, 13 to 8 withheld including two unknowns at each cut, zero conflicts and zero wrong.

## Audit and reproduction

[Inputs, licenses, research sources and environment](../temporal-attention-dials/methods.md) carry over from Hug-Mun a30e1e97c7ac27aa092ad88d8f3d90a2b93e1edf. Same cached BGE-M3 vectors, 200 previously inspected temporal questions, up to 24 turns and 16,000 characters. Five unmapped questions are excluded from scoring only. No reference labels enter training or retrieval. The [trainer](../../../scripts/ledger-first/dial_contrast.py) uses the seeds and steps in the plan. The [scorer](../../../scripts/ledger-first/dial_contrast_score.py) uses 10,000 conversation resamples with seed 20261218.

The first run and a diagnostic retry stopped before scoring. A score range of 0.02163 triggered NornicDB's [flat-score rule](https://github.com/orneryd/NornicDB/blob/6cacad7d26c8d1a49dd6a00b966c58be6383f14a/pkg/search/rerank_candidates.go#L83-L95). We [tested](../../../scripts/ledger-first/test_dial_contrast.py) the boundary and corrected the [harness](../../../scripts/ledger-first/dial_native.py) to require native order below 0.05 and stable score order otherwise. The original predictions reproduced. After sealing, an equality check caught the movement regression. We used the [shared scorer](../../../scripts/ledger-first/dial_score.py) to count errors and verified its original output byte for byte. No predictions changed.

Start from an absolute private scratch root, the prior field cache and a completed [dials replay](../../../scripts/ledger-first/replay-dials.sh) containing its native binary and private plugin weights. The integrated local NornicDB experiment used f0cbcba91a9130f79417eb69dda616703cdbf066. The [archived patch](../../../scripts/ledger-first/native-attention.patch) reproduces the native runner on release 6cacad7d2.

```sh
d="$PWD/scripts/ledger-first"
notes="$PWD/notes/ai-generated"
export PYTHONPATH="$d" VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir "$TRIAL"
ln -s "$DIALS/native" "$TRIAL/native"
python3 -m unittest test_dial_rank test_dial_contrast
python3 "$d/dial_contrast.py" "$SCRATCH_ROOT" "$notes" "$FIELD_CACHE" "$DIALS" "$TRIAL"
python3 "$d/dial_contrast_score.py" "$SCRATCH_ROOT" "$notes" "$TRIAL"
for f in "$notes/temporal-attention-contrasts/results/"*.csv; do cmp "$f" "$TRIAL/output/${f##*/}"; done
```
