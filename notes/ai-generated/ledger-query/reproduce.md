# AI-generated reproduction · Two pinned ledger builds

Codex · 17 December 2026 · Local study · Independent review pending

Use private, empty scratch with mode 0700. Run from Hug-Mun. Supply a local NornicDB Git clone (N), the [original baseline directory](../beam-full/methods.md) (B), the [prior hybrid directory](../beam-m3/methods.md) (H), and absolute Python paths. P is Python 3.12.16 with the baseline dependencies, PyArrow 26.0.1, HTTPX 0.29.0 and NumPy 2.5.5. E is Python 3.12.16 with spaCy 3.8.21 and [en_core_web_sm 3.8.0](https://github.com/explosion/spacy-models/releases/tag/en_core_web_sm-3.8.0). Use Go 1.27.4. No optimized Python mode. Assertions enforce data checks. No historical directories should be overwritten.

```bash
set -euo pipefail
umask 077
D=$PWD/scripts/ledger-first
A=$PWD/evidence/ledgerprobe/main.go
G=$(mktemp -d)
F=$G/release
T=$G/report/original
S=$G/report/release
mkdir -p "$G"/{inputs,questions,parsed,runs} "$F/runs" "$T" "$S/strict"
ln -s "$PWD/notes/ai-generated/beam-m3" "$G/report/beam-m3"
ln -s "$G/inputs" "$G/parsed" "$G/questions" "$F/"
export GOMAXPROCS=2 GOWORK=off
build_probe() {
  mkdir "$1/source"
  git -C "$N" archive "$2" go.mod go.sum pkg internal apoc plugins third_party |
    tar -xf - -C "$1/source"
  (cd "$1/source" && go build -mod=readonly -tags noui,nolocalllm -o "$1/probe" "$A")
}
build_probe "$G" 107565b9c99006d86f0f89094585d97872577d6a
build_probe "$F" e50767a95f96db85a4536309974d0d62d243c6d6
"$P" "$D/isolate.py" inputs "$B/sources" "$G/inputs"
"$E" "$D/observations.py" "$G/inputs" "$G/parsed"
"$P" "$D/isolate.py" questions "$B" "$G/questions"
replay_baseline() {
  "$P" "$D/structured.py" "$1" "$2/structured.json"
  "$P" "$D/ties.py" "$1" "$2/ties.json"
  "$E" "$D/run_store.py" "$1" "$1/questions"
  "$P" "$D/measure.py" coverage "$1" "$B" "$H" "$2"
}
replay_baseline "$G" "$T"
"$E" "$D/windows.py" "$G"
"$P" "$D/repeatability.py" "$G" "$T"
"$P" "$D/loss.py" "$G" "$B" "$T"
replay_baseline "$F" "$S"
"$P" "$D/baseline.py" "$G" "$B" "$H" "$T" "$S"
```

Use the pinned [dictionary](methods.md) in F/wordnet.zip. Preserve its license. The variant driver checks the archive digest. Always use a separate output directory for each mode. The trial reuses existing completed stores.

```bash
R=$F/strict
mkdir "$R"
ln -s "$F"/{probe,inputs,parsed,questions,wordnet.zip,runs} "$R/"
"$E" "$D/diagnostics.py" "$F" "$S/path.json"
trial() {
  "$E" "$D/query_trial.py" "$1" "${@:3}"
  "$E" "$D/verify_queries.py" "$1" "${@:3}"
  "$P" "$D/query_audit.py" "$1" "$B" "$2"
  "$P" "$D/summary_ledger.py" "$2"
}
trial "$F" "$S"
trial "$R" "$S/strict" --restricted
"$P" "$D/test_ledger_first.py"
```

## Optional local mock only

Use the [specified llama.cpp builds and weight files](../ledger-first/methods.md). Bind loopback only. Configure LEDGER_READER_PORT, LEDGER_READER_KEY_FILE and LEDGER_JUDGE_PORT locally. The judge expects the verified model under the filename gemma-ledger.gguf. No hosted fallback. The second pass checks cache identity against the same servers. Store private responses outside source control.

```bash
mock_local() {
  "$P" "$D/reader.py" reader "$1" "$B" "$H"
  "$P" "$D/reader.py" judge "$1" "$B" "$H"
  "$P" "$D/measure.py" mock "$1" "$B" "$H" "$2"
}
mock_local "$G" "$T"
"$P" "$D/summary_ledger.py" "$T"
"$P" "$D/reuse.py" "$G" "$B" "$H"
mock_local "$F" "$S"
```

For offline review run summary_ledger.py against a copy of either study folder. [The primary report](../ledger-first/README.md) and [release report](README.md) contain individually hashed results. The two builds can differ on tied rows and local model output can vary across devices.
