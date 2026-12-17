CREATE CONSTRAINT event_id FOR (e:Event) REQUIRE e.id IS NODE KEY;
CREATE CONSTRAINT version_track FOR (v:Version) REQUIRE temporal.epoch(v.since,v.until) GROUP BY v.scope,v.subject,v.field;
CREATE CONSTRAINT version_start FOR (v:Version) REQUIRE v.since IS NOT NULL;
CREATE CONSTRAINT version_value FOR (v:Version) REQUIRE v.value IS NOT NULL;
CREATE INDEX stream FOR (v:Version) ON (v.scope,v.subject,v.field);
CREATE INDEX event_source FOR (e:Event) ON (e.scope,e.src);
CREATE INDEX observation_topic FOR (o:Observation) ON (o.scope,o.target);
CREATE FULLTEXT INDEX event_terms FOR (o:Observation) ON EACH [o.terms];
