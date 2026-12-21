#!/bin/bash
source "$(dirname "$0")/env.sh"
bash run.sh "$@"
bash grade.sh "$@"
bash exchange.sh "$@"
bash fiction.sh "$@"
bash pack.sh "$@"
