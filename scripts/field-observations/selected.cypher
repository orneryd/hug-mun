MATCH (m:Observation)
WHERE m.recorded <= $known AND m.source IN $sources
RETURN m.seq, m.source, m.lo, m.hi, m.unit, m.literal, m.qualified, m.quote
ORDER BY m.seq
