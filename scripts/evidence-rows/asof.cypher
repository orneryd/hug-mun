MATCH (d:Finding)
WHERE d.slot = $slot AND d.field = $field
  AND d.since <= $known AND (d.stop IS NULL OR $known < d.stop)
RETURN d.status, d.value, d.alternatives, d.need, d.basis, d.since
