#!/bin/bash
# $1 is a scratch directory. $2 contains a .mod with the tested NornicDB checkout.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export GOWORK=off GOMAXPROCS=4
out=$1
mkdir -p "$out/plugins"
cp bifrost.go.txt "$out/bifrost.go"
opts=(-mod=readonly -modfile="$2" -tags noui,nolocalllm,hugmunlive)
go build "${opts[@]}" -o "$out/http" "$out/bifrost.go"
go build "${opts[@]}" -buildmode=plugin -o "$out/plugins/dials.so" .
cd ../heimdall-assistant
# Embed the exact published model, with its digest checked by the plugin loader.
printf 'package main\nconst artifact = `' > "$out/artifact.go"
cat "$3" >> "$out/artifact.go"
printf '`\n' >> "$out/artifact.go"
sed 's/^var Plugin assistant$/type entry struct{ *assistant }\
var Plugin = entry{new(assistant)}/' plugin.go > "$out/plugin.go"
if [[ ${DIAL_VIEWS:-0} == 1 ]]; then
  cat ../heimdall-dials/mention.go.txt >> "$out/plugin.go"
fi
printf '{"Replace":{"%s/artifact.go":"%s/artifact.go","%s/plugin.go":"%s/plugin.go"}}' "$PWD" "$out" "$PWD" "$out" >"$out/artifact.json"
go build "${opts[@]}" -overlay "$out/artifact.json" -buildmode=plugin -o "$out/plugins/saga.so" .
