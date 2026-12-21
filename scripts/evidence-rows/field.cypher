MATCH (v:Evidence)
WHERE v.kind = $kind AND v.recorded <= $known
RETURN v.seq, v.source, v.kind, v.val, v.role, v.issue, v.precision, v.quote, v.start, v.stop, v.recorded
ORDER BY v.seq
