#!/bin/bash
source "$(dirname "$0")/env.sh"
"$2" pack_source.py "$1" "$3"
