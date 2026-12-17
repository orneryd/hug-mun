UNWIND $rows AS r
CREATE (:Event:Observation {id:r.key,scope:$scope,src:r.src,offset:r.start,stop:r.stop,
    mode:r.mode,actor:r.actor,action:r.action,target:r.target,terms:r.terms,numbers:r.numbers})
