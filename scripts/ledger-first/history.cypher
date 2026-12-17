MATCH (v:Version {scope:$scope,subject:$subject,field:$field})
RETURN v.since,v.until,v.value,v.src ORDER BY v.since
