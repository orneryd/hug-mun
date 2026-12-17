CREATE (v:Version:Event {id:$id,scope:$scope,subject:$subject,field:$field,
                         since:$tick,value:$value,src:$src})
RETURN v.id
