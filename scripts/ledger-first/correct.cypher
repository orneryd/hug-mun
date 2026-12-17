MATCH (v:Version {scope:$scope,subject:$subject,field:$field})
WHERE v.id = $expected AND v.src = $oldSource
CREATE (c:Event:Correction {id:$id,scope:$scope,src:$src,prior:v.value,
                            priorSource:v.src,replacement:$value})-[:CORRECTS]->(v)
SET v.value = $value, v.src = $src
RETURN c.id
