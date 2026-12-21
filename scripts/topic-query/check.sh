#!/bin/bash
source "$(dirname "$0")/../mention-calendar/env.sh"
cd ../topic-query
"$1" -m unittest test_topic
bash proof.sh "$2"
