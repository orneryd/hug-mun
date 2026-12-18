# AI-generated methods · Date links

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) dcdd86f · [Prior calendar run](../temporal-leads/methods.md) b56540c · [BEAM authors, dataset, licenses and hashes](../beam-full/methods.md) · [Correction v1](../temporal-coverage/README.md) · [Retrieval](../temporal-ingest/methods.md) · [Milestone hints](../temporal-milestones/methods.md)

## Boundary

Reuse frozen broad selections, calendar packets, source turns, prior dates, question order and three search channels for 100 previously studied conversations. No new embeddings, source reranking, ground-truth event routing within the temporal slice or fresh access promotion. Each question uses at most 16,000 evidence characters. This is a **question-time** intervention after selecting the pair. It does not establish a reusable timeline at import.

[Candidate extraction](../../../scripts/ledger-first/neighbor_links.py) processed 193 missing sides in 107 selected pairs. Split visible user turns with the prior broad splitter. Require the entire matching assertion in its source excerpt. For each side, look at explicit full dates in that assertion, then one or two visible steps forward or backward including across user turns. Missing turns and clipped assertions block local continuity. Separately allow at most two distant candidates ranked by distinctive shared terms then distance and position. The limit counts date occurrences. Partial month and day expressions without a full stamp were flagged in 326 endpoint-by-assertion encounters, including repeats. No year was added.

Across BEAM there were 50 self, 28 neighboring and 67 distant candidates. Ten more candidates came from 11 synthetic controls. [Luna](../../../scripts/ledger-first/leads_luna.py) saw one target at a time with the requested event, selected assertion and ordered texts. Four concurrent requests maximum. Classify actual, planned, report or unsupported. [Meter](usage.json) covers 152 distinct classification requests and two new answers. All completed. The estimate uses the [previous client and rates](../temporal-ingest-luna/methods.md), not a provider invoice. No paid judge. [Reader](../../../scripts/ledger-first/neighbor_panel.py) reused 22 exact Luna answers. Local Gemma reused 25 judgments and produced three more with the [same pinned setup](../temporal-ingest/methods.md). Full text, model files and private caches remain outside Git.

## Rules and tests

[Python](../../../scripts/ledger-first/neighbor_trial.py) requires an in-scope positive position, admissible path length, unblocked wording, a date ordinal, identity evidence and the requested role. Self needs some shared language. A different assertion needs two shared terms including one at least five characters long, or a narrowly recognized immediate anaphor. These heuristics can misclassify both identity and intent. Plans are detected by request wording. Earlier schedule flags only encode recognized scheduled ends. In 100K-03-2 the reference describes a planned review even though the inherited start lacks a plan flag. Matching its dates does not verify an observed interval.

[Embedded NornicDB](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a) runs [candidate-specific paths](../../../evidence/epoch/neighbor_test.go) with ordinary nodes, NEXT_ASSERTION, PREV_ASSERTION, RELATED_MENTION and MENTIONS. Application code builds paths and checks continuity. Cypher validates the supplied path and fields. Python collapses equal accepted days and abstains on conflicting accepted days. It protects existing dates and prevents sharing one occurrence across sides. The [pair replay](../../../evidence/epoch/joint_test.go) evaluates the assembled proposals. Support checks agree with [Lead](../../../evidence/identity/Lead.lean). Date hints keep source turns and protected excerpts. [Decisions](decisions.csv) show 20 changed packets each for self and near, 27 for far. Rechecking an assertion can admit a date previously rejected by stricter source parsing.

[Seven Lean 4.23.0 theorems](../../../evidence/identity/Neighbor.lean) establish necessary support, neighbor distance, role agreement, preservation of an existing date in the typed extension, unanimity, conflict rejection and a stronger pre-vote veto. [Axiom audit](neighbor-axioms.txt). The executable model and Python agreed on 612 grouped decisions. Graph replay agreed on 155 paths and 600 pair decisions. These finite comparisons do not prove program equivalence, semantic truth, date parsing, coverage or the database implementation.

[Evaluation](../../../scripts/ledger-first/neighbor_audit.py) compares both ordered ordinals only when exactly two reference points each have one full supported date. Scores and source IDs are excluded until decisions freeze. Missing outputs receive no exact match. Source coverage excludes three ambiguous and two missing mappings. The descriptive bootstrap samples 100 conversations with replacement 10,000 times, seed 20261218 for date counts and 20261217 for earlier score and coverage code. [Diagnostics](../../../scripts/ledger-first/neighbor_diagnostic.py) use frozen votes after inspecting failures. Neither diagnostic generated new answers. A one-case trace replays temporal_packets.pack using milestone nodes, stored live hits and both extra channels, verifying the union hash in [coverage](coverage.csv). An initial attempt with pre-milestone nodes failed that hash check.

## Reproduction

Use the [prior environment](../temporal-leads/methods.md), private build, archived NornicDB revision and Go module override. Set lab to a new study directory, prior to temporal-leads-v1, quant and axes to their prior runs, n to an empty output directory. Copy calendar, answers and grades from prior. Existing responses require the private meter in lab. Live runs require explicit authorization, ALLOW_LUNA=yes and --live on classification and answering. Use the local judge only for grading.

```sh
sh evidence/identity/check-neighbor.sh
"$p" "$d/neighbor_links.py" prepare "$f" "$prior" "$lab"
"$p" "$d/neighbor_links.py" classify "$lab"
(cd evidence && HUG_NEIGHBOR="$lab" go test -race -count=1 -run '^TestNeighbor' ./epoch)
"$p" "$d/neighbor_trial.py" prepare "$prior" "$lab"
(cd evidence && HUG_JOINT="$lab" go test -race -count=1 -run '^TestJointReplay$' ./epoch)
"$p" "$d/neighbor_trial.py" render "$quant" "$axes" "$lab"
for phase in coverage answer grade
do
  "$p" "$d/neighbor_panel.py" "$phase" "$lab" "$b" "$h" "$o"
done
for phase in dates audit
do
  "$p" "$d/neighbor_audit.py" "$phase" "$lab" "$prior" "$b" "$o" "$n"
done
"$p" "$d/neighbor_diagnostic.py" "$lab" "$prior" "$b" "$h" "$n"
```

[Private artifact hashes](hashes.csv) · [Per-side decisions](links.csv), where veto records whether the stronger variant still returned a day. Ruff passed after formatting and lint corrections. The 53 selected Python tests and the Hug-Mun evidence module tests, race, vet, provenance and selected private replays passed with an existing duplicate -lobjc linker warning. The earlier epoch replay matched the prior output byte for byte. No NornicDB release verification or full 2,000-question run was performed.
