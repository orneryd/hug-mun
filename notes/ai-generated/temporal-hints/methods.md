# AI-generated methods · Optional event annotations

Codex · 18 December 2026 · Previously inspected BEAM temporal questions · Independent review pending

[Protocol](protocol.md) 507c8e4 before inference. The [previous experiment](../temporal-attachments/methods.md) at 1871bcb supplies masked passages, visible lists, prior predictions, controls, [comparison key](../temporal-attachments/spot-key.csv), [BEAM sources and rights](../beam-full/methods.md) and [local corrections](../temporal-coverage/README.md). The ten-case calendar comparison and example review are exploratory, after the primary panel.

## Ingestion

[Strict schemas and prompts](../../../scripts/ledger-first/hint_luna.py) · [Meter](../../../scripts/beam-full/api.py) · [Filtered predictions](predictions/) · [Usage](usage.json)

Rebuilt the same 2,547 marked-day contexts and 26 control mentions from the earlier private snapshots. Processed the union of the ranked turns through the previous query-blind annotation interface. This workload depends on the earlier retrieval lists. No questions, labels or reference answers were shown during annotation. The context contains up to 64 word or punctuation tokens on either side. The parser supplies calendar values. TARGET and OTHER mask recognized days.

GPT-6 Luna, Responses API, default tier, storage disabled, reasoning none, no seed or temperature override. Used one strict JSON object per distinct marked input, 20 concurrent requests. Each actor and action is zero or a position containing a letter. Up to three details may point to alphanumeric tokens. Reserved markers are ineligible. Unknowns use zero. Local validation rejects extra keys, wrong types and illegal values. Duplicate positions keep action first, actor next, then details. A valid position proves neither the role nor the identity. The earlier prompt allowed more details and used different instructions. Control differences cannot isolate the schema alone.

Annotation allowed 96 output tokens and joint selection 40. All 2,564 distinct annotation requests and 472 selection requests produced valid responses. Identical payloads were reused. The meter estimated USD 0.353394125 at the repository rates, under the USD 2 ceiling. No paid judge. Replaying filtered pointers cannot reproduce service weights or verify billing.

## Keeping the evidence intact

[Panel](../../../scripts/ledger-first/hint_panel.py) · [Parameterized Cypher](../../../scripts/ledger-first/attach_select.py) · [Budgets](budget.csv)

An isolated embedded NornicDB at [a9ac4314e082](../../../evidence/go.mod) indexed mentions by scope and turn. Checked query results against Python, plus every candidate ID and order against the archived window lists. Preserved up to 24 turns per side and each masked passage of up to 14 tokens around the marked day. Suggestions can point to the wider annotation context within the same visible report. The optional arms therefore test both the added fields and information they preserve from that report.

Used identical selection instructions, joint fragments, numbering and bounded indexes in the three fresh arms. Plain supplies only the passage. Prior includes earlier usable O, P or D readings in 995 candidate appearances. Constrained adds the new status to all 2,628 appearances, including uncertain and negative readings, plus available fields. The original passage remains primary. All arms retain a 16,000 Unicode character limit. Maximum serialized selection inputs were 6,838, 8,010 and 8,939 characters respectively. The fallback removes all hints if an augmented request exceeds the cap. No natural overflow occurred. Rejected selections leave hybrid order intact.

## Verification

[Eleven new Lean theorems](../../../evidence/identity/OptionalHints.lean) show preservation of passage identity, ordering, count and indexing for every hint, abstention, and the budget rule given accurate measured sizes and a fitting base. [Axiom audit](optional-hints.txt) passed. Checked all 483 actual rendered lists against executable Lean. Reused [nine date guard theorems](../../../evidence/identity/DateAttachment.lean) on 1,200 panel decisions. All final choices are leads. The guard cannot promote a suggested status to fact. These checks assume accurate tokenization, scope, date values, measurements and visible inputs. They do not prove extraction accuracy.

[Guard and freeze](../../../scripts/ledger-first/hint_guard.py) precede [scoring](../../../scripts/ledger-first/hint_score.py). Of 200 temporal questions from 100 conversations, five lacked unique reference mappings. Unsplit mapped sides remain misses. For the 195 mapped questions, compare the first source with the cited turn set for each endpoint. Both-first permits two separate mentions in the same turn. Identical mention choices collide and abstain. Date agreement requires a single parsed day in the corresponding reference time point, the same day and month and no contradictory explicit years. Resample conversations 10,000 times, seed 20261218, for paired percentile intervals against fresh plain passages. These are exploratory results on an exposed panel with one model pass.

Checked all 200 chronological packet and reader hashes against [prior credits](../temporal-compounds/revised/credit.csv), including 199 cached Luna answers, one direct calculation and local Gemma grading. The [overlay verifier](../../../scripts/beam-full/test_temporal_overlay.py) rebuilt corrected-v1, checking three changed records and 1,997 unchanged probes. The [additional arithmetic check](../../../scripts/ledger-first/hint_duration.py) compares the absolute difference of two explicit full Gregorian dates with a first rubric item stating an exact digit count of days or weeks, including weeks plus days. No year inference. [Per-question results](duration-positions.csv) allow intersection on nonblank values across arms. This measures numeric agreement only, without validating the requested operation or replacing answer grades.

## Reproduction

Use the [previous environment](../temporal-frames/methods.md) and private scratch dependencies, including temporal-attachments-v1. The [offline runner](../../../scripts/ledger-first/replay-hints.sh) reuses the model outputs, builds a fresh index, runs the [tests](../../../scripts/ledger-first/test_hints.py) and compares the [manifest](manifest.csv), results and theorem inventory. All 11 focused tests passed. The linker reported a duplicate Objective-C library.

```bash
bash scripts/ledger-first/replay-hints.sh "$(mktemp -d)/study"
```
