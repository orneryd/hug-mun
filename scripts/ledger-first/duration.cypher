MATCH (v:Version {scope:$scope,subject:$subject,field:$field})
WHERE v.value=$value AND v.until IS NOT NULL
RETURN count(v),sum(v.until-v.since)
