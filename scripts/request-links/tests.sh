#!/bin/bash
source "$(dirname "$0")/env.sh"
"$1" -m unittest test_links test_topics test_stop test_cursor test_reply test_spans
bash proof.sh "$2"
