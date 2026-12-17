# Count independently recorded sources

Run `go test -tags noui,nolocalllm -v ./attested`. The test builds an embedded graph with one relationship for each provenance assertion. The producer is trusted to identify the original observation independently of the feed label. A forwarded copy should refer to the original source.

```cypher
CREATE (:Report {claimId:'alarm', reportId:'ticket'})
 -[:OBSERVED_BY {recorded:2}]->
 (:Source {claimId:'alarm', originId:'sensor'})
```

Call history.At for the relevant claim and time, map its active versions to support.Report, then call `attested.Resolve(ctx, db, "alarm", 2, reports)`. Resolve reads both endpoints for this claim, ignores later assertions and replaces untrusted origin labels in a copy. Repeated links to one origin count once. Missing or conflicting registrations yield an unknown origin. Use support.Summarize to apply a threshold and impact.Evaluate to evaluate dependent recommendations. See TestProvenanceAndDependencies for the complete example.

This is an application contract for immutable report IDs with a single trusted writer and no concurrent mutation between reads. Reassigning a source requires a new observation and explicit supersession. A faulty registry can still turn a copy into a false independent vote. TestWrongRegistrationCanProduceFalseApproval demonstrates the limitation. An independently recorded link is additional information, never inferred from sessions, text similarity or frequency.
