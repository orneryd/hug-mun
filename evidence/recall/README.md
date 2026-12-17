# Compare retrieval in an embedded database

Use a disposable working directory. This research command reads JSON on standard input, writes rankings.json and recall.cpu in the current directory, and deletes its temporary databases. Use synthetic data or a locally authorized corpus. Its offline validation errors stop the run. It assumes synchronous writes to a temporary plaintext store.

From the evidence module directory run the following in a shell.

```sh
out=$(mktemp -d)
go build -tags noui,nolocalllm -o "$out/recall" ./recall
(cd "$out" && ./recall <<'INPUT'
{"items":[
 {"id":"u","scope":"ThreadA","text":"My bicycles","stem":"my bicycl"},
 {"id":"a","scope":"ThreadA","text":"A reply","stem":"a repli","parent":"u"},
 {"id":"b","scope":"ThreadB","text":"More bicycles","stem":"more bicycl"}],
 "queries":[{"scope":"ThreadA","kw":"bicycles","stem":"bicycl"}]}
INPUT
cat rankings.json)
```

The keyword result contains u. Following HAS_REPLY also returns a. Neither path may return b. Each returned ID consumes one slot, including replies. The graph accepts at most one direct reply per message in these paired conversations. Supply globally unique IDs and use a dedicated scope label per conversation. Label filtering here implements an experimental retrieval scope. It does not provide authorization.

Supply the same nonzero vector dimension in the optional vec array for every item and query to enable cosine and reciprocal rank fusion. Stem is a separate caller-supplied representation of the same text and must use the same analyzer as the query. The offline pilot used Porter normalization. Raw and normalized corpora are indexed separately with existing NornicDB APIs. No answer key or source references are needed for ranking.

Run `go test -tags noui,nolocalllm -count=1 ./...` for scoped retrieval, source links, timelines, history and fading checks. Keep issuer identity, text visibility and evidence eligibility separate. The linked examples share no new global policy.

## Paired section searches

For the section experiment, add a unique section label per section across the corpus to the optional `section` field on each item. Keep `scope` as the conversation label. Direct replies must share both labels with their parents. A query without a section searches the whole scope. For a local query supply both the scope and the requested section. All results are checked against the input.

A positive query `depth` requests only the original vector and normalized keyword and hybrid channels at that depth when vectors are supplied. Timings go to standard error as `search_ns` with zero-based query index, channel key and elapsed nanoseconds. The study uses a global depth of 40 and ten local queries of depth 4. Omit depth to retain the original channel comparison.
