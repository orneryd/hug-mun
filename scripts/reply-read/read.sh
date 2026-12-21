#!/bin/bash
source "$(dirname "$0")/env.sh"
bash select.sh "$@"
"$2" compare_reply.py "$1" "$3" "$4"
