# Replay the live comparison

AI-generated · Codex · 2026-12-22 · research harness only · review pending

Use the [native setup](../../../evidence/heimdall-dials/README.md#build) on a fresh, private output directory per run. Use published test inputs only. The server logs full requests and opens an isolated, empty database per process. Supply the checked-out NornicDB research tree, BGE-M3 endpoint, SÁGA artifacts and authorized Luna access separately. The default test module and experimental server use different NornicDB revisions. Use the local replacement for live checks.

The following commands make paid calls. Start in `evidence/heimdall-dials`. Supply absolute local paths. Set `root` to a fresh private directory, `beam` to the raw conversation export, `police` to the fictional CSV, `mod` to the local replacement file and `router` to the verified router. Prepare `DIAL_SCOPE` and `DIAL_BGE_URL` as in the native setup. Keep a single shared reservation even on failure.

```bash
set -euo pipefail
umask 077
src=$PWD
export DIAL_VIEWS=1 DIAL_DIRECT=1 NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED=true
export DIAL_LUNA_RESERVATION="$root/http.cost"
(set -C; echo 0 >"$DIAL_LUNA_RESERVATION")
export DIAL_ARMS=saga-raw,saga-fields,saga-both,luna-raw,luna-fields,luna-both
for mode in 0 1; do
  export DIAL_CLAUSES=$mode
  out="$root/$mode"
  mkdir -p "$out/run"
  bash "$src/http-build.sh" "$out" "$mod" "$router"
  cd "$out/run"
  trial() { "$out/http" "$out" "$@" >"$out/$2.log" 2>&1; }
  trial "$beam" beam
  trial "$police" police
  trial "$police" later later31
  for tick in $(tail -n+2 "$police" | cut -d, -f2 | sort -un); do
    trial "$police" "arrival-$tick" arrival "$tick"
  done
  if [[ $mode == 0 ]]; then
    DIAL_READ_PROBE=1 DIAL_ARMS=saga-both,luna-both DIAL_CASE=final-01 trial "$police" follow
  else
    DIAL_ASSERTION_PROBE=1 DIAL_ARMS=saga-raw,saga-fields,saga-both trial "$police" assertions
    DIAL_READ_PROBE=topic DIAL_ARMS=saga-both,luna-both DIAL_CASE=final-03 trial "$beam" follow
  fi
  cd "$src"
  GOWORK=off DIAL_AUDIT="$out" DIAL_RESULT="$out/counts.json" go test -tags noui,nolocalllm \
    -modfile="$mod" -mod=readonly -count=1 -run '^TestCapturedViews$' .
  export DIAL_PRIOR="$root/0/counts.json"
done
lean BoundViews.lean
```

Mode 0 uses only lexical mentions. Mode 1 adds clause extraction. The first live binary preceded the clause extension, the extra probe flags and the stricter duplicate-address check. Original inputs have disjoint message and reply addresses. Rebuilding with the final code does not promise identical ranks or text. Provider randomness was uncontrolled.

The [audit](../../../evidence/heimdall-dials/views_audit_test.go) checks the saved HTTP content, row identity, field projection, direct keys, intersections and local report citations. It counts lowercase source tokens in Luna's final text. A citation matching a delivered key says nothing about entailment. Follow-up controls are separate. The final raw rows are logged by the research host in every arm. Only the selected presentation is serialized to Luna or exposed to the typed binding function. This is an experiment in information presentation, never a redaction mechanism.
