MATCH (m:Observation)
WHERE m.recorded <= $known
RETURN m.seq, m.source, m.lo, m.hi, m.unit, m.literal, m.localTerms,
       m.qualified, m.headSpans, m.boundaryLo, m.boundaryHi, m.quote, m.recorded
ORDER BY m.seq
