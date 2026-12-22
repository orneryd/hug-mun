# Bifrost reader comparison

[Results, input hashes and limitations](../../notes/ai-generated/native-dials/README.md) · [Recorded traces](https://hug-mun-architecture.corkyfern6.chatgpt.site/#examples)

This Go experiment loads the dials and SÁGA plugins inside NornicDB. Use a fresh private working directory, an isolated host and public test data only. Each run opens a loopback listener with temporary authenticated users. The host writes responses to local logs. Failed imports require discarding that database. The request validator allows 262,144 tokens for the corpus import. This is independent of the question budget and the SÁGA router.

## Build

Start in this directory. Provide absolute paths to a fresh private output directory, the NornicDB research checkout matching the recorded tree, the published SÁGA ternary router and the separate local scoped weights. The Go module replacement is local. Both plugins and the host must use the same Go version, module and tags.

```bash
set -euo pipefail
umask 077
src=$PWD
mkdir -p "$out/run"
cp ../go.mod "$out/local.mod"
cp ../go.sum "$out/local.sum"
grep '^github.com/orneryd/nornic-badger/v4 v4.0.0-20261220144525-8256a152f1a5' "$db/go.sum" >> "$out/local.sum"
GOWORK=off go mod edit -modfile="$out/local.mod" -replace "github.com/orneryd/nornicdb=$db" \
  -replace github.com/dgraph-io/badger/v4=github.com/orneryd/nornic-badger/v4@v4.0.0-20261220144525-8256a152f1a5
bash http-build.sh "$out" "$out/local.mod" "$router"
export NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED=true
export DIAL_BGE_URL="$embedding_endpoint" DIAL_SCOPE="$scoped_weights"
export DIAL_ARMS=saga
reports="$src/../../notes/ai-generated/temporal-agreement/reports.csv"
cd "$out/run"
"$out/http" "$out" "$reports" local-only
```

The embedding endpoint must serve bge-m3 with indexed 1,024-dimensional vectors. Use `DIAL_ARMS=search` for retrieval only. In [bifrost.go.txt](bifrost.go.txt), `input` reads the [previous export](../../notes/ai-generated/saga-answers/methods.md#reproduction) as JSON with `rows` of [ID, role, recording date, original text] and `cases` containing `question`. For police it reads the original CSV. The caller supplies neither search results nor an answer.

## Optional paired run

This block sends selected content to an external API. Only run it with permission for that dataset and budget. Supply the key through the environment. Provide an absolute path to the conversation export as `beam`. The reservation file must be new and remain shared across the entire experiment. The runner refuses an unmatched initial result before calling Luna.

```bash
export DIAL_ARMS=saga,luna DIAL_LUNA_RESERVATION="$out/reserved"
(set -C; echo 0 > "$DIAL_LUNA_RESERVATION")
"$out/http" "$out" "$beam" pairedbeam
DIAL_ARMS=search DIAL_OMIT_CHAIN=1 "$out/http" "$out" "$beam" nochain
for t in $(tail -n+2 "$reports" | cut -d, -f2 | sort -un); do
  "$out/http" "$out" "$reports" "arrival-$t" arrival "$t"
done
"$out/http" "$out" "$reports" pairedpolice
"$out/http" "$out" "$reports" pairedpolice later31
for state in calibrated quarantined; do
  DIAL_STATUS_CONTROL=$state "$out/http" "$out" "$reports" "$state"
  DIAL_STATUS_CONTROL=$state DIAL_RELATIONS=1 "$out/http" "$out" "$reports" "$state-history"
done
export DIAL_DIRECT=1
DIAL_CASE=final-05 "$out/http" "$out" "$reports" pinned
DIAL_CASE=later31-05 "$out/http" "$out" "$reports" pinned later31
DIAL_ARMS=search "$out/http" "$out" "$reports" keys
DIAL_ARMS=search "$out/http" "$out" "$reports" keys later31
cd "$out"
cp "$src/audit.go.txt" audit.go
go run audit.go > audit.json
```

Review the output privately. [publish.go.txt](publish.go.txt) extracts the selected source writes and HTTP bodies for manual review. It does not upload files. The site reads those recordings. The animation only visualizes the measured intersections. Do not infer a certified timeline from a search hit.
