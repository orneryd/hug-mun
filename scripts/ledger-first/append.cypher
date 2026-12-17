MATCH (old:Version {scope:$scope,subject:$subject,field:$field})
WHERE old.until IS NULL AND old.since < $tick AND old.id = $expected
SET old.until = $tick
CREATE (v:Version:Event {id:$id,scope:$scope,subject:$subject,field:$field,
                         since:$tick,value:$value,src:$src})-[:SUPERSEDES]->(old)
RETURN v.id
