# AI-generated diagnostic · Output format

Codex · 17 December 2026 · Post hoc · Independent review pending

The frozen eight-pair letter prompt performed poorly on [synthetic pairs](fixtures.csv). After seeing those votes, check whether output encoding or batch alignment could explain errors. Keep the BEAM comparisons closed. Reuse the same Qwen server and sampling parameters for these 24 synthetic items only. First use one pair per call with the same letters, then use one pair per call with fully spelled choices. Compare raw exact matches without the gate. The second change also alters prompt wording. Do not choose a new classifier or rerun BEAM from these controls.
