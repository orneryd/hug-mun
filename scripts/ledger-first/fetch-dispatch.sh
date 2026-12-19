#!/bin/sh
# Historical Seattle pilot only. Write outside tracked directories.
set -eu
umask 077
cd "${1:?Supply a private scratch directory}"
mkdir corpus
curl -fsSL --retry 2 --get 'https://data.seattle.gov/resource/33kz-ixgy.csv' --data-urlencode '$select=cad_event_number,cad_event_original_time_queued,call_sign_dispatch_time,cad_event_arrived_time,initial_call_type,final_call_type' --data-urlencode "\$where=cad_event_original_time_queued >= '2024-01-22T00:00:00' AND cad_event_original_time_queued < '2024-01-29T00:00:00'" --data-urlencode '$limit=50000' --data-urlencode '$order=cad_event_number,call_sign_dispatch_time' -o corpus/calls.csv
curl -fsSL --retry 2 https://spdblotter.seattle.gov/2024/01/27/monday-january-22-2024/ -o corpus/sir.html
curl -fsSL --retry 2 https://data.seattle.gov/api/views/33kz-ixgy -o corpus/meta.json
# Exploratory follow-up. Retain row pairing, omit unit identifiers.
curl -fsSL --retry 2 --get 'https://data.seattle.gov/resource/33kz-ixgy.csv' --data-urlencode '$select=cad_event_number,cad_event_original_time_queued,call_sign_dispatch_time,cad_event_arrived_time,call_sign_at_scene_time' --data-urlencode "\$where=cad_event_original_time_queued >= '2024-01-22T00:00:00' AND cad_event_original_time_queued < '2024-01-29T00:00:00'" --data-urlencode '$limit=50000' --data-urlencode '$order=cad_event_number,call_sign_dispatch_time' -o corpus/units.csv
