CREATE CONSTRAINT schedule_key FOR (h:Schedule) REQUIRE h.key IS NODE KEY;

CREATE CONSTRAINT schedule_epoch FOR (h:Schedule) REQUIRE temporal.epoch(h.issued,h.withdrawn) GROUP BY h.owner,h.item,h.track;

CREATE CONSTRAINT sk FOR (s:Slot) REQUIRE s.key IS NODE KEY;

CREATE CONSTRAINT ck FOR (c:Claim) REQUIRE c.key IS NODE KEY;

CREATE CONSTRAINT valid FOR (e:Slot) REQUIRE temporal.epoch(e.starts,e.ends) GROUP BY e.schedule;

CREATE CONSTRAINT known FOR (r:Claim) REQUIRE temporal.epoch(r.recorded,r.retired) GROUP BY r.slot;

CREATE (:Thing {owner:'a',item:'bike'});

CREATE (:Thing {owner:'a',item:'lamp'});

CREATE (:Claim {key:'r1-2',slot:'a-lamp-condition-1',value:'fixed',recorded:1});

MATCH (b:Thing {owner:'a',item:'lamp'}) CREATE (b)-[:HISTORY]->(:Schedule {key:'a-lamp-condition-v1',owner:b.owner,item:b.item,track:'condition',issued:1});

MATCH (h:Schedule {key:'a-lamp-condition-v1'}) CREATE (h)-[:HAS_CHANGE]->(:Slot {key:'a-lamp-condition-v1-1',schedule:h.key,starts:1});

MATCH (s:Slot {key:'a-lamp-condition-v1-1'}),(c:Claim {slot:'a-lamp-condition-1'}) CREATE (s)-[:VERSION]->(c);

CREATE (:Claim {key:'r5-1',slot:'a-bike-condition-4',value:'fixed',recorded:8});

MATCH (b:Thing {owner:'a',item:'bike'}) CREATE (b)-[:HISTORY]->(:Schedule {key:'a-bike-condition-v8',owner:b.owner,item:b.item,track:'condition',issued:8});

MATCH (h:Schedule {key:'a-bike-condition-v8'}) CREATE (h)-[:HAS_CHANGE]->(:Slot {key:'a-bike-condition-v8-4',schedule:h.key,starts:4});

MATCH (s:Slot {key:'a-bike-condition-v8-4'}),(c:Claim {slot:'a-bike-condition-4'}) CREATE (s)-[:VERSION]->(c);

// [["broken","r1-1"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='condition' AND h.issued <= 2 AND (h.withdrawn IS NULL OR 2 < h.withdrawn)
  AND s.starts <= 2 AND (s.ends IS NULL OR 2 < s.ends)
  AND c.recorded <= 2 AND (c.retired IS NULL OR 2 < c.retired)
RETURN c.value AS state, c.key AS evidence;

// [["broken","r1-1"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='condition' AND h.issued <= 7 AND (h.withdrawn IS NULL OR 7 < h.withdrawn)
  AND s.starts <= 5 AND (s.ends IS NULL OR 5 < s.ends)
  AND c.recorded <= 7 AND (c.retired IS NULL OR 7 < c.retired)
RETURN c.value AS state, c.key AS evidence;

// [["fixed","r5-1"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='condition' AND h.issued <= 8 AND (h.withdrawn IS NULL OR 8 < h.withdrawn)
  AND s.starts <= 5 AND (s.ends IS NULL OR 5 < s.ends)
  AND c.recorded <= 8 AND (c.retired IS NULL OR 8 < c.retired)
RETURN c.value AS state, c.key AS evidence;

// [["being fixed","r7-1"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='condition' AND h.issued <= 9 AND (h.withdrawn IS NULL OR 9 < h.withdrawn)
  AND s.starts <= 5 AND (s.ends IS NULL OR 5 < s.ends)
  AND c.recorded <= 9 AND (c.retired IS NULL OR 9 < c.retired)
RETURN c.value AS state, c.key AS evidence;

// [["being fixed","r7-1"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='condition' AND h.issued <= 12 AND (h.withdrawn IS NULL OR 12 < h.withdrawn)
  AND s.starts <= 5 AND (s.ends IS NULL OR 5 < s.ends)
  AND c.recorded <= 12 AND (c.retired IS NULL OR 12 < c.retired)
RETURN c.value AS state, c.key AS evidence;

// [["fixed","r4-1"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='condition' AND h.issued <= 12 AND (h.withdrawn IS NULL OR 12 < h.withdrawn)
  AND s.starts <= 7 AND (s.ends IS NULL OR 7 < s.ends)
  AND c.recorded <= 12 AND (c.retired IS NULL OR 12 < c.retired)
RETURN c.value AS state, c.key AS evidence;

// [["used","r1-3"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='usage' AND h.issued <= 12 AND (h.withdrawn IS NULL OR 12 < h.withdrawn)
  AND s.starts <= 5 AND (s.ends IS NULL OR 5 < s.ends)
  AND c.recorded <= 12 AND (c.retired IS NULL OR 12 < c.retired)
RETURN c.value AS state, c.key AS evidence;

// [["fixed","r1-2"]]
MATCH (:Thing {owner:'a',item:'lamp'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='condition' AND h.issued <= 12 AND (h.withdrawn IS NULL OR 12 < h.withdrawn)
  AND s.starts <= 5 AND (s.ends IS NULL OR 5 < s.ends)
  AND c.recorded <= 12 AND (c.retired IS NULL OR 12 < c.retired)
RETURN c.value AS state, c.key AS evidence;

// [["new","r6-1"]]
MATCH (:Thing {owner:'b',item:'bike'})-[:HISTORY]->(h:Schedule)-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE h.track='usage' AND h.issued <= 12 AND (h.withdrawn IS NULL OR 12 < h.withdrawn)
  AND s.starts <= 5 AND (s.ends IS NULL OR 5 < s.ends)
  AND c.recorded <= 12 AND (c.retired IS NULL OR 12 < c.retired)
RETURN c.value AS state, c.key AS evidence;
