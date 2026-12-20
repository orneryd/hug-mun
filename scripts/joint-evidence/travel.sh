#!/bin/bash
set -eu
exec "$TRAVEL_TEST" -test.run '^TestTravelReview$'
