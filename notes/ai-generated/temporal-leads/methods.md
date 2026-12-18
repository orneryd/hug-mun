# AI-generated methods · Luna and searchable leads

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) 59a0ff7 · [Previous experiment and source rules](../temporal-joint/methods.md) 3dae6d7 · [BEAM authors, versions, licenses and hashes](../beam-full/methods.md) · [Input hashes](../temporal-observations/support.csv) · [Previous Luna meter assumptions](../temporal-ingest-luna/methods.md) · [Corrections v1](../temporal-coverage/README.md)

## Model substitution

Freeze the last study’s 100 conversations, retrieval, question parser, 200 temporal questions and 16,000-character evidence limit. These data have been inspected repeatedly. The [resolver and reader](../../../scripts/ledger-first/leads_luna.py) reuse the same untrusted-data prompts. Route by task and ambiguity before loading any labels. All endpoints use the same top-three joint ranking and lock threshold. Accept one letter for an intact pair or U. Other outputs count as abstentions.

The strict condition uses the previous candidate file. The broad condition reproduces the earlier [unfiltered split diagnostic](../../../scripts/ledger-first/joint_diagnostic.py) on visible reports, including questions, negation and uncertainty. In both cases only unlocked candidate sets reach Luna. The strict arm requested 110 decisions and the broad arm 114. Exact requests share a private cache. Of 214 distinct calls all returned valid letters. The calendar arm reuses broad selections. The primary metric counts questions where the selected turns are in BEAM's two source groups in order. Three ambiguous and two missing mappings stay excluded. A turn match cannot establish that the right fact was selected within it.

[Hosted client](../../../scripts/beam-full/api.py) used GPT-6 Luna via Responses with default service, reasoning disabled, default sampling and storage disabled in the request. One example per request, up to four in flight. Maximum 32 output tokens per resolver and 1,100 per answer. The earlier Qwen resolver used a constrained grammar, four output tokens and zero temperature. The two providers and decoding settings differ. No attribution to parameter count alone. No live Qwen or paid judge.

The [private meter reconciliation](../../../scripts/ledger-first/leads_audit.py) checks model IDs, payload hashes, usage, selections and answers. The [usage record](usage.json) applies the existing conservative meter rates of USD 0.125 and 0.50 per million input and output tokens respectively and includes cache writes as input. The local limit was USD 0.25 for this run. The billed amount was not checked. Private responses, full reports and the SQLite meter stay outside Git.

## Evidence and arithmetic

[The gate](../../../scripts/ledger-first/leads_trial.py) looks up original text by turn and interval after selection. A broad segment can point the reader to evidence. Its date can enter arithmetic only if its offsets coincide with a segment produced by the old strict splitter and the date checks succeed. This is a conservative source test. A matching segment can still be misleading, and a true statement embedded in a longer question may fail it.

The calendar condition also recognizes explicit schedule ranges with an end date, a compatible finish or deadline request and lexical subject overlap. A missing start year is taken from the stated end only to check that the range runs forward. Two planned ends can supply a planned interval. A lone range end cannot combine with an observed day. Existing date-role parsing can still confuse planned and observed events outside this range grammar. Arithmetic uses civil days, no inclusive adjustment. Hints give seven-day weeks and the remainder. Reader hints can shorten an unrelated passage to keep the cap. Selected turns and earlier protected turns stay intact.

[Four new Lean theorems](../../../evidence/identity/Lead.lean) extend the [prior joint proof](../../../evidence/identity/Joint.lean). They exclude unconfirmed or mixed inputs given correct Boolean flags, and establish the exact, unique quotient and remainder. [Axiom inventory](lead-axioms.txt). The language parser, source meaning and model decisions remain assumptions. [Embedded Cypher](../../../evidence/epoch/joint_test.go) runs the earlier structural and day calculation query on already gated dates in a fresh in-memory database using [NornicDB d2c1d0f](https://github.com/orneryd/NornicDB/commit/d2c1d0fabacc225e675ef08205d50e20d62b0e0a). Python and Lean independently check the result and conversion to weeks. All 600 typed decisions agreed. These are repeated decisions on 200 questions.

## Reader comparisons

[Local grading](../../../scripts/ledger-first/leads_panel.py) uses the previous Gemma model, checksum and decoding settings. The saved Qwen control comes from the last study’s assisted arm. In this study’s CSVs, qwen is that control, assisted is Luna on exactly those same packets, strict is Luna on its own strict choices, broad is Luna on wider choices and calendar adds schedule arithmetic. All conditions use the same 22 questions in 11 conversations. The two rubric versions grade identical saved outputs. Only three references change. No official evaluation. Bootstrap intervals use 10,000 paired conversation draws with seed 20261217. This panel cannot establish equivalence or generalization.

## Reproduction

Use the [previous private environment](../temporal-joint/methods.md) with the same release replacement, Go 1.27.4 darwin/arm64, Lean 4.23.0 and service alias. Set prior to the joint run, quant to quantities, axes to the axes run, lab to a fresh private directory and n to a separate output directory. For offline replay supply the saved meter. The original live run added --live to select and answer with ALLOW_LUNA=yes under the shared meter. No hosted calls are made by the commands below. Run the local judge for the grade step.

```sh
set -eu
sh evidence/identity/check-observation.sh
sh evidence/identity/check-quantity.sh
sh evidence/identity/check-pairgate.sh
sh evidence/identity/check-joint.sh
sh evidence/identity/check-lead.sh
"$p" -m unittest test_leads test_joint test_resolution test_quantity test_observation test_span test_axes test_epoch test_temporal_trial
cp -R "$prior/grades" "$prior/guarded" "$prior/assisted" "$lab/"
mkdir -p "$lab/answers"
"$p" "$d/leads_luna.py" freeze "$f" "$prior" "$lab"
"$p" "$d/leads_luna.py" select "$lab"
"$p" "$d/leads_trial.py" prepare "$f" "$lab"
(cd evidence && HUG_JOINT="$lab" go test -race -count=1 -run '^TestJointReplay$' ./epoch)
"$p" "$d/leads_trial.py" render "$f" "$quant" "$axes" "$lab"
"$p" "$d/leads_luna.py" answer "$lab"
"$p" "$d/leads_panel.py" coverage "$lab" "$b" "$h" "$o"
"$p" "$d/leads_panel.py" grade "$lab" "$b" "$h" "$o"
"$p" "$d/leads_audit.py" pairs "$lab" "$prior" "$b" "$n"
"$p" "$d/leads_audit.py" grades "$lab" "$prior" "$b" "$o" "$n"
```

Ruff and 47 Python tests passed after building the earlier Axes proof dependency omitted on the first attempt. The private graph replay passed under race with the existing duplicate -lobjc linker warning. The index, model selections, typed inputs, Lean results and reader packets reproduced from saved responses and graph results. Full NornicDB release qualification was outside scope.
