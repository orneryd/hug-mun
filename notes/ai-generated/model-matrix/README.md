# AI-generated study · Where does model choice matter?

Codex · 17 December 2026 · Synthetic development set · Independent review pending

**Use a model to read the report. Let the database decide which state was true at a given date.** With Luna recording events, every reader got 60/60 when given the state on the requested dates. Direct lookup alone also got 60. All 60 questions use supplied dates and known objects. This does not establish accuracy on BEAM, open-ended questions or unseen conversations.

## Same facts, different readers

Luna stored the facts in every row. Each cell counts correct answers out of 60.

| Reader | Report order | Event order | Visible revisions | State on date |
|---|---:|---:|---:|---:|
| Qwen 3.5 9B | 27 | 37 | 37 | 60 |
| Qwen4 35B A3B | 26 | 42 | 49 | 60 |
| Gemma 4 26B A4B | 30 | 33 | 49 | 60 |
| GPT-6 Luna | 59 | 54 | 60 | 60 |
| GPT-6.3 Astra | 60 | 60 | 60 | 60 |

## Same questions, different ingestion

| Classifier | Reports exactly right / 80 | Direct lookup / 60 | Astra reading report order / 60 |
|---|---:|---:|---:|
| Qwen 3.5 9B | 46 | 34 | 34 |
| Qwen4 35B A3B | 77 | 59 | 59 |
| Gemma 4 26B A4B | 77 | 59 | 59 |
| GPT-6 Luna | 79 | 60 | 60 |
| GPT-6.3 Astra | 80 | 60 | 60 |

Qwen 9B omitted correction flags and frequently dropped a second object. Luna missed “Lamp repairs are in progress.” That claim was never the selected answer at the tested dates. A perfect answer score can hide incomplete ingestion.

## Did the smaller model benefit more?

Over all classifiers the state-on-date view raised Qwen 9B from 118 to 271 correct out of 300, a gain of 51 percentage points. Qwen 35B gained 49 points and Gemma gained 47. Luna gained 1.33 points and Astra gained zero. The paired 9B versus 35B difference was 2 points, with a descriptive 95% interval from −5.67 to +8.67. There is no clear size trend between the two Qwens. Astra already matched all 272/300 directly recoverable answers on the unsorted log, leaving little room for improvement.

Moving from Qwen 9B to Astra on the first three views gained 39.67 points at answer time and 26.44 points at ingestion. The difference was 13.22 points with an interval from −3.33 to +29.44. On the separate state-on-date view the same reader swap gained only 0.33 points and the classifier swap gained 43.67. The stage that matters depends on how much work the query does.

Readers matched the selected state 1,499/1,500 times. They matched the reference 1,359/1,500 times. The one transcription miss was Qwen 9B reading its own facts on history h4, bike day 3 known by 5. It said unknown where the store said working. The other 140 errors reflected the stored state. The observations share ten histories and duplicate inputs, so they are not 1,500 independent tests.

## What to build next

Keep the existing temporal constraints and return the selected record with its source. Use a model for phrasing when useful. Test explicit per-claim correction targets and abstention before adding a new edge type. The results do not isolate constraint enforcement or establish a need for edge-to-edge storage.

A [post-hoc rule](sensitivity5.json) that extended a correction marker to a second item recovered all three dropped markers for Gemma and Qwen 35B. It also made three false promotions among six deliberately difficult [negative cases](challenge.json). Do not apply it automatically. A correction to the bike can be followed by a confirmation about the lamp.

Next use untouched conversations with independent annotations, unresolved dates, unrelated items and real unknowns. Compare the same model family at matched quantization and decoding. Separate the task of extracting dates and entities from choosing the right recorded version. Keep answer keys out of the extraction and query process.

## Evidence

The [methods and bibliography](methods.md) describe the [initial protocol](initial.md), [keyed revision](protocol.md) and [Radeon extension](addendum.md). The compact pilot had 64 malformed groups out of 360. The keyed matrix had zero out of 1,000. The final 100 cells used 75 unique reader requests and five classifications. Astra ran once per distinct input after all 64 controls passed. Estimated [token cost](costs.json) including pilots was USD 0.5414, of which Astra accounted for USD 0.5304.

[All cells](matrix.csv) · [Paired estimates](effects.json) · [Synthetic reports](fixtures.txt) · [Labels](labels.txt) · [Classifications](records.json) · [Answers](answers.json)

Run `python3 scripts/model-matrix/score.py` from the repository root for offline scoring. Answer keys in the captures use reader, classifier and view in that order. Each history contains bike then lamp for day 7 known by 9, day 3 known by 5 and day 3 known by 9. The local kit also holds the failed pilots, original API usage, frozen request hashes, driver, generated Cypher, replay checks and interactive report.
