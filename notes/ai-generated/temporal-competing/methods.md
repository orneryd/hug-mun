# AI-generated methods · Competing event identities

Codex · 18 December 2026 · Exploratory · Independent review pending

[Protocol](protocol.md) a2aa291 · [Prior failure and metering](../temporal-neighbor/methods.md) 0443a80 · [BEAM authors, data and hashes](../beam-full/methods.md) · [Local corrections](../temporal-coverage/README.md) · [Retrieval sources](../beam-m3/methods.md)

## Evidence selection

The unit is a previously inspected temporal question. Each of 100 conversations contributes two. The [replay](../../../scripts/ledger-first/competing.py) loaded saved BGE-M3, keyword and hybrid ranks plus [graph reads](../temporal-ingest/methods.md) from the completed import snapshot. It validated the prior link order, access promotions, all 200 [milestone packets](../temporal-milestones/methods.md) and all 200 previously recorded combined-pool packet hashes. The baseline deliberately precedes the later model hints and proposed arithmetic. No fresh NornicDB index, alternative model, training, on-access write or held-out data.

The baseline takes up to 24 hybrid hits plus graph targets from all three channels. The pool also includes the two single-channel lists directly. Both use the [existing priority function](../../../scripts/ledger-first/temporal_packets.py). Each arm uses a ceiling of 16,000 evidence characters. Packets can be shorter. Display in report order. Keep the same underlying reader instructions. Control flags such as direct and union refer to frozen prior diagnostics.

For each parsed question side, search the first 1,000 characters of every candidate report. Apply the [broad splitter](../../../scripts/ledger-first/joint_diagnostic.py) and [masked rank](../../../scripts/ledger-first/joint_refs.py). Candidate assertions need a numeric literal or supported date, two overlapping features and 60% of the highest qualifying score. Choose the first ranked pair from distinct turns sharing two terms with the requested event and differing literal sequences. Offset in [rivals](rivals.csv) refers to the stripped excerpt. Date formatting, equation fragments and other incidental numbers can also differ. A selected rival is a possible alternative. No coreference label establishes that it is a different real event.

If either quote is missing, pack its pair and other selected pairs first. Preserve other priorities and quote order. Check complete quote visibility before and after inserting the warning. The warning identifies proposed turn pairs and asks the reader to qualify ambiguous answers. It is inside untrusted evidence, so the reader can disregard it. All 129 affected questions received the warning. The question parser, ingestion and temporal links were otherwise unchanged.

## Scoring

The [audit](../../../scripts/ledger-first/competing_audit.py) runs after evidence freezes. Both source groups need a mapped report in the packet. Three ambiguous and two missing mappings remain excluded. A turn can be clipped. Top one and top three count whether the ordered joint proposals included a report from each mapped source group in order. Dates measure the visibility of all parsed reference dates for 59 questions. These metrics cannot certify event identity.

[Paired search changes](search.csv) and [reader changes](reader.csv) use 10,000 conversation bootstrap draws, seed 20261218. Each comparison uses the preceding arm. The preserved row counts both proposed alternatives per endpoint, with wins and losses at question level and intervals in additional preserved endpoints per 100 questions. [Comparisons to baseline](comparisons.csv) use the earlier seed 20261217. These are descriptive intervals over correlated, inspected data.

[Reader and judge](../../../scripts/ledger-first/competing_panel.py) use the same 22 questions and 11 conversations as the preceding temporal panel. The [inspected case](example.csv) is scored separately. Luna used the [saved settings](../../../scripts/ledger-first/leads_luna.py), 1,100 maximum output tokens, with the original reader prompt. Exact inputs share a hash across arms. Local Gemma used the [pinned judge and template](../temporal-ingest/methods.md) on identical answers under both rubric versions. The [meter](usage.json) is a client estimate. No paid judge. [Hashes](hashes.csv) refer to private files. No raw conversations or model responses redistributed.

## Post hoc abstention

[Competing counts](../../../scripts/ledger-first/competing_guard.py) separately checks visible reserved assertions for different positive counts of the same short noun phrase and different deadlines. Explicit numbers, selected ordering words and some number words in the question suppress the check. Compare month and day directly. Missing years alone cannot establish a difference. Only one actual pair reached the final condition across 200 records. Compare the decision offline to prior self-arm intervals. This crosses two evidence configurations and supplies no new graded answers.

[Five Lean theorems](../../../evidence/identity/Competing.lean) cover distinct counts and turns, agreement on units, unspecified years, blocking, preservation and inability to invent arithmetic. [Axiom check](competing-axioms.txt). Replay checks the typed predicate and the prior interval on all 200 decisions plus [designed controls](../../../scripts/ledger-first/competing_controls.py). Scope, noun extraction, date parsing, event meaning and correctness of the prior arithmetic are assumptions. The proof cannot establish them.

## Replay

Use the [previous environment](../temporal-neighbor/methods.md) and private artifact roots. Set prior to temporal-neighbor-v1, prevnotes to its tracked note directory, milestone to temporal-milestones-v1/milestones and lab to a separate directory. Use saved Luna meter responses or obtain authorization for live calls. The live reader requires ALLOW_LUNA=yes and --live. The grade command requires the pinned local server.

```sh
sh evidence/identity/check-competing.sh
cp -R "$prior/answers" "$prior/grades" "$lab/"
"$p" "$d/competing.py" "$f" "$milestone" "$h" "$lab"
for task in answer coverage grade
do
  "$p" "$d/competing_panel.py" "$task" "$lab" "$b" "$h" "$o"
done
"$p" "$d/competing_audit.py" matches "$lab" "$b" "$n"
"$p" "$d/competing_audit.py" scores "$lab" "$prior" "$b" "$o" "$n"
"$p" "$d/competing_guard.py" "$f" "$lab" "$prevnotes" "$n"
"$p" "$d/competing_controls.py" "$n"
```

The [22-question panel](grades.csv) used 56 distinct answers, 54 new, and 63 distinct judgments, 61 new. The extra example added three new answers and judgments. A prior test failed when the first word of a noun phrase conflated design posters and design sketches. Matching up to three words fixed the test and left the 200 diagnostic decisions identical. The first dependency run lacked Lean. After restoring the verified Lean 4.23.0 toolchain and renaming a reserved theorem identifier, the proof checks, Ruff, 59 Python tests and offline packet replay passed. No Go source changes or new database release checks.
