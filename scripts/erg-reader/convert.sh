#!/bin/bash
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")" && pwd)
for name in mrs expanded;do
    "$2" "$root/erg_rows.py" "$1" "$name"
done
cd "$1"
shasum -a 256 map.json units.json spacy.json mrs.json mrs-frames.json expanded.json expanded-frames.json mrs-rejected.json expanded-rejected.json >parse.sha
