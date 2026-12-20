#!/bin/bash
set -eu
export QUEUE_ROOT="$1/database"
exec "$QUEUE_TEST" -test.run '^TestReviewQueue$'
