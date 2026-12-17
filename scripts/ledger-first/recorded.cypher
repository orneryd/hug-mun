CALL db.temporal.asOf($recordedAt,
'MATCH (v:Version {scope:$scope,subject:$subject,field:$field}) WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until) RETURN v.value AS value, v.src AS src',
{scope:$scope,subject:$subject,field:$field,tick:$tick}) YIELD row RETURN row
