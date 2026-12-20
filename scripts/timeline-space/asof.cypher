CALL db.temporal.asOf($recordedAt,
'MATCH (c:Account {subject:$subject}) WHERE c.startTick <= $tick AND (c.endTick IS NULL OR $tick < c.endTick) AND c.original = true RETURN c.uid AS uid, c.minute AS minute, c.origin AS origin',
{subject:$subject,tick:$tick}) YIELD row RETURN row
