# AI-generated replay instructions · Codex · 22 December 2026 · review pending

This research host uses real authenticated HTTP, two Go plugins and a metered Luna client. Start in [heimdall-dials](../../../evidence/heimdall-dials). Follow the [native build instructions](../../../evidence/heimdall-dials/README.md#build) to prepare the experimental module and model paths. Use the [same checksummed inputs](../native-dials/README.md#inputs-and-replay) as the previous study. SÁGA loads with the host but does not generate any response in this run. Provide a private, empty `root` and absolute paths `mod`, `router`, `beam`, `police`, `DIAL_SCOPE` and `DIAL_BGE_URL`. Use only the designated public test data. Keep server logs, unapproved outputs and source excerpts private. Each call to the trial function starts an isolated loopback server and rebuilds the search index. Questions within a process can share warmed caches.

These commands spend API credits. The first two live runs share one conservative dollar reservation. The later medium run has a separate one-dollar reservation. An error stops the run. Do not delete a reservation or rerun paid requests as a shortcut for auditing.

```bash
set -euo pipefail
umask 077
src=$PWD
export DIAL_REASONING=none DIAL_VIEWS=1 DIAL_CLAUSES=1 DIAL_DIRECT=1 DIAL_ARMS=recheck-both
export NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED=true
export DIAL_LUNA_RESERVATION="$root/http.cost"
(set -C; echo 0 >"$DIAL_LUNA_RESERVATION")
for mode in 0 1; do
  export DIAL_REVISED=$mode
  out="$root/$mode"
  export DIAL_RECHECK_LOG="$out/drafts"
  mkdir -p "$out/run" "$DIAL_RECHECK_LOG"
  cd "$src"
  bash http-build.sh "$out" "$mod" "$router"
  cd "$out/run"
  trial() { "$out/http" "$out" "$@" >"$out/$2.log" 2>&1; }
  trial "$beam" beam
  trial "$police" police
  trial "$police" later later31
  for tick in $(tail -n+2 "$police" | cut -d, -f2 | sort -un); do
    trial "$police" "arrival-$tick" arrival "$tick"
  done
  cd "$src"
  GOWORK=off DIAL_RECHECK_AUDIT="$out" go test -tags noui,nolocalllm -modfile="$mod" \
    -mod=readonly -count=1 -run '^TestCapturedRechecks$' .
done

# Reasoning run. Explicit none above preserves the original baselines.
export DIAL_REVISED=1 DIAL_REASONING=medium DIAL_PRIOR="$root/1"
out="$root/medium"
export DIAL_RECHECK_LOG="$out/drafts" DIAL_LUNA_RESERVATION="$out/http.cost"
mkdir -p "$out/run" "$DIAL_RECHECK_LOG"
(set -C; echo 0 >"$DIAL_LUNA_RESERVATION")
bash http-build.sh "$out" "$mod" "$router"
cd "$out/run"
trial() { DIAL_MATCHED="$DIAL_PRIOR/$2" "$out/http" "$out" "$@" >"$out/$2.log" 2>&1; }
trial "$beam" beam
trial "$police" police
trial "$police" later later31
for tick in $(tail -n+2 "$police" | cut -d, -f2 | sort -un); do
  trial "$police" "arrival-$tick" arrival "$tick"
done
cd "$src"
GOWORK=off DIAL_RECHECK_AUDIT="$out" go test -tags noui,nolocalllm -modfile="$mod" \
  -mod=readonly -count=1 -run '^TestCapturedRechecks
```

For free offline verification, use the final Go test command alone with the correct output directory, `DIAL_CLAUSES=1` and the matching `DIAL_REVISED` and `DIAL_REASONING` settings, and `DIAL_PRIOR` for medium. It recomputes the decision from each saved attempt and checks the unwrapped HTTP body. It independently compares the cited quotation to delivered and reread source bytes. The first binary predated the revised policy selector. The two baselines used explicit none in the wire request. The medium binary used an explicit environment selection. Subsequent builds also default to medium for this verification prompt. The earlier arms and the archived scripts retain their defaults. The final code retains its rules as mode 0. Mode 0 audit also applies mode 1 to its frozen last drafts without rerunning the model or changing retrieval.

[Source for the experiment](../../../evidence/heimdall-dials/recheck.go) · [Prompt, citation checks and follow-up triggers](../../../evidence/heimdall-dials/verify.go) · [Calendar diagnostic](../../../evidence/heimdall-dials/interval.go) · [Audit](../../../evidence/heimdall-dials/recheck_audit_test.go) · [Formal model](../../../evidence/heimdall-dials/Recheck.lean)
 .
lean Recheck.lean
```

For free offline verification, use the final Go test command alone with the correct output directory, `DIAL_CLAUSES=1` and the matching `DIAL_REVISED`. It recomputes the decision from each saved attempt and checks the unwrapped HTTP body. It independently compares the cited quotation to delivered and reread source bytes. The first binary predated the revised policy selector. The final code retains its rules as mode 0. Mode 0 audit also applies mode 1 to its frozen last drafts without rerunning the model or changing retrieval.

[Source for the experiment](../../../evidence/heimdall-dials/recheck.go) · [Prompt, citation checks and follow-up triggers](../../../evidence/heimdall-dials/verify.go) · [Calendar diagnostic](../../../evidence/heimdall-dials/interval.go) · [Audit](../../../evidence/heimdall-dials/recheck_audit_test.go) · [Formal model](../../../evidence/heimdall-dials/Recheck.lean)
