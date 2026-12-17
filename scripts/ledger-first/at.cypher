MATCH (v:Version {scope:$scope,subject:$subject,field:$field})
WHERE v.since <= $tick AND (v.until IS NULL OR $tick < v.until)
RETURN v.value, v.src
