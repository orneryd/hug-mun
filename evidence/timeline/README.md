# Retrieve passages for two events

The caller identifies a paired question, searches the whole question and both endpoints, and marks passages with explicit dates. Rank alternates an ordinary keyword list with a second ordering of the question's candidates. For interval questions it also includes a shortlist that starts with up to two dated candidates from each endpoint. It protects the earliest dated mention in the combined shortlist. Position is the conversation order, independent of the dates mentioned in the text.

Run `go test -tags noui,nolocalllm -v ./timeline`. The example below passes two candidate lists for a question about the gap between approval and delivery.

```go
approval := timeline.Passage{ID: "mail", Position: 3, Dated: true}
delivery := timeline.Passage{ID: "ticket", Position: 12, Dated: true}
a, b := []timeline.Passage{approval}, []timeline.Passage{delivery}
hits := timeline.Rank(b, a, a, b, 10) // mail, ticket
```

The policy is experimental. A mention can describe a future plan, an unrelated event or an obsolete deadline. The application must determine which events are relevant and whether dates are supported. Only then should it ask Cypher for elapsed time with `RETURN duration.inDays(date($start), date($end)).days`. The implementation does not change native search ranking.

### Context budget experiment

Rank ten passages, then pass that result to Expand with the same conversation's vector candidates. Charge each unique passage its text length plus two characters. Stop at 40 turns or 20,000 characters. For a deployed reader use its actual token costs. Apply permissions and visibility before either search, and keep the same immutable source IDs.

This is an application policy. On the exploratory BEAM 500K slice the ten-turn seed covered every cited group on 59/70 temporal questions. Adding vector hits covered 68/70 (65/70 required every cited ID). At the same maximum of 40 turns, hybrid alone covered 67/70. The expanded policy covered only 2/70 event-order questions. Those are retrieval counts. They do not measure answer quality or establish a default for the database.
