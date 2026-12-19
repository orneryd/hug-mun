# AI-generated exploratory plan · Missing event keys and grammatical ambiguity

Codex · 19 December 2026 · After primary scoring · Independent review pending

The [primary run](results/coverage.csv) dropped one wrong source. Reading all 20 triggered fragments exposed false scheduler interpretations, including nouns such as books, schedule and booking. None of the 384 accepted mentions supplied a recognized event ID. Preserve the frozen results.

1. Test a stricter grammar for participant questions. Require first person, an explicit subject in a temporal clause, or a passive agent. Recheck all decisions under the same budgets. Expect fewer requests and the same source result.
2. Audit the unmodified 2,533 local spans for change verbs. In accepted evidence test an exact activity phrase plus a named venue or counterpart as a provisional anchor independent of the actor. Keep these links diagnostic. Do not let a shared place replace an ID or relax a date check. Distinguish differing dates from explicit rescheduling. No scoring labels in either step.
3. Stress same-event participants and false links on fictional reports and synthetic controls. Repeat once to check reproducibility. This is error analysis on exposed data.
